"""Máy trạng thái sản phẩm. Chỉ ``transition()`` được đổi ``products.status``."""
from __future__ import annotations

from sqlmodel import Session

from core.models import OnboardingLog, Product, utcnow

# FRD-GEN-01
TRANSITIONS: dict[str, set[str]] = {
    "PENDING": {"RAW_EXTRACTED"},
    "RAW_EXTRACTED": {"AI_GENERATED", "AI_FAIL"},
    "AI_FAIL": {"AI_GENERATED", "AI_FAIL"},
    "AI_GENERATED": {"REVIEWED"},
    "REVIEWED": {"IMAGE_SYNCED"},
    "IMAGE_SYNCED": {"PUBLISHED", "CMS_FAIL"},
    "CMS_FAIL": {"PUBLISHED", "CMS_FAIL"},
    "PUBLISHED": set(),
}

STATUS_LABELS = {
    "PENDING": "Chờ xử lý",
    "RAW_EXTRACTED": "Đã lấy dữ liệu",
    "AI_FAIL": "AI lỗi",
    "AI_GENERATED": "AI đã sinh",
    "REVIEWED": "Đã duyệt",
    "IMAGE_SYNCED": "Đã gắn ảnh",
    "CMS_FAIL": "CMS lỗi",
    "PUBLISHED": "Đã đăng",
}


class InvalidTransition(Exception):
    pass


def can_transition(src: str, dst: str) -> bool:
    return dst in TRANSITIONS.get(src, set())


def log_event(
    session: Session, product_id: int, stage: str, action: str, status: str = "SUCCESS",
    message: str | None = None, prompt_template_id: int | None = None, locale: str | None = None,
) -> OnboardingLog:
    row = OnboardingLog(
        product_id=product_id, stage=stage, action=action, status=status,
        message=message, prompt_template_id=prompt_template_id, locale=locale,
    )
    session.add(row)
    return row


def transition(
    session: Session, product_id: int, to_status: str, *,
    stage: str = "PHASE_1_DATA", action: str = "STATE", message: str | None = None,
    log_status: str = "SUCCESS",
) -> Product:
    """Đổi trạng thái đúng bảng chuyển tiếp; ghi ``updated_at`` và log cùng transaction.

    Caller tự commit (``session_scope`` làm việc đó).
    """
    product = session.get(Product, product_id)
    if product is None:
        raise InvalidTransition(f"Sản phẩm #{product_id} không tồn tại")
    if not can_transition(product.status, to_status):
        raise InvalidTransition(f"Không thể chuyển {product.status} -> {to_status}")
    old = product.status
    product.status = to_status
    product.updated_at = utcnow()
    session.add(product)
    log_event(
        session, product_id, stage, action, log_status,
        message or f"{old} -> {to_status}",
    )
    session.flush()
    return product
