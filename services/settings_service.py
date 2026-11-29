"""Cấu hình: bí mật vào ``.env``, tham số không bí mật vào ``app_settings``."""
from __future__ import annotations

from dataclasses import dataclass

from sqlmodel import Session

from core import config
from core.models import AppSettings
from services.errors import ServiceError

DEFAULTS = dict(keyword_count=10, short_desc_limit=480, review_timer_seconds=60, on_timeout="AUTO_NEXT_IF_NAME_CONFIRMED")
RANGES = dict(keyword_count=(1, 30), short_desc_limit=(100, 2000), review_timer_seconds=(10, 600))
ON_TIMEOUT = ("AUTO_NEXT_IF_NAME_CONFIRMED", "WAIT")


def get_settings(session: Session) -> AppSettings:
    return session.get(AppSettings, 1)


def validate_review(values: dict) -> dict[str, str]:
    """Trả {trường: lỗi}; rỗng = hợp lệ (giao diện tô viền đỏ và khóa nút Lưu)."""
    errors: dict[str, str] = {}
    for key, (lo, hi) in RANGES.items():
        try:
            v = int(values[key])
        except (TypeError, ValueError, KeyError):
            errors[key] = "Phải là số"
            continue
        if not lo <= v <= hi:
            errors[key] = f"Từ {lo} đến {hi}"
    if values.get("on_timeout") not in ON_TIMEOUT:
        errors["on_timeout"] = "Giá trị không hợp lệ"
    return errors


def save_review(session: Session, values: dict) -> AppSettings:
    errors = validate_review(values)
    if errors:
        raise ServiceError("Cấu hình Review không hợp lệ: " + "; ".join(f"{k}: {v}" for k, v in errors.items()), code="invalid")
    cfg = get_settings(session)
    cfg.keyword_count = int(values["keyword_count"])
    cfg.short_desc_limit = int(values["short_desc_limit"])
    cfg.review_timer_seconds = int(values["review_timer_seconds"])
    cfg.on_timeout = values["on_timeout"]
    session.add(cfg)
    session.flush()
    return cfg


@dataclass
class CredentialStatus:
    llm_key: bool
    cms_email: bool
    cms_password: bool

    @property
    def complete(self) -> bool:
        return self.llm_key and self.cms_email and self.cms_password


def credential_status() -> CredentialStatus:
    return CredentialStatus(
        llm_key=config.has_secret("LLM_API_KEY"), cms_email=config.has_secret("CMS_EMAIL"),
        cms_password=config.has_secret("CMS_PASSWORD"),
    )


def save_credentials(session: Session, *, model: str, api_key: str = "", cms_email: str = "", cms_password: str = "") -> None:
    """Ô bí mật để trống = giữ giá trị cũ. Bí mật chỉ ghi vào ``.env``, không vào database."""
    model = (model or "").strip()
    if not model:
        raise ServiceError("Tên model không được để trống", code="invalid")
    st = credential_status()
    if not (api_key.strip() or st.llm_key):
        raise ServiceError("Thiếu API Key Gemini", code="invalid")
    if not (cms_email.strip() or st.cms_email):
        raise ServiceError("Thiếu tài khoản CMS", code="invalid")
    if not (cms_password.strip() or st.cms_password):
        raise ServiceError("Thiếu mật khẩu CMS", code="invalid")
    try:
        config.write_env({
            "LLM_API_KEY": api_key.strip(), "CMS_EMAIL": cms_email.strip(), "CMS_PASSWORD": cms_password.strip(),
        })
    except OSError as e:
        raise ServiceError("Không ghi được file .env", code="env_write") from e
    cfg = get_settings(session)
    cfg.llm_model = model
    session.add(cfg)
    session.flush()
