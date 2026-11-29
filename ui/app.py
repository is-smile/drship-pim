"""Điểm chạy ứng dụng: ``python -m ui.app`` (hoặc ``python main.py``)."""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nicegui import app, ui  # noqa: E402

from core import config, database  # noqa: E402
from services import cms_publisher_service, jobs  # noqa: E402
from services.task_queue import Event, get_queue  # noqa: E402
from ui import theme  # noqa: E402
from ui.pages import help_page, list_page, publish_page, review_page, settings_page  # noqa: E402


def setup_logging() -> None:
    """``logs/app.log`` xoay vòng (10 MB × 5). Không bao giờ ghi bí mật."""
    folder = config.BASE_DIR / "logs"
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(folder / "app.log", maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


def _label_for(product_id: int) -> str:
    from core.models import Product
    with database.session_scope() as s:
        p = s.get(Product, product_id)
        return (p.sku_model or p.product_name or f"#{product_id}") if p else f"#{product_id}"


def on_queue_event(ev: Event) -> None:
    """Luồng nền -> thông báo cho giao diện (các trang đọc bằng ``drain_notices``)."""
    label = _label_for(ev.product_id)
    names = {"SOURCE": "GĐ1", "AI": "AI", "PUBLISH": "Đăng CMS"}
    name = names.get(ev.kind, ev.kind)
    if ev.phase == "finished":
        msg = f"{label} đã đăng bản tiếng Việt" if ev.kind == "PUBLISH" else f"{label}: xong {name}"
        theme.publish_notice("ok", msg)
    elif ev.phase == "failed":
        theme.publish_notice("error", f"{label}: {ev.message or 'lỗi ' + name}")
    elif ev.phase == "stopped":
        theme.publish_notice("warn", f"{label}: đã dừng")
    elif ev.phase == "queued" and ev.kind == "PUBLISH" and ev.position > 1:
        theme.publish_notice("info", f"{label}: đã thêm vào hàng đợi (vị trí {ev.position})")


def startup() -> None:
    database.configure()
    database.init_db()
    database.daily_backup()
    cms_publisher_service.cleanup_old_errors()
    storage = config.storage_dir()
    storage.mkdir(parents=True, exist_ok=True)
    app.add_static_files("/media", str(storage))  # ảnh và PDF phục vụ qua /media
    q = jobs.wire_queue(get_queue())
    q.subscribe(on_queue_event)


def main(port: int = 8080, show: bool = True) -> None:
    setup_logging()
    startup()
    for module in (list_page, review_page, publish_page, settings_page, help_page):
        module.register()
    app.on_shutdown(cms_publisher_service.close_browser)
    ui.run(title="SmartPost RPA", port=port, reload=False, show=show, favicon="📦", language="vi", storage_secret=None)


if __name__ in {"__main__", "__mp_main__"}:
    main()
