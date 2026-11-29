"""Màn hình Publish (bản VI, 6 bước): thẻ lọc, bảng trạng thái CMS, panel chạy, thẻ lỗi."""
from __future__ import annotations

import os
from dataclasses import dataclass

from nicegui import ui
from sqlmodel import select

from core import config, database
from core.models import Brand, Category, Product, ProductPublication
from services import cms_publisher_service as pub
from services import jobs, product_service as ps
from services.errors import ServiceError
from services.task_queue import get_queue
from ui import theme
from ui.theme import esc

FILTERS = (("all", "Tất cả", "#8A93A6"), ("ready", "Sẵn sàng đăng", "#5329AE"), ("running", "Đang đăng", "#2457D6"),
           ("fail", "CMS lỗi", "#A4161A"), ("done", "Đã đăng", "#14602C"))
STEP_ICON = {"todo": ("○", "#8A93A6", "transparent"), "running": ("•", "#fff", "#2457D6"), "done": ("✓", "#14602C", "#D6F2DE"),
             "error": ("!", "#A4161A", "#FDE0E0"), "skipped": ("–", "#8A93A6", "transparent")}


@dataclass
class Row:
    id: int
    model: str
    name: str
    category: str | None
    status: str
    chip: str
    published_at: object
    cms_url: str | None
    cms_id: str | None
    last_error: str | None
    failed_step: str | None
    pub_status: str | None


def _load_rows(brand_id: int, running: int | None, pending: list[int]) -> list[Row]:
    out: list[Row] = []
    with database.session_scope() as s:
        cats = {c.id: c.name for c in s.exec(select(Category)).all()}
        pubs = {x.product_id: x for x in s.exec(select(ProductPublication).where(ProductPublication.locale == "vi")).all()}
        for p in s.exec(select(Product).where(Product.brand_id == brand_id).order_by(Product.id)).all():
            if p.status not in ("IMAGE_SYNCED", "CMS_FAIL", "PUBLISHED"):
                continue
            x = pubs.get(p.id)
            if p.id == running:
                chip = "running"
            elif p.id in pending:
                chip = f"queue:{pending.index(p.id) + 1}"
            else:
                chip = {"IMAGE_SYNCED": "ready", "CMS_FAIL": "fail", "PUBLISHED": "done"}[p.status]
            out.append(Row(p.id, p.sku_model or f"#{p.id}", p.product_name or "", cats.get(p.category_id), p.status, chip,
                           x.published_at if x else None, x.cms_url if x else None, x.cms_product_id if x else None,
                           x.last_error if x else None, x.failed_step if x else None, x.status if x else None))
    return out


def _chip(chip: str) -> str:
    if chip.startswith("queue:"):
        return f'<span class="chip" style="background:#DCE8FF;color:#1A47B8">Trong hàng đợi ({chip.split(":")[1]})</span>'
    label, bg, fg = {
        "ready": ("Sẵn sàng đăng", "#E9E0FF", "#5329AE"), "running": ("Đang đăng", "#DCE8FF", "#1A47B8"),
        "fail": ("CMS lỗi", "#FDE0E0", "#A4161A"), "done": ("Đã đăng", "#D6F2DE", "#14602C"),
    }[chip]
    return f'<span class="chip" style="background:{bg};color:{fg}">{label}</span>'


def _when(dt) -> str:
    if not dt:
        return "—"
    from datetime import datetime
    return f"{dt:%H:%M} hôm nay" if dt.date() == datetime.utcnow().date() else f"{dt:%d/%m/%Y}"


