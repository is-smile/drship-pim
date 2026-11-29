"""Gói ảnh .zip (giải nén an toàn, xem trước, ghi trong một transaction) và gắn ảnh cho sản phẩm."""
from __future__ import annotations

import shutil
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from sqlalchemy import func
from sqlmodel import Session, select

from core import config, database
from core.models import Brand, ImagePack, PackImage, Product, ProductContent, ProductImage
from core.state import log_event, transition
from core.utils import clean_filename, compact_ranges, extract_number, parse_ranges, sha256_file
from services.errors import ServiceError

MAX_ZIP_BYTES = 500 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024
MAX_FILES = 2000
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
SYSTEM_NAMES = {"thumbs.db", ".ds_store", "desktop.ini"}


# ---------------------------------------------------------------- giải nén và phân tích
@dataclass
class PreviewItem:
    filename: str  # tên hiển thị (đường dẫn trong zip)
    path: Path  # file đã giải nén ở thư mục tạm ('' nếu bỏ qua)
    number: int | None
    verdict: str  # valid | duplicate | no_number | bad_format | system | unsafe
    label: str


@dataclass
class PackPreview:
    session_id: str
    source_name: str
    tmp_dir: Path
    items: list[PreviewItem] = field(default_factory=list)

    @property
    def valid(self) -> list[PreviewItem]:
        return [i for i in self.items if i.verdict == "valid"]

    def count(self, verdict: str) -> int:
        return sum(1 for i in self.items if i.verdict == verdict)

    @property
    def numbers(self) -> list[int]:
        return sorted(i.number for i in self.valid if i.number is not None)


_LABELS = {
    "valid": "Hợp lệ", "duplicate": "Trùng số, bỏ qua", "no_number": "Không có số, bỏ qua",
    "bad_format": "Sai định dạng, bỏ qua", "system": "File hệ thống, bỏ qua", "unsafe": "Đường dẫn không hợp lệ",
}


def _is_unsafe(name: str) -> bool:
    norm = name.replace("\\", "/")
    p = PurePosixPath(norm)
    return p.is_absolute() or ".." in p.parts or (len(norm) > 1 and norm[1] == ":")


def _is_system(name: str) -> bool:
    parts = PurePosixPath(name.replace("\\", "/")).parts
    base = parts[-1].lower() if parts else ""
    return "__MACOSX" in parts or base in SYSTEM_NAMES or base.startswith("._")


def analyze_zip(zip_path: str | Path, original_name: str | None = None) -> PackPreview:
    """Giải nén vào ``storage/tmp/{phiên}`` theo quy tắc an toàn rồi phân tích từng file."""
    zp = Path(zip_path)
    name = original_name or zp.name
    if zp.suffix.lower() == ".rar" or name.lower().endswith(".rar"):
        raise ServiceError("Chưa hỗ trợ .rar, hãy nén lại thành .zip", code="rar")
    if zp.suffix.lower() != ".zip" and not name.lower().endswith(".zip"):
        raise ServiceError("Chỉ nhận .zip", code="not_zip")
    if zp.stat().st_size > MAX_ZIP_BYTES:
        raise ServiceError("File nén vượt 500 MB, không nạp", code="too_big")
    session_id = uuid.uuid4().hex[:12]
    tmp = config.storage_dir("tmp", session_id)
    tmp.mkdir(parents=True, exist_ok=True)
    preview = PackPreview(session_id=session_id, source_name=name, tmp_dir=tmp)
    try:
        with zipfile.ZipFile(zp) as zf:
            infos = [i for i in zf.infolist() if not i.is_dir()]
            if len(infos) > MAX_FILES:
                raise ServiceError(f"Gói có hơn {MAX_FILES} file, không nạp", code="too_many")
            if sum(i.file_size for i in infos) > MAX_TOTAL_BYTES:
                raise ServiceError("Dung lượng giải nén vượt 1 GB, không nạp", code="too_big")
            if any(i.flag_bits & 0x1 for i in infos):
                raise ServiceError("Không giải nén được gói ảnh", code="encrypted")
            candidates: list[PreviewItem] = []
            for idx, info in enumerate(sorted(infos, key=lambda i: i.filename.lower())):
                fname = info.filename
                if _is_unsafe(fname):
                    preview.items.append(PreviewItem(fname, Path(), None, "unsafe", _LABELS["unsafe"]))
                    continue
                if _is_system(fname):
                    preview.items.append(PreviewItem(fname, Path(), None, "system", _LABELS["system"]))
                    continue
                base = PurePosixPath(fname.replace("\\", "/")).name
                ext = Path(base).suffix.lower()
                if ext not in IMAGE_EXTS:
                    preview.items.append(PreviewItem(fname, Path(), None, "bad_format", _LABELS["bad_format"]))
                    continue
                dest = tmp / f"{idx:05d}{ext}"  # tên cục bộ tự sinh: không bao giờ dùng tên trong zip làm đường dẫn
                with zf.open(info) as src, open(dest, "wb") as out:
                    shutil.copyfileobj(src, out)
                candidates.append(PreviewItem(fname, dest, extract_number(base), "valid", _LABELS["valid"]))
    except zipfile.BadZipFile:
        shutil.rmtree(tmp, ignore_errors=True)
        raise ServiceError("Không giải nén được gói ảnh", code="bad_zip")
    except ServiceError:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    seen: set[int] = set()
    for it in candidates:  # đã sắp theo tên: giữ ảnh đầu
        if it.number is None:
            it.verdict, it.label = "no_number", _LABELS["no_number"]
        elif it.number in seen:
            it.verdict, it.label = "duplicate", _LABELS["duplicate"]
        else:
            seen.add(it.number)
    preview.items.extend(candidates)
    return preview


