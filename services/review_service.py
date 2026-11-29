"""Hàng đợi duyệt, xác nhận tên, lưu từng ô ngay, Save / Next và tự duyệt khi hết giờ."""
from __future__ import annotations

from dataclasses import dataclass, field

from sqlmodel import Session, select

from core import config, database
from core.models import (
    AppSettings, Brand, Category, Product, ProductContent, ProductImage, PackImage, ProductSource, utcnow,
)
from core.state import log_event, transition
from core.utils import parse_ranges
from core.utils import slugify
from services import ai_service
from services.errors import ServiceError


@dataclass
class QueueItem:
    id: int
    model: str
    brand: str
    name: str | None


@dataclass
class ReviewData:
    id: int
    model: str | None
    brand_name: str
    category: str | None
    source_url: str | None
    pdf_path: str | None  # đường dẫn tương đối; giao diện đổi sang /media/...
    name: str | None
    keywords: str
    short_desc: str
    html: str
    slug: str
    keyword_count: int
    short_desc_limit: int
    timer_seconds: int
    on_timeout: str
    image_pattern: str | None
    pattern_numbers: list[int] = field(default_factory=list)


def queue(session: Session) -> list[QueueItem]:
    rows = session.exec(
        select(Product, Brand, ProductContent)
        .join(Brand, Brand.id == Product.brand_id)
        .join(ProductContent, (ProductContent.product_id == Product.id) & (ProductContent.locale == "vi"), isouter=True)
        .where(Product.status == "AI_GENERATED")
    ).all()
    rows.sort(key=lambda r: (r[1].name.casefold(), r[2].generated_at if r[2] else utcnow()))
    return [QueueItem(p.id, p.sku_model or f"#{p.id}", b.name, p.product_name) for p, b, _ in rows]


def queue_count(session: Session) -> int:
    return len(queue(session))


def next_in_queue(session: Session, after_id: int | None = None) -> int | None:
    items = queue(session)
    ids = [i.id for i in items if i.id != after_id]
    return ids[0] if ids else None


def get_review(session: Session, product_id: int) -> ReviewData:
    p = session.get(Product, product_id)
    if p is None or p.status != "AI_GENERATED":
        raise ServiceError("Sản phẩm không còn trong hàng đợi duyệt", code="not_in_queue")
    brand = session.get(Brand, p.brand_id)
    cfg = session.get(AppSettings, 1)
    src = session.exec(select(ProductSource).where(ProductSource.product_id == product_id)).one()
    c = session.exec(
        select(ProductContent).where(ProductContent.product_id == product_id, ProductContent.locale == "vi")
    ).first()
    cat = session.get(Category, p.category_id) if p.category_id else None
    try:
        nums = parse_ranges(p.image_pattern)
    except ValueError:
        nums = []
    return ReviewData(
        id=p.id, model=p.sku_model, brand_name=brand.name, category=cat.name if cat else None,
        source_url=src.source_url, pdf_path=src.raw_pdf_path, name=p.product_name,
        keywords=c.seo_keywords if c else "", short_desc=c.short_desc if c else "",
        html=c.full_content_html if c else "", slug=c.slug if c else "",
        keyword_count=cfg.keyword_count, short_desc_limit=cfg.short_desc_limit,
        timer_seconds=cfg.review_timer_seconds, on_timeout=cfg.on_timeout,
        image_pattern=p.image_pattern, pattern_numbers=nums,
    )


def count_keywords(text: str) -> int:
    return len([k for k in (text or "").replace("\n", ",").split(",") if k.strip()])


def warnings(data_keywords: str, short_desc: str, html: str, *, keyword_count: int, short_desc_limit: int) -> list[str]:
    out: list[str] = []
    n = count_keywords(data_keywords)
    if n != keyword_count:
        out.append(f"{n} / {keyword_count} từ khóa")
    if len(short_desc) > short_desc_limit:
        out.append(f"Mô tả ngắn dư {len(short_desc) - short_desc_limit} ký tự")
    return out


def confirm_name(session: Session, product_id: int, name: str) -> dict:
    """Lưu tên đã xác nhận, tạo slug. Trả cảnh báo brand và cờ ``changed`` so với tên AI đề xuất."""
    name = (name or "").strip()
    if not name:
        raise ServiceError("Tên sản phẩm không được để trống", code="empty")
    p = session.get(Product, product_id)
    if p is None or p.status != "AI_GENERATED":
        raise ServiceError("Sản phẩm không còn trong hàng đợi duyệt", code="not_in_queue")
    brand = session.get(Brand, p.brand_id)
    changed = (p.product_name or "").strip() != name
    p.product_name = name
    p.updated_at = utcnow()
    session.add(p)
    c = session.exec(
        select(ProductContent).where(ProductContent.product_id == product_id, ProductContent.locale == "vi")
    ).first()
    if c:
        c.slug = slugify(name)
        c.seo_title = name
        session.add(c)
    session.flush()
    return {
        "slug": slugify(name), "changed": changed,
        "brand_warning": ai_service.contains_brand(name, brand.name),
    }


_FIELDS = {"keywords": "seo_keywords", "short_desc": "short_desc", "html": "full_content_html"}


def save_field(session: Session, product_id: int, field_name: str, value: str) -> None:
    """Mỗi lần sửa xong một ô là lưu thật (không có bản nháp); đánh dấu nguồn MANUAL."""
    if field_name not in _FIELDS:
        raise ServiceError("Ô không hợp lệ", code="bad_field")
    c = session.exec(
        select(ProductContent).where(ProductContent.product_id == product_id, ProductContent.locale == "vi")
    ).first()
    if c is None:
        raise ServiceError("Sản phẩm chưa có nội dung", code="no_content")
    setattr(c, _FIELDS[field_name], value)
    c.source = "MANUAL"
    session.add(c)
    session.flush()


def finish_review(product_id: int, *, auto: bool = False) -> int | None:
    """Save / Next hoặc hết giờ: ``REVIEWED`` rồi trả id sản phẩm kế trong hàng đợi (hoặc None)."""
    with database.session_scope() as s:
        p = s.get(Product, product_id)
        if p is None:
            raise ServiceError("Sản phẩm không tồn tại", code="missing")
        c = s.exec(
            select(ProductContent).where(ProductContent.product_id == product_id, ProductContent.locale == "vi")
        ).first()
        if c is not None:
            c.reviewed_at = utcnow()
            s.add(c)
        transition(
            s, product_id, "REVIEWED", stage="REVIEW", action="REVIEW_SAVE",
            message="Tự duyệt do hết giờ" if auto else "Đã duyệt", log_status="WARNING" if auto else "SUCCESS",
        )
        s.flush()
        return next_in_queue(s, after_id=product_id)


def thumbnail_and_gallery(session: Session, brand_id: int, numbers: list[int]) -> tuple[str | None, list[str]]:
    """Tóm tắt ảnh ở cột trái Review (chỉ hiển thị, chưa gắn): thumbnail = số nhỏ nhất."""
    from services import media_service
    pack = media_service.active_pack(session, brand_id)
    if not pack or not numbers:
        return None, []
    have = {pi.original_index: pi.file_path for pi in session.exec(select(PackImage).where(PackImage.pack_id == pack.id)).all()}
    paths = [have[n] for n in numbers if n in have]
    return (paths[0] if paths else None), paths[1:]
