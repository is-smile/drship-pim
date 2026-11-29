import io
import zipfile
from pathlib import Path

import pytest
from PIL import Image
from sqlmodel import select

from core import config
from core.models import ImagePack, PackImage, Product, ProductImage
from services import media_service as ms
from services import product_service as ps
from services.errors import ServiceError


def _png(color=(255, 0, 0)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (4, 4), color).save(buf, "PNG")
    return buf.getvalue()


def _zip(tmp_path: Path, files: dict[str, bytes], name="canva.zip") -> Path:
    p = tmp_path / name
    with zipfile.ZipFile(p, "w") as zf:
        for fname, data in files.items():
            zf.writestr(fname, data)
    return p


@pytest.fixture()
def brand(session):
    return ps.create_brand(session, "Sunkyung")


def test_preview_classification(env):
    z = _zip(env, {
        "Design 5.png": _png(), "Design 6.jpg": _png(), "Design 6 copy.jpg": _png(),
        "logo.png": _png(), "ghi-chu.pdf": b"x", "Design 7.webp": _png(),
        "__MACOSX/._Design 5.png": b"x", "Thumbs.db": b"x",
    })
    pv = ms.analyze_zip(z)
    assert pv.count("valid") == 3
    assert pv.count("duplicate") == 1
    assert pv.count("no_number") == 1
    assert pv.count("bad_format") == 1
    assert pv.count("system") == 2
    assert pv.numbers == [5, 6, 7]


def test_zip_slip_skipped(env):
    z = _zip(env, {"../evil.png": _png(), "/abs/x.png": _png(), "ok 1.png": _png()})
    pv = ms.analyze_zip(z)
    assert pv.count("unsafe") == 2
    assert pv.numbers == [1]
    # không file nào bị ghi ra ngoài thư mục tạm
    assert not (env / "evil.png").exists()
    assert not (env / "storage" / "evil.png").exists()


def test_rar_and_non_zip_rejected(env):
    rar = env / "canva.rar"
    rar.write_bytes(b"x")
    with pytest.raises(ServiceError) as e:
        ms.analyze_zip(rar)
    assert e.value.message == "Chưa hỗ trợ .rar, hãy nén lại thành .zip"
    txt = env / "a.txt"
    txt.write_text("x")
    with pytest.raises(ServiceError) as e:
        ms.analyze_zip(txt)
    assert e.value.message == "Chỉ nhận .zip"


def test_broken_zip(env):
    bad = env / "bad.zip"
    bad.write_bytes(b"not a zip")
    with pytest.raises(ServiceError) as e:
        ms.analyze_zip(bad)
    assert e.value.message == "Không giải nén được gói ảnh"
    assert not list((env / "storage" / "tmp").iterdir())  # đã dọn thư mục tạm


def test_too_many_files(env, monkeypatch):
    monkeypatch.setattr(ms, "MAX_FILES", 2)
    z = _zip(env, {f"{i}.png": _png() for i in range(3)})
    with pytest.raises(ServiceError):
        ms.analyze_zip(z)


def test_commit_new_pack_then_add(session, env, brand):
    pv = ms.analyze_zip(_zip(env, {"1.png": _png(), "2.png": _png(), "3.png": _png(), "4.png": _png()}))
    pack, n = ms.commit_preview(session, brand.id, pv, mode="new", new_pack_name="Canva đợt 1")
    assert n == 4 and pack.is_active
    assert not pv.tmp_dir.exists()  # thư mục tạm đã xóa
    rows = ms.list_packs(session, brand.id)
    assert rows[0].numbers == [1, 2, 3, 4]
    assert (env / "storage" / "pictures" / brand.code / str(pack.id) / "1.png").exists()

    pv2 = ms.analyze_zip(_zip(env, {"5.png": _png(), "6.png": _png(), "7.png": _png()}, "b.zip"))
    assert ms.conflicts_with_pack(session, pack.id, pv2) == []
    _, added = ms.commit_preview(session, brand.id, pv2, mode="add")
    assert added == 3
    assert ms.list_packs(session, brand.id)[0].numbers == [1, 2, 3, 4, 5, 6, 7]


def test_add_conflict_keep_or_replace(session, env, brand):
    pv = ms.analyze_zip(_zip(env, {"1.png": _png((1, 1, 1)), "2.png": _png()}))
    pack, _ = ms.commit_preview(session, brand.id, pv, mode="new")
    old_hash = session.exec(select(PackImage).where(PackImage.original_index == 1)).one().sha256
    pv2 = ms.analyze_zip(_zip(env, {"1.png": _png((9, 9, 9)), "3.png": _png()}, "b.zip"))
    assert ms.conflicts_with_pack(session, pack.id, pv2) == [1]
    _, added = ms.commit_preview(session, brand.id, pv2, mode="add", replace_existing=False)
    assert added == 1
    assert session.exec(select(PackImage).where(PackImage.original_index == 1)).one().sha256 == old_hash
    pv3 = ms.analyze_zip(_zip(env, {"1.png": _png((9, 9, 9))}, "c.zip"))
    _, added = ms.commit_preview(session, brand.id, pv3, mode="add", replace_existing=True)
    assert added == 1
    assert session.exec(select(PackImage).where(PackImage.original_index == 1)).one().sha256 != old_hash


def test_new_pack_becomes_active_and_one_active_only(session, env, brand):
    pv = ms.analyze_zip(_zip(env, {"1.png": _png()}))
    p1, _ = ms.commit_preview(session, brand.id, pv, mode="new", new_pack_name="A")
    pv = ms.analyze_zip(_zip(env, {"2.png": _png()}, "b.zip"))
    p2, _ = ms.commit_preview(session, brand.id, pv, mode="new", new_pack_name="B")
    session.refresh(p1)
    assert not p1.is_active and p2.is_active
    ms.set_active_pack(session, p1.id)
    assert [p.is_active for p in session.exec(select(ImagePack).order_by(ImagePack.id)).all()] == [True, False]