def discard_preview(preview: PackPreview) -> None:
    shutil.rmtree(preview.tmp_dir, ignore_errors=True)


# ---------------------------------------------------------------- gói ảnh
@dataclass
class PackRow:
    id: int
    name: str
    source_file: str | None
    created_at: object
    is_active: bool
    numbers: list[int]


def list_packs(session: Session, brand_id: int) -> list[PackRow]:
    out = []
    for p in session.exec(select(ImagePack).where(ImagePack.brand_id == brand_id).order_by(ImagePack.id)).all():
        nums = sorted(session.exec(select(PackImage.original_index).where(PackImage.pack_id == p.id)).all())
        out.append(PackRow(p.id, p.name, p.source_file, p.created_at, p.is_active, nums))
    return out


def active_pack(session: Session, brand_id: int) -> ImagePack | None:
    return session.exec(
        select(ImagePack).where(ImagePack.brand_id == brand_id, ImagePack.is_active == True)  # noqa: E712
    ).first()


def next_pack_name(session: Session, brand_id: int) -> str:
    n = session.exec(select(func.count(ImagePack.id)).where(ImagePack.brand_id == brand_id)).one() + 1
    names = {p.name for p in session.exec(select(ImagePack).where(ImagePack.brand_id == brand_id)).all()}
    while f"Canva đợt {n}" in names:
        n += 1
    return f"Canva đợt {n}"


def conflicts_with_pack(session: Session, pack_id: int, preview: PackPreview) -> list[int]:
    """Số trong gói xem trước đã tồn tại ở gói đích (để hỏi "Thay tất cả" / "Giữ ảnh cũ")."""
    have = set(session.exec(select(PackImage.original_index).where(PackImage.pack_id == pack_id)).all())
    return sorted(n for n in preview.numbers if n in have)


def commit_preview(
    session: Session, brand_id: int, preview: PackPreview, *, mode: str,
    new_pack_name: str | None = None, replace_existing: bool = False,
) -> tuple[ImagePack, int]:
    """Ghi ảnh hợp lệ vào kho. ``mode``: ``add`` (vào gói đang dùng) hoặc ``new``.

    File chép trước, ``pack_images`` ghi trong transaction của caller; lỗi giữa chừng thì xóa
    file đã chép và ném lại lỗi để ``session_scope`` rollback (giữ nguyên kho).
    """
    brand = session.get(Brand, brand_id)
    if brand is None:
        raise ServiceError("Brand không tồn tại", code="missing")
    valid = preview.valid
    if not valid:
        raise ServiceError("Không có ảnh hợp lệ", code="no_images")
    if mode == "add":
        pack = active_pack(session, brand_id)
        if pack is None:
            raise ServiceError("Brand chưa có gói ảnh, hãy tạo gói mới", code="no_pack")
        created_pack = False
    else:
        name = (new_pack_name or "").strip() or next_pack_name(session, brand_id)
        if session.exec(select(ImagePack).where(ImagePack.brand_id == brand_id, ImagePack.name == name)).first():
            raise ServiceError("Tên gói đã có", code="duplicate_name")
        has_active = active_pack(session, brand_id) is not None
        if has_active:  # gói mới thành "Đang dùng": bỏ cờ gói cũ trước (chỉ mục duy nhất từng phần)
            for p in session.exec(select(ImagePack).where(ImagePack.brand_id == brand_id, ImagePack.is_active == True)).all():  # noqa: E712
                p.is_active = False
                session.add(p)
            session.flush()
        pack = ImagePack(brand_id=brand_id, name=name, source_file=preview.source_name, is_active=True)
        session.add(pack)
        session.flush()
        created_pack = True

    folder = config.storage_dir("pictures", brand.code, str(pack.id))
    folder.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    added = 0
    try:
        existing = {pi.original_index: pi for pi in session.exec(select(PackImage).where(PackImage.pack_id == pack.id)).all()}
        for it in valid:
            n = it.number
            ext = it.path.suffix.lower()
            if n in existing:
                if not replace_existing:
                    continue
                old = existing[n]
                config.abs_path(old.file_path).unlink(missing_ok=True)
                session.delete(old)
                session.flush()
            dest = folder / f"{n}{ext}"
            shutil.copyfile(it.path, dest)
            copied.append(dest)
            session.add(PackImage(
                pack_id=pack.id, original_index=n, original_filename=Path(it.filename).name,
                file_path=config.rel_path(dest), sha256=sha256_file(dest),
            ))
            added += 1
        session.flush()
    except Exception:
        for f in copied:
            f.unlink(missing_ok=True)
        if created_pack:
            try:
                shutil.rmtree(folder, ignore_errors=True)
            except OSError:
                pass
        raise
    discard_preview(preview)
    return pack, added


