"""Settings: tài khoản CMS + API Key Gemini (vào .env) và Cấu hình Review (vào app_settings)."""
from __future__ import annotations

from nicegui import ui

from core import database
from services import settings_service as ss
from services.errors import ServiceError
from ui import theme


def register() -> None:
    @ui.page("/settings")
    def settings_page():
        with theme.frame("Settings"):
            ui.label("Settings").classes("page-title")
            with ui.tabs().classes("w-full") as tabs:
                t1 = ui.tab("Thông tin tài khoản CMS và API Key").props("no-caps")
                t2 = ui.tab("Cấu hình Review").props("no-caps")
            with ui.tab_panels(tabs, value=t1).classes("w-full").style("background:transparent"):
                with ui.tab_panel(t1).classes("p-0"):
                    account_tab()
                with ui.tab_panel(t2).classes("p-0"):
                    review_tab()


def account_tab() -> None:
    state = {"saved": ss.credential_status().complete}
    with database.session_scope() as s:
        model_value = ss.get_settings(s).llm_model
    with ui.column().classes("gap-3").style("max-width:720px;width:100%"):
        banner = ui.row().classes("w-full items-center gap-2 p-3").style("background:var(--ok-bg);color:var(--ok);border-radius:8px;font-weight:600")
        with banner:
            ui.label("✓ Lưu thành công")
        with ui.card().classes("card w-full p-4 gap-3"):
            with ui.row().classes("w-full no-wrap gap-3"):
                ui.input("Nhà cung cấp AI (LLM)", value="Google Gemini").props("outlined dense readonly hint='Nhà cung cấp khác: giai đoạn 3'").classes("grow")
                model = ui.input("Tên model", value=model_value).props("outlined dense").classes("grow")
            key = ui.input("API Key Gemini", password=True, password_toggle_button=False).props("outlined dense hint='Dùng cho đề xuất tên và sinh nội dung'").classes("w-full")
            email = ui.input("Tài khoản CMS (email / user)").props("outlined dense").classes("w-full")
            pw = ui.input("Mật khẩu CMS", password=True, password_toggle_button=False).props("outlined dense").classes("w-full")
            ui.label(
                "Thông tin được lưu trong file .env trên máy này, không ghi vào database nên có thể chia sẻ file .db an toàn. "
                "Sau khi lưu, các ô được che bằng dấu *."
            ).classes("text-xs p-2").style("background:var(--primary-soft);color:var(--primary-dark);border-radius:6px")
            with ui.row().classes("w-full justify-between"):
                edit_btn = ui.button("Sửa thông tin", on_click=lambda: set_editing(True)).props("outline no-caps")
                save_btn = ui.button("Lưu", on_click=lambda: save()).props("no-caps unelevated color=primary")

        def mask() -> None:
            for comp in (key, email, pw):
                comp.value = ""
            st = ss.credential_status()
            key.props(f'placeholder="{"••••••••" if st.llm_key else ""}"')
            email.props(f'placeholder="{"••••••••" if st.cms_email else ""}"')
            pw.props(f'placeholder="{"••••••••" if st.cms_password else ""}"')

        def set_editing(editing: bool) -> None:
            state["saved"] = not editing
            for comp in (model, key, email, pw):
                if editing:
                    comp.props(remove="readonly")
                else:
                    comp.props("readonly")
            banner.set_visibility(not editing and ss.credential_status().complete)
            save_btn.set_enabled(editing)
            edit_btn.set_enabled(not editing)
            if editing:
                for comp, ph in ((key, "Để trống nếu giữ nguyên"), (email, "Để trống nếu giữ nguyên"), (pw, "Để trống nếu giữ nguyên")):
                    comp.props(f'placeholder="{ph}"')
            else:
                mask()

        def save() -> None:
            try:
                with database.session_scope() as s:
                    ss.save_credentials(s, model=model.value, api_key=key.value or "", cms_email=email.value or "", cms_password=pw.value or "")
            except ServiceError as e:
                theme.toast(e.message, "error")
                return
            theme.toast("Lưu thành công", "ok")
            set_editing(False)

        set_editing(not ss.credential_status().complete)


