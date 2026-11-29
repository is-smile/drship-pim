"""Brand và sản phẩm: tạo, sửa ô theo luật khóa trạng thái, số liệu thẻ brand."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import func
from sqlmodel import Session, select

from core.models import (
    Brand, Catalog, ImagePack, PackImage, Product, ProductImage, ProductPublication,
    ProductSource, utcnow,
)
from core.utils import brand_code, is_valid_ranges, parse_ranges, slugify
from services.errors import ServiceError

# FRD-LIST-01: trạng thái cho phép sửa từng ô
_BEFORE_PUBLISHED = {"PENDING", "RAW_EXTRACTED", "AI_FAIL", "AI_GENERATED", "REVIEWED", "IMAGE_SYNCED", "CMS_FAIL"}
EDITABLE: dict[str, set[str]] = {
    "source_url": {"PENDING"},
    "catalog_pages": {"PENDING"},
    "sku_model": _BEFORE_PUBLISHED | {"PUBLISHED"},
    "image_pattern": {"PENDING", "RAW_EXTRACTED", "AI_FAIL", "AI_GENERATED", "REVIEWED"},
    "product_name": _BEFORE_PUBLISHED,
    "category_id": _BEFORE_PUBLISHED,
}
LOCK_HINTS = {
    "source_url": "Đã lấy dữ liệu, không sửa được Link/Page",
    "catalog_pages": "Đã lấy dữ liệu, không sửa được Link/Page",
    "image_pattern": "Đã gắn ảnh hoặc đã đăng, không sửa được dải ảnh",
    "product_name": "Đã đăng, không sửa được tên",
    "category_id": "Đã đăng, không sửa được danh mục",
}


# ---------------------------------------------------------------- brand
def list_brands(session: Session) -> list[Brand]:
    return list(session.exec(select(Brand).order_by(Brand.name)).all())


def create_brand(session: Session, name: str | None) -> Brand:
    """Tên trống -> "Name", "Name1", ... Tên gõ tay trùng -> báo lỗi."""
    typed = (name or "").strip()
    existing_names = {b.name.casefold() for b in session.exec(select(Brand)).all()}
    existing_codes = {b.code for b in session.exec(select(Brand)).all()}
    if typed:
        final = typed
        if final.casefold() in existing_names or brand_code(final) in existing_codes:
            raise ServiceError("Brand đã tồn tại", code="duplicate")
    else:
        final, i = "Name", 0
        while final.casefold() in existing_names or brand_code(final) in existing_codes:
            i += 1
            final = f"Name{i}"
    brand = Brand(name=final, code=brand_code(final))
    session.add(brand)
    session.flush()
    return brand


@dataclass
class BrandStats:
    total: int = 0
    pending_review: int = 0
    published: int = 0
    ai_fail: int = 0
    cms_fail: int = 0
    last_published_at: Any = None
    catalog_count: int = 0
    default_catalog: str | None = None
    image_count: int = 0
    pack_count: int = 0


def brand_stats(session: Session, brand_id: int) -> BrandStats:
    rows = session.exec(
        select(Product.status, func.count(Product.id)).where(Product.brand_id == brand_id).group_by(Product.status)
    ).all()
    by = dict(rows)
    st = BrandStats(
        total=sum(by.values()), pending_review=by.get("AI_GENERATED", 0), published=by.get("PUBLISHED", 0),
        ai_fail=by.get("AI_FAIL", 0), cms_fail=by.get("CMS_FAIL", 0),
    )
    st.last_published_at = session.exec(
        select(func.max(ProductPublication.published_at))
        .join(Product, Product.id == ProductPublication.product_id)
        .where(Product.brand_id == brand_id, ProductPublication.status == "PUBLISHED")
    ).one()
    catalogs = session.exec(select(Catalog).where(Catalog.brand_id == brand_id)).all()
    st.catalog_count = len(catalogs)
    st.default_catalog = next((c.title for c in catalogs if c.is_default), None)
    pack_ids = [p.id for p in session.exec(select(ImagePack).where(ImagePack.brand_id == brand_id)).all()]
    st.pack_count = len(pack_ids)
    if pack_ids:
        st.image_count = session.exec(select(func.count(PackImage.id)).where(PackImage.pack_id.in_(pack_ids))).one()
    return st


# ---------------------------------------------------------------- product
def _validate_range(value: str | None, label: str) -> None:
    if value and not is_valid_ranges(value):
        raise ServiceError(f"{label}: chỉ nhận số, dấu - và dấu ,", code="bad_range")


def add_product(
    session: Session, brand_id: int, *, link: str | None = None, model: str | None = None,
    page: str | None = None, image: str | None = None, name: str | None = None,
    category_id: int | None = None,
) -> Product:
    link = (link or "").strip() or None
    model = (model or "").strip() or None
    page = (str(page).strip() if page is not None else "") or None
    image = (str(image).strip() if image is not None else "") or None
    _validate_range(page, "Page")
    _validate_range(image, "Image")
    p = Product(
        brand_id=brand_id, sku_model=model, product_name=(name or "").strip() or None,
        source_type="WEB_SCRAPE" if link else "CATALOG_PDF", image_pattern=image, category_id=category_id,
    )
    session.add(p)
    session.flush()
    session.add(ProductSource(product_id=p.id, source_url=link, catalog_pages=page))
    session.flush()
    return p


def can_edit(status: str, field: str) -> bool:
    return status in EDITABLE.get(field, set())


def update_field(session: Session, product_id: int, field: str, value: Any) -> Product:
    """Sửa một ô ở List theo luật khóa theo trạng thái. Giá trị sai cú pháp -> ServiceError."""
    p = session.get(Product, product_id)
    if p is None:
        raise ServiceError("Sản phẩm không tồn tại", code="missing")
    if field not in EDITABLE:
        raise ServiceError("Ô này không sửa được", code="locked")
    if not can_edit(p.status, field):
        raise ServiceError(LOCK_HINTS.get(field, "Ô đang bị khóa"), code="locked")
    text = (str(value).strip() if value is not None else "") or None

    if field in ("source_url", "catalog_pages"):
        src = session.exec(select(ProductSource).where(ProductSource.product_id == product_id)).one()
        if field == "catalog_pages":
            _validate_range(text, "Page")
            src.catalog_pages = text
        else:
            src.source_url = text
            p.source_type = "WEB_SCRAPE" if text else "CATALOG_PDF"
        session.add(src)
    elif field == "image_pattern":
        _validate_range(text, "Image")
        p.image_pattern = text
    elif field == "category_id":
        p.category_id = int(value) if value not in (None, "", 0) else None
    elif field == "product_name":
        p.product_name = text
    else:
        setattr(p, field, text)
    p.updated_at = utcnow()
    session.add(p)
    session.flush()
    return p


def has_input(session: Session, product_id: int) -> bool:
    """Dòng có Link, hoặc cả Model và Page."""
    p = session.get(Product, product_id)
    src = session.exec(select(ProductSource).where(ProductSource.product_id == product_id)).first()
    if p is None or src is None:
        return False
    return bool(src.source_url) or bool(p.sku_model and src.catalog_pages)


# ---------------------------------------------------------------- bảng List
@dataclass
class GridRow:
    id: int
    status: str
    link: str | None
    page: str | None
    model: str | None
    image: str | None
    category_id: int | None
    category: str | None
    name: str | None
    thumb: str | None
    missing: list[int]
    cms_url: str | None
    working: bool = False


def active_pack_numbers(session: Session, brand_id: int) -> set[int]:
    """Một truy vấn cho cả brand (không truy vấn từng dòng)."""
    rows = session.exec(
        select(PackImage.original_index)
        .join(ImagePack, ImagePack.id == PackImage.pack_id)
        .where(ImagePack.brand_id == brand_id, ImagePack.is_active == True)  # noqa: E712
    ).all()
    return set(rows)


def missing_numbers(pattern: str | None, available: set[int]) -> list[int]:
    try:
        wanted = parse_ranges(pattern)
    except ValueError:
        return []
    return [n for n in wanted if n not in available]


def list_rows(session: Session, brand_id: int) -> list[GridRow]:
    from core.models import Category
    cats = {c.id: c.name for c in session.exec(select(Category)).all()}
    available = active_pack_numbers(session, brand_id)
    products = session.exec(select(Product).where(Product.brand_id == brand_id).order_by(Product.id)).all()
    ids = [p.id for p in products]
    srcs = {s.product_id: s for s in session.exec(select(ProductSource).where(ProductSource.product_id.in_(ids))).all()} if ids else {}
    pubs = {
        x.product_id: x for x in session.exec(
            select(ProductPublication).where(ProductPublication.product_id.in_(ids), ProductPublication.locale == "vi")
        ).all()
    } if ids else {}
    thumbs: dict[int, str] = {}
    if ids:
        for pi, pk in session.exec(
            select(ProductImage, PackImage)
            .join(PackImage, PackImage.id == ProductImage.pack_image_id)
            .where(ProductImage.product_id.in_(ids), ProductImage.image_role == "THUMBNAIL")
        ).all():
            thumbs[pi.product_id] = pk.file_path
    out: list[GridRow] = []
    for p in products:
        s = srcs.get(p.id)
        pub = pubs.get(p.id)
        out.append(GridRow(
            id=p.id, status=p.status, link=s.source_url if s else None, page=s.catalog_pages if s else None,
            model=p.sku_model, image=p.image_pattern, category_id=p.category_id,
            category=cats.get(p.category_id), name=p.product_name, thumb=thumbs.get(p.id),
            missing=missing_numbers(p.image_pattern, available), cms_url=pub.cms_url if pub else None,
        ))
    return out


def slug_for(name: str) -> str:
    return slugify(name)