def set_active_pack(session: Session, pack_id: int) -> ImagePack:
    pack = session.get(ImagePack, pack_id)
    if pack is None:
        raise ServiceError("Gói ảnh không tồn tại", code="missing")
    for p in session.exec(select(ImagePack).where(ImagePack.brand_id == pack.brand_id, ImagePack.is_active == True)).all():  # noqa: E712
        p.is_active = False
        session.add(p)
    session.flush()
    pack.is_active = True
    session.add(pack)
    session.flush()
    return pack


def delete_pack(session: Session, pack_id: int) -> None:
    pack = session.get(ImagePack, pack_id)
    if pack is None:
        raise ServiceError("Gói ảnh không tồn tại", code="missing")
    if pack.is_active:
        raise ServiceError("Gói đang dùng, hãy chọn gói khác trước khi xóa", code="active")
    used = session.exec(
        select(func.count(func.distinct(ProductImage.product_id)))
        .join(PackImage, PackImage.id == ProductImage.pack_image_id)
        .where(PackImage.pack_id == pack_id)
    ).one()
    if used:
        raise ServiceError(f"Có {used} sản phẩm đã gắn ảnh từ gói này", code="in_use")
    brand = session.get(Brand, pack.brand_id)
    session.delete(pack)
    session.flush()
    if brand:
        shutil.rmtree(config.storage_dir("pictures", brand.code, str(pack_id)), ignore_errors=True)


# ---------------------------------------------------------------- gắn ảnh cho sản phẩm
def published_filenames(name: str, count: int, exts: list[str]) -> list[str]:
    safe = clean_filename(name) or "san-pham"
    return [f"{safe} {i + 1}{exts[i]}" for i in range(count)]


def sync_images(session: Session, product_id: int) -> dict:
    """REVIEWED + dải ảnh đủ -> tạo ``product_images`` (xóa cũ) và sang ``IMAGE_SYNCED``."""
    product = session.get(Product, product_id)
    if product is None:
        raise ServiceError("Sản phẩm không tồn tại", code="missing")
    label = product.sku_model or product.product_name or f"#{product.id}"
    if not product.image_pattern or not product.image_pattern.strip():
        raise ServiceError("Chưa có dải ảnh", code="no_pattern")
    wanted = parse_ranges(product.image_pattern)
    if not wanted:
        raise ServiceError("Chưa có dải ảnh", code="no_pattern")
    pack = session.get(ImagePack, product.image_pack_id) if product.image_pack_id else active_pack(session, product.brand_id)
    have: dict[int, PackImage] = {}
    if pack:
        have = {pi.original_index: pi for pi in session.exec(select(PackImage).where(PackImage.pack_id == pack.id)).all()}
    missing = [n for n in wanted if n not in have]
    if missing:
        nums = ", ".join(str(n) for n in missing)
        raise ServiceError(
            f"{label}: thiếu ảnh số {nums}, hãy nạp thêm trong Thư viện", code="missing_images", open_library="images"
        )
    content = session.exec(
        select(ProductContent).where(ProductContent.product_id == product.id, ProductContent.locale == "vi")
    ).first()
    base_name = product.product_name or (content.seo_title if content else "") or label
    for old in session.exec(select(ProductImage).where(ProductImage.product_id == product.id)).all():
        session.delete(old)
    session.flush()
    exts = [Path(have[n].file_path).suffix.lower() for n in wanted]
    names = published_filenames(base_name, len(wanted), exts)
    for i, n in enumerate(wanted):
        session.add(ProductImage(
            product_id=product.id, pack_image_id=have[n].id,
            image_role="THUMBNAIL" if i == 0 else "GALLERY", sort_order=i + 1, published_filename=names[i],
        ))
    session.flush()
    transition(
        session, product.id, "IMAGE_SYNCED", stage="MEDIA", action="IMAGE_SYNC",
        message=f"Đã gắn ảnh theo dải {product.image_pattern}",
    )
    return {"pattern": product.image_pattern, "count": len(wanted), "numbers": compact_ranges(wanted)}


def sync_images_job(product_id: int) -> dict:
    """Mở session riêng; khi thiếu ảnh vẫn ghi log WARNING (transaction chính đã rollback)."""
    try:
        with database.session_scope() as s:
            return sync_images(s, product_id)
    except ServiceError as e:
        if e.code == "missing_images":
            with database.session_scope() as s:
                log_event(s, product_id, "MEDIA", "IMAGE_SYNC", "WARNING", e.message)
        raise
