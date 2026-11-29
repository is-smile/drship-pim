import pytest
from pypdf import PdfWriter
from sqlmodel import select

from core.models import Catalog, ProductSource
from services import library_service as lib
from services import product_service as ps
from services.errors import ServiceError


def make_pdf(path, pages=3):
    w = PdfWriter()
    for i in range(pages):
        w.add_blank_page(width=100 + i, height=100)  # kích thước khác nhau => nội dung khác nhau
    with open(path, "wb") as f:
        w.write(f)
    return path


@pytest.fixture()
def brand(session):
    return ps.create_brand(session, "Sunkyung")


def test_add_first_is_default_second_is_secondary(session, env, brand):
    c1 = lib.add_catalog(session, brand.id, make_pdf(env / "a.pdf", 3))
    c2 = lib.add_catalog(session, brand.id, make_pdf(env / "b.pdf", 5))
    assert c1.is_default and not c2.is_default
    assert c1.page_count == 3 and c2.page_count == 5
    assert (env / c1.file_path).exists()


def test_duplicate_content_blocked(session, env, brand):
    lib.add_catalog(session, brand.id, make_pdf(env / "a.pdf"))
    import shutil
    shutil.copy(env / "a.pdf", env / "copy.pdf")
    with pytest.raises(ServiceError) as e:
        lib.add_catalog(session, brand.id, env / "copy.pdf")
    assert e.value.message == "File này đã có trong thư viện (trùng nội dung), không nạp lại"
    assert len(lib.list_catalogs(session, brand.id)) == 1


def test_not_pdf_or_corrupt(session, env, brand):
    (env / "x.pdf").write_bytes(b"not pdf")
    for name in ("x.pdf",):
        with pytest.raises(ServiceError) as e:
            lib.add_catalog(session, brand.id, env / name)
        assert e.value.message == "Không đọc được file PDF"
    (env / "x.txt").write_text("x")
    with pytest.raises(ServiceError):
        lib.add_catalog(session, brand.id, env / "x.txt")


def test_size_limit(session, env, brand, monkeypatch):
    monkeypatch.setattr(lib, "MAX_PDF_BYTES", 10)
    with pytest.raises(ServiceError) as e:
        lib.add_catalog(session, brand.id, make_pdf(env / "a.pdf"))
    assert e.value.message == "File vượt 200 MB, không nạp"


def test_set_default_and_delete_default_promotes_next(session, env, brand):
    c1 = lib.add_catalog(session, brand.id, make_pdf(env / "a.pdf", 2))
    c2 = lib.add_catalog(session, brand.id, make_pdf(env / "b.pdf", 4))
    lib.set_default(session, c2.id)
    session.refresh(c1)
    session.refresh(c2)
    assert c2.is_default and not c1.is_default
    lib.delete_catalog(session, c2.id)
    session.refresh(c1)
    assert c1.is_default  # catalog còn lại tự thành mặc định


def test_delete_blocked_when_in_use(session, env, brand):
    c = lib.add_catalog(session, brand.id, make_pdf(env / "a.pdf"))
    for _ in range(7):
        p = ps.add_product(session, brand.id, model=f"M{_}", page="1")
        src = session.exec(select(ProductSource).where(ProductSource.product_id == p.id)).one()
        src.catalog_id = c.id
        session.add(src)
    session.flush()
    rows = lib.list_catalogs(session, brand.id)
    assert rows[0].used_by == 7
    with pytest.raises(ServiceError) as e:
        lib.delete_catalog(session, c.id)
    assert e.value.message == "Còn 7 sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước"
    assert session.exec(select(Catalog)).all()


def test_delete_last_catalog_leaves_no_default(session, env, brand):
    c = lib.add_catalog(session, brand.id, make_pdf(env / "a.pdf"))
    path = env / c.file_path
    lib.delete_catalog(session, c.id)
    assert lib.default_catalog(session, brand.id) is None
    assert not path.exists()
