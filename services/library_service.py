"""Thư viện catalog PDF của brand (nạp, chặn trùng, mặc định, xóa có chặn)."""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader
from sqlalchemy import func
from sqlmodel import Session, select

from core import config
from core.models import Brand, Catalog, ProductSource
from core.utils import sha256_file
from services.errors import ServiceError

MAX_PDF_BYTES = 200 * 1024 * 1024


@dataclass
class CatalogRow:
    id: int
    title: str
    page_count: int
    uploaded_at: object
    is_default: bool
    used_by: int
    file_path: str


def list_catalogs(session: Session, brand_id: int) -> list[CatalogRow]:
    cats = session.exec(select(Catalog).where(Catalog.brand_id == brand_id).order_by(Catalog.uploaded_at)).all()
    out = []
    for c in cats:
        used = session.exec(select(func.count(ProductSource.id)).where(ProductSource.catalog_id == c.id)).one()
        out.append(CatalogRow(c.id, c.title, c.page_count, c.uploaded_at, c.is_default, used, c.file_path))
    return out


def default_catalog(session: Session, brand_id: int) -> Catalog | None:
    return session.exec(
        select(Catalog).where(Catalog.brand_id == brand_id, Catalog.is_default == True)  # noqa: E712
    ).first()


def add_catalog(session: Session, brand_id: int, src_file: str | Path, title: str | None = None) -> Catalog:
    src = Path(src_file)
    brand = session.get(Brand, brand_id)
    if brand is None:
        raise ServiceError("Brand không tồn tại", code="missing")
    if src.suffix.lower() != ".pdf":
        raise ServiceError("Không đọc được file PDF", code="not_pdf")
    if src.stat().st_size > MAX_PDF_BYTES:
        raise ServiceError("File vượt 200 MB, không nạp", code="too_big")
    try:
        reader = PdfReader(str(src))
        if reader.is_encrypted:
            raise ValueError("encrypted")
        pages = len(reader.pages)
        if pages < 1:
            raise ValueError("empty")
    except Exception:
        raise ServiceError("Không đọc được file PDF", code="bad_pdf")
    digest = sha256_file(src)
    dup = session.exec(select(Catalog).where(Catalog.brand_id == brand_id, Catalog.sha256 == digest)).first()
    if dup:
        raise ServiceError("File này đã có trong thư viện (trùng nội dung), không nạp lại", code="duplicate")
    folder = config.storage_dir("catalogs", brand.code)
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"{digest}.pdf"
    if not dest.exists():
        shutil.copyfile(src, dest)
    has_default = default_catalog(session, brand_id) is not None
    cat = Catalog(
        brand_id=brand_id, title=title or src.stem, file_path=config.rel_path(dest), sha256=digest,
        page_count=pages, is_default=not has_default,
    )
    session.add(cat)
    session.flush()
    return cat


def set_default(session: Session, catalog_id: int) -> Catalog:
    cat = session.get(Catalog, catalog_id)
    if cat is None:
        raise ServiceError("Catalog không tồn tại", code="missing")
    # Bỏ cờ cũ trước (chỉ mục duy nhất từng phần), rồi đặt cờ mới.
    for other in session.exec(select(Catalog).where(Catalog.brand_id == cat.brand_id, Catalog.is_default == True)).all():  # noqa: E712
        other.is_default = False
        session.add(other)
    session.flush()
    cat.is_default = True
    session.add(cat)
    session.flush()
    return cat


def delete_catalog(session: Session, catalog_id: int) -> None:
    cat = session.get(Catalog, catalog_id)
    if cat is None:
        raise ServiceError("Catalog không tồn tại", code="missing")
    used = session.exec(select(func.count(ProductSource.id)).where(ProductSource.catalog_id == catalog_id)).one()
    if used:
        raise ServiceError(
            f"Còn {used} sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước", code="in_use"
        )
    was_default, brand_id, path = cat.is_default, cat.brand_id, cat.file_path
    session.delete(cat)
    session.flush()
    if was_default:
        nxt = session.exec(select(Catalog).where(Catalog.brand_id == brand_id).order_by(Catalog.uploaded_at)).first()
        if nxt:
            nxt.is_default = True
            session.add(nxt)
            session.flush()
    # File chỉ xóa khi không catalog nào khác còn trỏ tới.
    if not session.exec(select(Catalog).where(Catalog.file_path == path)).first():
        config.abs_path(path).unlink(missing_ok=True)