def review_tab() -> None:
    with database.session_scope() as s:
        cfg = ss.get_settings(s)
        saved = dict(keyword_count=cfg.keyword_count, short_desc_limit=cfg.short_desc_limit,
                     review_timer_seconds=cfg.review_timer_seconds, on_timeout=cfg.on_timeout)
    cur = dict(saved)
    with ui.column().classes("gap-3").style("max-width:720px;width:100%"):
        with ui.card().classes("card w-full p-4 gap-0"):
            def row(title: str, hint: str):
                r = ui.row().classes("w-full items-center justify-between no-wrap py-3").style("border-bottom:1px solid var(--border-soft)")
                with r:
                    with ui.column().classes("gap-0"):
                        ui.label(title).classes("font-bold text-sm")
                        ui.label(hint).classes("text-xs muted")
                    holder = ui.row().classes("items-center gap-1 no-wrap")
                return holder

            with row("Số từ khóa SEO", "AI sinh đúng số này; Review báo đỏ khi khác (1 đến 30)"):
                ui.button(icon="remove", on_click=lambda: bump("keyword_count", -1)).props('dense outline aria-label="Giảm"')
                kc = ui.number(value=cur["keyword_count"], format="%d", on_change=lambda e: set_val("keyword_count", e.value)).props("outlined dense").style("width:80px")
                ui.button(icon="add", on_click=lambda: bump("keyword_count", 1)).props('dense outline aria-label="Tăng"')
            with row("Giới hạn ký tự mô tả ngắn", "Đưa vào prompt và dùng để đếm ở Review (100 đến 2000)"):
                sd = ui.number(value=cur["short_desc_limit"], format="%d", on_change=lambda e: set_val("short_desc_limit", e.value)).props("outlined dense").style("width:110px")
                ui.label("ký tự").classes("text-sm")
            with row("Đồng hồ đếm (Lasting)", "Thời gian đối chiếu PDF mỗi sản phẩm (10 đến 600)"):
                tm = ui.number(value=cur["review_timer_seconds"], format="%d", on_change=lambda e: set_val("review_timer_seconds", e.value)).props("outlined dense").style("width:110px")
                ui.label("giây").classes("text-sm")
            with ui.column().classes("w-full py-3 gap-1"):
                ui.label("Khi đồng hồ về 0").classes("font-bold text-sm")
                radio = ui.radio(
                    {"AUTO_NEXT_IF_NAME_CONFIRMED": "Chỉ chuyển sang sản phẩm kế nếu tên đã được xác nhận", "WAIT": "Dừng chờ, không tự chuyển"},
                    value=cur["on_timeout"], on_change=lambda e: set_val("on_timeout", e.value),
                )
            with ui.row().classes("w-full items-center justify-between"):
                ui.button("Khôi phục mặc định", on_click=lambda: reset()).props("flat no-caps")
                with ui.row().classes("items-center gap-3"):
                    dirty_lbl = ui.label("● Có thay đổi chưa lưu").style("color:var(--warn);font-weight:600")
                    save_btn = ui.button("Lưu", on_click=lambda: save()).props("no-caps unelevated color=primary")

    comps = {"keyword_count": kc, "short_desc_limit": sd, "review_timer_seconds": tm}

    def refresh() -> None:
        errors = ss.validate_review(cur)
        for k, c in comps.items():
            if k in errors:
                c.props("error")
            else:
                c.props(remove="error")
        dirty = cur != saved
        dirty_lbl.set_visibility(dirty)
        save_btn.set_enabled(dirty and not errors)

    def set_val(key: str, value) -> None:
        cur[key] = value if key == "on_timeout" else (int(value) if value not in (None, "") else None)
        refresh()

    def bump(key: str, delta: int) -> None:
        v = (cur[key] or 0) + delta
        cur[key] = v
        comps[key].value = v

    def reset() -> None:
        cur.update(ss.DEFAULTS)
        for k, c in comps.items():
            c.value = cur[k]
        radio.value = cur["on_timeout"]
        refresh()

    def save() -> None:
        try:
            with database.session_scope() as s:
                ss.save_review(s, cur)
        except ServiceError as e:
            theme.toast(e.message, "error")
            return
        saved.update(cur)
        theme.toast("Đã lưu cấu hình Review", "ok")
        refresh()

    refresh()
