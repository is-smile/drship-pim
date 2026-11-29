"""Màn hình Review (chỉ bản tiếng Việt): xác nhận tên, đồng hồ, Adjust, Save / Next, PDF đối chiếu."""
from __future__ import annotations

from nicegui import run, ui

from core import config, database
from services import ai_service, review_service as rv
from services.errors import ServiceError
from ui import theme
from ui.theme import esc


def register() -> None:
    @ui.page("/review")
    def review_page(id: int | None = None):
        st = {
            "pid": id, "confirmed": False, "remaining": 0, "total": 0, "paused": False,
            "dirty": False, "regenerating": False, "preview_html": False, "data": None, "saved_at": "",
        }
        with theme.frame("Review"):
            root = ui.row().classes("w-full no-wrap gap-4 items-start")

        # ------------------------------------------------------------ nạp dữ liệu
        def load_current() -> None:
            with database.session_scope() as s:
                items = rv.queue(s)
                if st["pid"] not in [i.id for i in items]:
                    st["pid"] = items[0].id if items else None
                st["data"] = rv.get_review(s, st["pid"]) if st["pid"] else None
            d = st["data"]
            st["confirmed"] = False
            st["paused"] = False
            st["total"] = st["remaining"] = d.timer_seconds if d else 0
            st["preview_html"] = False

        def go_to(pid: int | None) -> None:
            st["pid"] = pid
            load_current()
            render()

        # ------------------------------------------------------------ hiển thị
        def render() -> None:
            root.clear()
            d = st["data"]
            with database.session_scope() as s:
                items = rv.queue(s)
                thumb, gallery = (None, [])
                if d:
                    from core.models import Product
                    p = s.get(Product, d.id)
                    thumb, gallery = rv.thumbnail_and_gallery(s, p.brand_id, d.pattern_numbers)
            with root:
                # cột trái: hàng đợi
                with ui.column().classes("gap-2").style("width:280px"):
                    ui.label(f"Hàng đợi duyệt · {len(items)}").classes("card-title")
                    find = ui.input(placeholder="Tìm model trong hàng đợi").props("outlined dense clearable").classes("w-full")
                    box = ui.column().classes("w-full gap-1")

                    def draw_queue(text: str = "") -> None:
                        box.clear()
                        with box:
                            last = None
                            for it in items:
                                if text and text.lower() not in (it.model or "").lower():
                                    continue
                                if it.brand != last:
                                    ui.label(it.brand).classes("label-caps mt-2")
                                    last = it.brand
                                cur = d is not None and it.id == d.id
                                with ui.row().classes("w-full items-center justify-between no-wrap px-3 py-2 cursor-pointer").style(
                                    "border-radius:8px;border:1px solid " + ("var(--primary);background:var(--primary-soft)" if cur else "var(--border);background:#fff")
                                ).on("click", lambda _, i=it.id: go_to(i)):
                                    ui.label(("› " if cur else "") + it.model).classes("font-semibold text-sm")
                                    ui.label("Đang duyệt" if cur else "Chờ").classes("text-xs muted")

                    draw_queue()
                    find.on_value_change(lambda e: draw_queue(e.value or ""))
                    if d and (thumb or gallery):
                        with ui.card().classes("card w-full p-3 gap-1"):
                            ui.label("Thumbnail").classes("label-caps")
                            if thumb and theme.media_url(thumb):
                                ui.image(theme.media_url(thumb)).classes("w-24")
                            ui.label(f"Gallery · {len(gallery)} ảnh").classes("label-caps mt-2")
                            with ui.row().classes("gap-1"):
                                for g in gallery[:6]:
                                    if theme.media_url(g):
                                        ui.image(theme.media_url(g)).classes("w-12")
                if d is None:
                    with ui.column().classes("grow items-center gap-2 py-16 card"):
                        ui.label("None").classes("text-2xl font-bold")
                        ui.label("Không còn sản phẩm nào cần duyệt.").classes("muted")
                        ui.button("Về danh sách", on_click=lambda: ui.navigate.to("/")).props("no-caps unelevated color=primary")
                    return
                # cột giữa: trường nội dung
                with ui.column().classes("grow gap-3").style("min-width:0"):
                    draw_top(d)
                    draw_fields(d)
                # cột phải: PDF
                with ui.column().classes("gap-2").style("width:40%;min-width:360px"):
                    pdf = theme.media_url(d.pdf_path)
                    if pdf:
                        ui.element("iframe").props(f'src="{pdf}"').style("width:100%;height:80vh;border:1px solid var(--border);border-radius:8px;background:#fff")
                    else:
                        with ui.column().classes("card p-6 items-center gap-2"):
                            ui.label("Chưa có tài liệu PDF").classes("font-bold")
                            if d.source_url:
                                ui.link("Mở trang nguồn ↗", d.source_url, new_tab=True)

        def draw_top(d) -> None:
            with ui.row().classes("w-full items-center justify-between no-wrap card px-4 py-2"):
                with ui.column().classes("gap-0"):
                    ui.label(d.name or d.model or "").classes("font-bold")
                    ui.label(f"{d.brand_name} · {d.model or ''}").classes("text-xs muted")
                with ui.row().classes("items-center gap-3 no-wrap"):
                    ui.label("Lasting").classes("label-caps")
                    ui.label(f"mặc định {d.timer_seconds}s").classes("text-xs muted")
                    st["clock"] = ui.label("— s").classes("text-2xl font-bold")
                    st["bar"] = ui.linear_progress(value=0, show_value=False).props("size=4px").style("width:120px")
                    st["saved_lbl"] = ui.label("").classes("text-xs muted")
                    st["adjust"] = ui.button("Adjust (tạm dừng đếm giờ)", on_click=toggle_pause).props("outline no-caps")
                    st["next"] = ui.button("Save / Next", on_click=lambda: save_next(auto=False)).props("no-caps unelevated color=primary").style("height:44px")
                    for b in (st["adjust"], st["next"]):
                        b.set_enabled(False)

        def draw_fields(d) -> None:
            with ui.card().classes("card w-full p-4 gap-3"):
                with ui.row().classes("w-full items-center gap-2 no-wrap"):
                    st["name"] = ui.input("Product name", value=d.name or "").props("outlined dense").classes("grow")
                    ui.button(icon="check", on_click=confirm_name).props('unelevated color=primary aria-label="Xác nhận tên sản phẩm"').style("width:44px;height:44px")
                st["name_warn"] = ui.label("").classes("text-xs").style("color:var(--warn);background:var(--warn-bg);padding:4px 8px;border-radius:6px")
                st["name_warn"].set_visibility(False)
                st["slug_lbl"] = ui.label("").classes("text-xs muted")
                ui.label(f"Danh mục: {d.category or 'Chưa phân loại'}").classes("text-sm")
                st["fields_box"] = ui.column().classes("w-full gap-3")
                with st["fields_box"]:
                    ui.label("Chờ bạn xác nhận tên sản phẩm…").classes("muted")

        def draw_editors(d) -> None:
            box = st["fields_box"]
            box.clear()
            with box:
                st["spin"] = ui.row().classes("items-center gap-2")
                st["spin"].set_visibility(False)
                with st["spin"]:
                    ui.spinner(size="sm")
                    ui.label("Đang sinh lại nội dung theo tên mới…").classes("text-sm muted")
                with ui.row().classes("w-full justify-between"):
                    ui.label("Keyword").classes("label-caps")
                    st["kw_cnt"] = ui.label("").classes("text-xs font-semibold")
                kw = ui.textarea(value=d.keywords).props("outlined autogrow").classes("w-full")
                with ui.row().classes("w-full justify-between"):
                    ui.label("Short description").classes("label-caps")
                    st["sd_cnt"] = ui.label("").classes("text-xs font-semibold")
                sd = ui.textarea(value=d.short_desc).props("outlined autogrow").classes("w-full")
                with ui.row().classes("w-full justify-between items-center"):
                    ui.label("Content").classes("label-caps")
                    toggle = ui.toggle({"code": "Mã HTML", "view": "Xem trước"}, value="code").props("dense no-caps")
                    st["html_warn"] = ui.label("").classes("text-xs").style("color:var(--warn)")
                html_in = ui.textarea(value=d.html).props("outlined autogrow input-style='min-height:220px;font-family:Consolas,monospace'").classes("w-full")
                prev = ui.html("", sanitize=False).classes("w-full card p-3")
                prev.set_visibility(False)

                def counters() -> None:
                    n = rv.count_keywords(kw.value or "")
                    st["kw_cnt"].set_text(f"{n} / {d.keyword_count} từ khóa")
                    st["kw_cnt"].style("color:var(--danger)" if n != d.keyword_count else "color:var(--ok)")
                    L = len(sd.value or "")
                    st["sd_cnt"].set_text(f"{L} / {d.short_desc_limit} ký tự")
                    st["sd_cnt"].style("color:var(--danger)" if L > d.short_desc_limit else "color:var(--ok)")
                    bad = ai_service.unclosed_tags(html_in.value or "")
                    st["html_warn"].set_text("HTML có thẻ chưa đóng" if bad else "")

                def persist(field: str, comp) -> None:
                    try:
                        with database.session_scope() as s:
                            rv.save_field(s, d.id, field, comp.value or "")
                        from datetime import datetime
                        st["saved_lbl"].set_text(f"Đã lưu {datetime.now():%H:%M:%S}")
                    except ServiceError as e:
                        theme.toast(e.message, "error")

                for field, comp in (("keywords", kw), ("short_desc", sd), ("html", html_in)):
                    comp.on("blur", lambda _, f=field, c=comp: persist(f, c))
                    comp.on_value_change(lambda _: counters())

                def switch(e) -> None:
                    prev.set_visibility(e.value == "view")
                    html_in.set_visibility(e.value == "code")
                    if e.value == "view":
                        prev.set_content(html_in.value or "")

                toggle.on_value_change(switch)
                counters()
                st["editors"] = (kw, sd, html_in)

        # ------------------------------------------------------------ luồng duyệt
        def confirm_name() -> None:
            d = st["data"]
            try:
                with database.session_scope() as s:
                    info = rv.confirm_name(s, d.id, st["name"].value)
            except ServiceError as e:
                theme.toast(e.message, "error")
                return
            st["slug_lbl"].set_text(f"Slug: {info['slug']}")
            st["name_warn"].set_visibility(info["brand_warning"])
            if info["brand_warning"]:
                st["name_warn"].set_text(f"Tên chứa tên thương hiệu {d.brand_name}")
            st["confirmed"] = True
            st["name"].props("readonly")
            if info["changed"]:
                ask_regenerate(d, st["name"].value)
            else:
                start_clock()
            with database.session_scope() as s:
                st["data"] = rv.get_review(s, d.id)
            draw_editors(st["data"])

        def ask_regenerate(d, new_name: str) -> None:
            with ui.dialog() as dlg, ui.card().classes("card p-5").style("min-width:420px"):
                ui.label("Tên đã đổi. Sinh lại nội dung theo tên mới?").classes("font-bold")
                with ui.row().classes("justify-end w-full gap-2 mt-3"):
                    ui.button("Giữ nội dung", on_click=lambda: (dlg.close(), start_clock())).props("flat no-caps")
                    ui.button("Sinh lại", on_click=lambda: (dlg.close(), regenerate(d, new_name))).props("no-caps unelevated color=primary")
            dlg.open()

        async def regenerate(d, new_name: str) -> None:
            st["regenerating"] = True
            if "spin" in st:
                st["spin"].set_visibility(True)
            try:
                await run.io_bound(ai_service.regenerate_content, d.id, new_name)
                with database.session_scope() as s:
                    st["data"] = rv.get_review(s, d.id)
                draw_editors(st["data"])
                theme.toast("Đã sinh lại nội dung", "ok")
            except Exception as e:  # noqa: BLE001  giữ nội dung cũ, báo lỗi
                theme.toast(getattr(e, "message", None) or f"Lỗi AI: {e}", "error")
            finally:
                st["regenerating"] = False
                if "spin" in st:
                    st["spin"].set_visibility(False)
            start_clock()

        def start_clock() -> None:
            d = st["data"]
            st["remaining"] = st["total"] = d.timer_seconds
            st["paused"] = False
            for b in (st["adjust"], st["next"]):
                b.set_enabled(True)
            update_clock()

        def update_clock() -> None:
            if "clock" not in st:
                return
            if not st["confirmed"]:
                st["clock"].set_text("— s")
                st["clock"].style("color:var(--muted)")
                st["bar"].set_value(0)
                return
            st["clock"].set_text(f"{st['remaining']}s")
            st["clock"].style("color:var(--danger)" if st["remaining"] < 10 else "color:var(--text)")
            st["bar"].set_value(st["remaining"] / st["total"] if st["total"] else 0)

        def toggle_pause() -> None:
            st["paused"] = not st["paused"]
            st["adjust"].set_text("Tiếp tục" if st["paused"] else "Adjust (tạm dừng đếm giờ)")

        def tick() -> None:
            if not st["confirmed"] or st["paused"] or st["regenerating"] or st["data"] is None:
                return
            st["remaining"] -= 1
            update_clock()
            if st["remaining"] <= 0:
                d = st["data"]
                if d.on_timeout == "AUTO_NEXT_IF_NAME_CONFIRMED":
                    save_next(auto=True)
                else:
                    st["paused"] = True
                    st["remaining"] = 0
                    update_clock()

        def save_next(auto: bool) -> None:
            d = st["data"]
            if d is None or not st["confirmed"]:
                return
            kw, sd, html_in = st["editors"]
            warns = rv.warnings(kw.value or "", sd.value or "", html_in.value or "", keyword_count=d.keyword_count, short_desc_limit=d.short_desc_limit)
            if warns and not auto:
                theme.confirm_dialog("Còn cảnh báo (" + "; ".join(warns) + "), vẫn lưu?", lambda: do_save(d, auto), yes="Vẫn lưu")
                return
            do_save(d, auto)

        def do_save(d, auto: bool) -> None:
            kw, sd, html_in = st["editors"]
            try:
                with database.session_scope() as s:  # ghi nốt nội dung đang gõ trước khi chuyển trạng thái
                    rv.save_field(s, d.id, "keywords", kw.value or "")
                    rv.save_field(s, d.id, "short_desc", sd.value or "")
                    rv.save_field(s, d.id, "html", html_in.value or "")
                nxt = rv.finish_review(d.id, auto=auto)
            except ServiceError as e:
                theme.toast(e.message, "error")
                return
            except Exception as e:  # noqa: BLE001  lỗi database: không đổi trạng thái, giữ dữ liệu đang nhập
                theme.toast(f"Lỗi lưu: {e}", "error")
                return
            label = d.model or d.name
            with database.session_scope() as s:
                nxt_model = None
                if nxt:
                    from core.models import Product
                    nxt_model = s.get(Product, nxt).sku_model
            theme.toast(f"{label} đã duyệt. Chuyển sang {nxt_model}" if nxt else f"{label} đã duyệt. Hết hàng đợi", "ok")
            go_to(nxt)

        load_current()
        render()
        ui.timer(1.0, tick)
