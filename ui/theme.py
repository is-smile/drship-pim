"""Màu, chip trạng thái, thanh menu, toast và các tiện ích dùng chung cho mọi trang."""
from __future__ import annotations

import html
import threading
from collections import deque
from contextlib import contextmanager

from nicegui import app, ui
from sqlmodel import select

from core import config, database
from core.state import STATUS_LABELS
from services import review_service

# Token màu (UI_SPEC_MVP mục 1.2)
CSS = """
:root { --bg-page:#F4F5F8; --primary:#2457D6; --primary-dark:#1A47B8; --primary-soft:#EEF3FF;
  --text:#1B1F29; --muted:#5B6475; --border:#D5DAE3; --border-soft:#E3E6EC;
  --danger:#A4161A; --danger-bg:#FDE0E0; --warn:#7A4A00; --warn-bg:#FFEBC2; --ok:#14602C; --ok-bg:#D6F2DE; }
body { background: var(--bg-page); color: var(--text); font-family: Inter, system-ui, 'Segoe UI', sans-serif; font-size: 14px; }
.nav { background:#1F2430; height:44px; }
.nav .tab { color:#C3CAD9; padding:0 16px; height:44px; display:flex; align-items:center; font-weight:600; font-size:13px; cursor:pointer; border-bottom:3px solid transparent; text-decoration:none; }
.nav .tab.active { background:#2C3447; color:#fff; border-bottom-color:#5B8CFF; }
.card { background:#fff; border:1px solid var(--border); border-radius:10px; }
.btn { height:40px; border:1px solid var(--border); border-radius:8px; background:#fff; font-weight:600; font-size:13px; padding:0 14px; cursor:pointer; }
.btn-primary { background:var(--primary); color:#fff; border-color:var(--primary); }
.muted { color: var(--muted); }
.q-btn { white-space: nowrap; }
.chip { display:inline-block; border-radius:999px; padding:4px 10px; font-size:12px; font-weight:600; }
.page-title { font-size:22px; font-weight:700; }
.card-title { font-size:15px; font-weight:700; }
.label-caps { font-size:12px; font-weight:700; text-transform:uppercase; color:var(--muted); }
.miss { color:var(--danger); font-size:11px; font-weight:700; }
.act { display:inline-block; border:1px solid var(--border); border-radius:8px; padding:6px 10px; font-weight:600; font-size:12px; background:#fff; cursor:pointer; }
.act.danger { color:var(--danger); border-color:var(--danger); }
.act.busy { opacity:.5; cursor:not-allowed; }
.ag-theme-quartz { --ag-row-height:56px; --ag-header-height:44px; --ag-font-size:13px; }
.ag-cell .chip, .ag-cell .act { line-height:1.3; vertical-align:middle; }
.ag-cell { display:flex; align-items:center; }
.thumb { width:44px; height:44px; background:#E8EBF1; border-radius:6px; object-fit:cover; display:block; }
.drop { border:2px dashed var(--border); border-radius:10px; background:#fff; }
.log-box { font-family: Consolas, monospace; font-size:12px; background:#fff; border:1px solid var(--border); border-radius:8px; }
"""

STATUS_COLORS = {
    "PENDING": ("#E8EBF1", "#3B4252"), "RAW_EXTRACTED": ("#DCE8FF", "#1A47B8"), "AI_FAIL": ("#FDE0E0", "#A4161A"),
    "AI_GENERATED": ("#FFEBC2", "#7A4A00"), "REVIEWED": ("#D4F1EE", "#0B5F59"), "IMAGE_SYNCED": ("#E9E0FF", "#5329AE"),
    "CMS_FAIL": ("#FDE0E0", "#A4161A"), "PUBLISHED": ("#D6F2DE", "#14602C"),
}
TABS = (("List", "/"), ("Review", "/review"), ("Publish", "/publish"), ("Settings", "/settings"), ("Help", "/help"))


def esc(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def chip_html(status: str) -> str:
    bg, fg = STATUS_COLORS.get(status, ("#E8EBF1", "#3B4252"))
    return f'<span class="chip" style="background:{bg};color:{fg}">{esc(STATUS_LABELS.get(status, status))}</span>'


def media_url(rel_path: str | None) -> str | None:
    """``storage/pictures/...`` -> ``/media/pictures/...`` (thư mục storage được phục vụ ở /media)."""
    if not rel_path:
        return None
    p = rel_path.replace("\\", "/")
    return "/media/" + p[len("storage/"):] if p.startswith("storage/") else None


# ---------------------------------------------------------------- toast và bus thông báo giữa luồng nền và giao diện
_bus: deque = deque(maxlen=200)
_seq = 0
_bus_lock = threading.Lock()


def publish_notice(kind: str, message: str) -> None:
    """Gọi từ luồng nền (sự kiện hàng đợi). Mỗi trang đọc bằng ``drain_notices``."""
    global _seq
    with _bus_lock:
        _seq += 1
        _bus.append((_seq, kind, message))


def current_seq() -> int:
    return _seq


def drain_notices(cursor: int) -> tuple[int, list[tuple[str, str]]]:
    with _bus_lock:
        items = [(k, m) for s, k, m in _bus if s > cursor]
        return _seq, items


def toast(message: str, kind: str = "info") -> None:
    ui.notify(message, position="bottom", timeout=2600, type={"error": "negative", "warn": "warning", "ok": "positive"}.get(kind, "info"))


def selected_brand_id(valid_ids: list[int]) -> int | None:
    bid = app.storage.general.get("brand_id")
    if bid in valid_ids:
        return bid
    bid = valid_ids[0] if valid_ids else None
    app.storage.general["brand_id"] = bid
    return bid


def set_brand(brand_id: int) -> None:
    app.storage.general["brand_id"] = brand_id


@contextmanager
def frame(active: str):
    """Khung chung: thanh menu 44px (List, Review, Publish, Settings, Help) và nền trang."""
    ui.add_css(CSS)
    ui.page_title("SmartPost RPA")
    with ui.row().classes("nav w-full items-center no-wrap gap-0 px-3"):
        ui.html('<div style="width:18px;height:18px;background:#5B8CFF;border-radius:4px;margin-right:8px"></div>')
        ui.label("SmartPost RPA").classes("text-white font-bold text-sm mr-4")
        with database.session_scope() as s:
            n = review_service.queue_count(s)
        for name, href in TABS:
            label = f"{name} · {n}" if name == "Review" and n > 0 else name
            ui.link(label, href).classes("tab" + (" active" if name == active else "")).style("text-decoration:none")
    with ui.column().classes("w-full p-4 gap-4"):
        yield


def confirm_dialog(message: str, on_yes, *, yes: str = "Đồng ý", no: str = "Hủy", danger: bool = False):
    with ui.dialog() as dlg, ui.card().classes("card p-5").style("min-width:380px"):
        ui.label(message).classes("text-sm")
        with ui.row().classes("justify-end w-full gap-2 mt-3"):
            ui.button(no, on_click=dlg.close).props("flat no-caps")
            def go():
                dlg.close()
                on_yes()
            ui.button(yes, on_click=go).props("no-caps unelevated" + (" color=negative" if danger else " color=primary"))
    dlg.open()
    return dlg


def to_cn(value) -> str:
    return "" if value is None else str(value)
