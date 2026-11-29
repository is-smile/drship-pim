"""Nút hành động ở List/Publish: kiểm tra đầu vào, rồi đưa job vào ``task_queue``.

Mọi tác vụ chậm chạy nền; giao diện chỉ gọi các hàm ``start_*`` và nghe sự kiện của hàng đợi.
"""
from __future__ import annotations

from sqlmodel import select

from core import config, database
from core.models import Product
from services import ai_service, cms_publisher_service, media_service, product_service, source_service
from services.errors import ServiceError
from services.task_queue import TaskQueue, get_queue

# Hành động theo trạng thái (FRD-LIST-05): (nhãn nút, kiểu job)
ACTIONS: dict[str, tuple[str, str]] = {
    "PENDING": ("Chạy GĐ1", "SOURCE"),
    "RAW_EXTRACTED": ("Chạy AI", "AI"),
    "AI_FAIL": ("Thử lại AI", "AI"),
    "AI_GENERATED": ("Mở Review", "REVIEW"),
    "REVIEWED": ("Gắn ảnh", "SYNC"),
    "IMAGE_SYNCED": ("Đăng CMS", "PUBLISH"),
    "CMS_FAIL": ("Thử lại CMS", "PUBLISH"),
    "PUBLISHED": ("Xem trên web", "VIEW"),
}


def wire_queue(q: TaskQueue | None = None) -> TaskQueue:
    q = q or get_queue()
    q.on_cms_idle = cms_publisher_service.close_browser
    return q


def start_source(product_id: int, q: TaskQueue | None = None) -> bool:
    q = q or get_queue()
    with database.session_scope() as s:
        if not product_service.has_input(s, product_id):
            raise ServiceError("Dòng này chưa có Link hoặc Page", code="no_input")
    return q.submit_general("SOURCE", product_id, lambda: source_service.run_phase1(product_id))


def start_ai(product_id: int, q: TaskQueue | None = None) -> bool:
    q = q or get_queue()
    if not config.has_secret("LLM_API_KEY"):
        raise ServiceError("Chưa có API Key, kiểm tra Settings", code="no_key")  # không đổi trạng thái (AF4)
    return q.submit_general("AI", product_id, lambda: ai_service.run(product_id))


def sync_images(product_id: int) -> dict:
    """Gắn ảnh chạy tức thì (không gọi bên ngoài)."""
    return media_service.sync_images_job(product_id)


def start_publish(product_id: int, q: TaskQueue | None = None) -> int | None:
    """Trả vị trí trong hàng đợi đăng (None nếu đã có trong hàng đợi)."""
    q = q or get_queue()
    st = database.session_scope
    with st() as s:
        p = s.get(Product, product_id)
        if p is None or p.status not in ("IMAGE_SYNCED", "CMS_FAIL"):
            raise ServiceError("Sản phẩm chưa sẵn sàng để đăng", code="bad_state")
    if not (config.has_secret("CMS_EMAIL") and config.has_secret("CMS_PASSWORD")):
        raise ServiceError("Chưa cấu hình tài khoản CMS, kiểm tra Settings", code="no_cms_account")
    wire_queue(q)
    return q.submit_publish(
        product_id,
        lambda: cms_publisher_service.publish_product(product_id, stop_check=lambda: q.stop_requested(product_id)),
    )


def publish_ready(brand_id: int, q: TaskQueue | None = None) -> int:
    """"▶ Đăng n sản phẩm sẵn sàng": đưa mọi ``IMAGE_SYNCED`` của brand vào hàng đợi. Trả số sản phẩm đã thêm."""
    with database.session_scope() as s:
        ids = list(s.exec(
            select(Product.id).where(Product.brand_id == brand_id, Product.status == "IMAGE_SYNCED").order_by(Product.updated_at)
        ).all())
    if not ids:
        raise ServiceError("Chưa có sản phẩm sẵn sàng", code="none_ready")
    return sum(1 for pid in ids if start_publish(pid, q) is not None)