def register() -> None:
    @ui.page("/publish")
    def publish_page():
        q = get_queue()
        jobs.wire_queue(q)
        st = {"filter": "all", "cursor": theme.current_seq(), "digest": None}
        with database.session_scope() as s:
            brand_opts = {b.id: b.name for b in ps.list_brands(s)}
        bid = theme.selected_brand_id(list(brand_opts))
        with theme.frame("Publish"):
            with ui.row().classes("w-full items-center justify-between"):
                with ui.column().classes("gap-0"):
                    with ui.row().classes("items-center gap-3"):
                        brand_sel = ui.select(brand_opts, value=bid, on_change=lambda e: (theme.set_brand(e.value), render())).props("outlined dense").classes("w-56")
                        ui.label("Publish").classes("page-title")
                    st["session_lbl"] = ui.label("").classes("text-xs muted")
                go = ui.button("", on_click=lambda: publish_all()).props("no-caps unelevated color=primary").style("height:44px")
            cards_row = ui.row().classes("w-full gap-3")
            with ui.row().classes("w-full no-wrap gap-4 items-start"):
                table_box = ui.column().classes("grow gap-2").style("min-width:0")
                with ui.column().classes("card p-3 gap-2").style("width:380px"):
                    panel = ui.column().classes("w-full gap-2")

        # ------------------------------------------------------------ vẽ
        def render() -> None:
            b = theme.selected_brand_id(list(brand_opts))
            if b is None:
                table_box.clear()
                with table_box:
                    ui.label("Chưa có brand. Hãy tạo brand ở tab List.").classes("muted")
                return
            rows = _load_rows(b, q.cms_running(), q.cms_pending())
            st["rows"] = rows
            ready = [r for r in rows if r.chip == "ready"]
            go.set_text(f"▶ Đăng {len(ready)} sản phẩm sẵn sàng")
            st["session_lbl"].set_text("CMS: m2mstore · " + ("phiên đăng nhập hợp lệ" if pub.RUN.session_ok else "chưa đăng nhập"))
            counts = {"all": len(rows), "ready": len(ready), "running": sum(1 for r in rows if r.chip in ("running",) or r.chip.startswith("queue")),
                      "fail": sum(1 for r in rows if r.chip == "fail"), "done": sum(1 for r in rows if r.chip == "done")}
            cards_row.clear()
            with cards_row:
                for key, label, color in FILTERS:
                    sel = st["filter"] == key
                    with ui.card().classes("card px-4 py-2 cursor-pointer").style("min-width:150px;border:2px solid " + ("var(--primary)" if sel else "var(--border)")).on("click", lambda _, k=key: set_filter(k)):
                        with ui.row().classes("items-center gap-2"):
                            ui.element("span").style(f"width:10px;height:10px;border-radius:50%;background:{color}")
                            ui.label(label).classes("text-sm")
                        ui.label(str(counts[key])).classes("text-xl font-bold")
            shown = [r for r in rows if st["filter"] == "all" or (st["filter"] == "running" and (r.chip == "running" or r.chip.startswith("queue")))
                     or r.chip == st["filter"]]
            table_box.clear()
            with table_box:
                if st["filter"] == "fail":
                    for r in shown:
                        error_card(r)
                with ui.card().classes("card w-full p-0"):
                    with ui.row().classes("w-full no-wrap px-3 py-2 label-caps").style("background:var(--bg-page)"):
                        for t, w in (("Model", 90), ("Product", None), ("Danh mục", 130), ("Trạng thái CMS", 150), ("Đăng lúc", 110), ("Bài viết", 120), ("Hành động", 150)):
                            ui.label(t).classes("grow" if w is None else "").style(f"width:{w}px" if w else "")
                    if not shown:
                        ui.label("Chưa có sản phẩm sẵn sàng. Gắn ảnh ở tab List để đưa sản phẩm vào đây.").classes("muted p-4 text-sm")
                    for r in shown:
                        bg = "#F3F7FF" if r.chip == "running" else "#fff"
                        with ui.row().classes("w-full no-wrap items-center px-3 py-2").style(f"background:{bg};border-top:1px solid var(--border-soft)"):
                            ui.label(r.model).classes("font-bold").style("width:90px")
                            ui.label(r.name).classes("grow text-sm")
                            ui.label(r.category or "Chưa phân loại").style("width:130px;" + ("" if r.category else "color:var(--muted)"))
                            ui.html(_chip(r.chip)).style("width:150px")
                            ui.label(_when(r.published_at)).classes("text-sm").style("width:110px")
                            with ui.element("div").style("width:120px"):
                                if r.cms_url:
                                    ui.link(f"#{r.cms_id or ''} ↗ m2mstore.vn", r.cms_url, new_tab=True).classes("text-sm")
                                else:
                                    ui.label("—")
                            with ui.row().classes("gap-1 no-wrap").style("width:150px"):
                                actions(r)
            draw_panel()

        def actions(r: Row) -> None:
            if r.chip == "running":
                ui.button("Dừng", on_click=lambda _, i=r.id: stop(i)).props("flat dense no-caps color=negative")
            elif r.chip == "ready":
                ui.button("Đăng CMS", on_click=lambda _, i=r.id: publish_one(i)).props("outline dense no-caps")
            elif r.chip == "fail":
                ui.button("Thử lại CMS", on_click=lambda _, i=r.id: publish_one(i)).props("outline dense no-caps color=negative")
            elif r.chip == "done":
                b = ui.button("Xem trên web", on_click=lambda _, u=r.cms_url: ui.navigate.to(u, new_tab=True)).props("outline dense no-caps")
                b.set_enabled(bool(r.cms_url))

        def error_card(r: Row) -> None:
            if not r.last_error:
                return
            label = next((lbl for k, lbl in pub.PUBLISH_STEPS if k == r.failed_step), r.failed_step or "")
            step_no = pub.STEP_KEYS.index(r.failed_step) + 1 if r.failed_step in pub.STEP_KEYS else "?"
            n = pub.consecutive_failures(r.id)
            with ui.card().classes("w-full p-3 gap-1").style("background:#FFF5F5;border:1px solid #F3B7B7;border-radius:10px"):
                ui.label(f"{r.model} · CMS lỗi · Bước {step_no}: {label}").classes("font-bold").style("color:var(--danger)")
                ui.label(r.last_error).classes("text-sm")
                ui.label("Nội dung AI đã lưu nên thử lại không tốn token AI.").classes("text-xs muted")
                if n >= 3:
                    ui.label("Đã lỗi 3 lần, hãy xem log hoặc đăng thủ công").classes("text-xs font-semibold").style("color:var(--danger)")
                with ui.row().classes("gap-3 items-center"):
                    ui.button("Thử lại CMS", on_click=lambda _, i=r.id: publish_one(i)).props("outline dense no-caps color=negative")
                    ui.button("Xem log đầy đủ", on_click=lambda _, i=r.id: open_errors(i)).props("flat dense no-caps")

        def open_errors(pid: int) -> None:
            folder = config.storage_dir("errors", str(pid))
            if folder.exists():
                os.startfile(str(folder))  # Windows: mở thư mục lỗi
            else:
                theme.toast("Chưa có thư mục log cho sản phẩm này", "warn")

        def draw_panel() -> None:
            run = pub.RUN
            panel.clear()
            with panel:
                if run.product_id is None:
                    ui.label("Chưa có phiên đăng nào. Bấm “Đăng” để bắt đầu.").classes("muted text-sm")
                    return
                active = q.cms_running() == run.product_id
                with ui.row().classes("w-full items-center justify-between no-wrap"):
                    ui.label(("Đang đăng " if active else "Phiên gần nhất: ") + run.title).classes("font-bold text-sm")
                    if active:
                        ui.button("Dừng", on_click=lambda: stop(run.product_id)).props("flat dense no-caps color=negative")
                done = sum(1 for v in run.steps.values() if v in ("done", "skipped"))
                ui.label(f"Bước {min(done + (1 if active else 0), 6)} / 6 · còn {len(q.cms_pending())} sản phẩm trong hàng đợi").classes("text-xs muted")
                for key, label in pub.PUBLISH_STEPS:
                    state = run.steps.get(key, "todo")
                    sym, fg, bg = STEP_ICON[state]
                    with ui.row().classes("items-center gap-2 no-wrap"):
                        ui.label(sym).style(f"width:22px;height:22px;border-radius:50%;text-align:center;line-height:22px;font-weight:700;color:{fg};background:{bg};border:1px solid var(--border)")
                        ui.label(label).classes("text-sm").style(("font-weight:700;" if state == "running" else "") + ("text-decoration:line-through;color:var(--muted)" if state == "skipped" else ""))
                ui.label("Nhật ký").classes("label-caps mt-2")
                with ui.scroll_area().classes("log-box w-full").style("height:240px") as sa:
                    for line in run.log[-100:]:
                        ui.label(line).classes("text-xs").style("white-space:pre-wrap")
                    sa.scroll_to(percent=1.0)

        # ------------------------------------------------------------ thao tác
        def set_filter(k: str) -> None:
            st["filter"] = k
            render()

        def publish_one(pid: int) -> None:
            try:
                pos = jobs.start_publish(pid, q)
            except ServiceError as e:
                theme.toast(e.message, "error")
                return
            theme.toast("Đã thêm vào hàng đợi" + (f" (vị trí {pos})" if pos and pos > 1 else ""), "ok")
            render()

        def publish_all() -> None:
            b = theme.selected_brand_id(list(brand_opts))
            try:
                n = jobs.publish_ready(b, q)
            except ServiceError as e:
                theme.toast(e.message, "error")
                return
            theme.toast(f"Đã thêm {n} sản phẩm vào hàng đợi đăng", "ok")
            render()

        def stop(pid: int) -> None:
            q.request_stop(pid)
            theme.toast("Sẽ dừng sau bước đang chạy", "warn")

        def tick() -> None:
            sig = (q.cms_running(), tuple(q.cms_pending()), tuple(pub.RUN.steps.values()), len(pub.RUN.log), pub.RUN.session_ok)
            notes_cursor, notes = theme.drain_notices(st["cursor"])
            st["cursor"] = notes_cursor
            for kind, msg in notes:
                theme.toast(msg, kind)
            if sig != st["digest"] or notes:
                st["digest"] = sig
                render()

        if bid is not None:
            render()
        else:
            table_box.clear()
            with table_box:
                ui.label("Chưa có brand. Hãy tạo brand ở tab List.").classes("muted")
        ui.timer(1.0, tick)