def test_duplicate_pack_name_rejected(session, env, brand):
    ms.commit_preview(session, brand.id, ms.analyze_zip(_zip(env, {"1.png": _png()})), mode="new", new_pack_name="A")
    with pytest.raises(ServiceError) as e:
        ms.commit_preview(session, brand.id, ms.analyze_zip(_zip(env, {"2.png": _png()}, "b.zip")), mode="new", new_pack_name="A")
    assert e.value.message == "Tên gói đã có"


def test_no_valid_images(session, env, brand):
    pv = ms.analyze_zip(_zip(env, {"logo.png": _png()}))
    with pytest.raises(ServiceError) as e:
        ms.commit_preview(session, brand.id, pv, mode="new")
    assert e.value.message == "Không có ảnh hợp lệ"


def test_rollback_removes_copied_files(session, env, brand, monkeypatch):
    pv = ms.analyze_zip(_zip(env, {"1.png": _png(), "2.png": _png(), "3.png": _png()}))
    calls = {"n": 0}
    real = ms.sha256_file

    def boom(path):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("disk lỗi")
        return real(path)

    monkeypatch.setattr(ms, "sha256_file", boom)
    with pytest.raises(OSError):
        ms.commit_preview(session, brand.id, pv, mode="new", new_pack_name="X")
    pics = env / "storage" / "pictures"
    leftover = [p for p in pics.rglob("*") if p.is_file()] if pics.exists() else []
    assert leftover == []


def test_delete_pack_rules(session, env, brand):
    pv = ms.analyze_zip(_zip(env, {"1.png": _png()}))
    p1, _ = ms.commit_preview(session, brand.id, pv, mode="new", new_pack_name="A")
    with pytest.raises(ServiceError) as e:
        ms.delete_pack(session, p1.id)
    assert e.value.message == "Gói đang dùng, hãy chọn gói khác trước khi xóa"
    pv = ms.analyze_zip(_zip(env, {"2.png": _png()}, "b.zip"))
    p2, _ = ms.commit_preview(session, brand.id, pv, mode="new", new_pack_name="B")
    ms.delete_pack(session, p1.id)
    assert not (env / "storage" / "pictures" / brand.code / str(p1.id)).exists()
    assert [p.name for p in ms.list_packs(session, brand.id)] == ["B"]


def _ready_product(session, brand, env, pattern, numbers):
    z = _zip(env, {f"{n}.png": _png() for n in numbers})
    ms.commit_preview(session, brand.id, ms.analyze_zip(z), mode="new", new_pack_name="P")
    p = ps.add_product(session, brand.id, model="SK-1", page="1", image=pattern, name="Máy A/B")
    p.status = "REVIEWED"
    session.add(p)
    session.flush()
    return p


def test_sync_images_roles_and_names(session, env, brand):
    p = _ready_product(session, brand, env, "1-3, 5", [1, 2, 3, 4, 5])
    info = ms.sync_images(session, p.id)
    session.refresh(p)
    assert p.status == "IMAGE_SYNCED" and info["numbers"] == "1-3, 5"
    imgs = session.exec(select(ProductImage).where(ProductImage.product_id == p.id).order_by(ProductImage.sort_order)).all()
    assert [i.image_role for i in imgs] == ["THUMBNAIL", "GALLERY", "GALLERY", "GALLERY"]
    assert [i.published_filename for i in imgs][:2] == ["Máy AB 1.png", "Máy AB 2.png"]


def test_sync_images_single_number(session, env, brand):
    p = _ready_product(session, brand, env, "2", [2])
    ms.sync_images(session, p.id)
    imgs = session.exec(select(ProductImage).where(ProductImage.product_id == p.id)).all()
    assert len(imgs) == 1 and imgs[0].image_role == "THUMBNAIL"


def test_sync_images_missing_blocks_and_keeps_status(session, env, brand):
    p = _ready_product(session, brand, env, "1-3, 5", [1, 2, 3, 4])
    with pytest.raises(ServiceError) as e:
        ms.sync_images(session, p.id)
    assert e.value.message == "SK-1: thiếu ảnh số 5, hãy nạp thêm trong Thư viện"
    assert e.value.open_library == "images"
    session.refresh(p)
    assert p.status == "REVIEWED"


def test_sync_images_no_pattern(session, env, brand):
    p = _ready_product(session, brand, env, None, [1])
    with pytest.raises(ServiceError) as e:
        ms.sync_images(session, p.id)
    assert e.value.message == "Chưa có dải ảnh"


def test_resync_replaces_old_images(session, env, brand):
    p = _ready_product(session, brand, env, "1-2", [1, 2, 3])
    ms.sync_images(session, p.id)
    p.status = "REVIEWED"  # mô phỏng gắn lại sau khi sửa dải
    p.image_pattern = "3"
    session.add(p)
    session.flush()
    ms.sync_images(session, p.id)
    imgs = session.exec(select(ProductImage).where(ProductImage.product_id == p.id)).all()
    assert len(imgs) == 1


def test_brand_without_pack_reports_all_missing(session, env, brand):
    p = ps.add_product(session, brand.id, model="M", page="1", image="1-2")
    p.status = "REVIEWED"
    session.add(p)
    session.flush()
    with pytest.raises(ServiceError) as e:
        ms.sync_images(session, p.id)
    assert "thiếu ảnh số 1, 2" in e.value.message
