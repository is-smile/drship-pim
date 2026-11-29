"""Hộp thoại "Quản lý danh mục" (FRD-CAT-01): tên danh mục = đúng chữ trong ô "Thể Loại" của CMS."""
from __future__ import annotations

from typing import Callable

from nicegui import ui

from core import database
from services import category_service as cs
from services.errors import ServiceError
from ui import theme


class CategoryDialog:
    def __init__(self, on_change: Callable[[], None] | None = None):
        self.on_change = on_change or (lambda: None)
        with ui.dialog() as self.dialog, ui.card().classes("card p-5").props('aria-label="Quản lý danh mục"').style("width:720px;max-width:95vw"):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label("Quản lý danh mục").classes("text-lg font-bold")
                ui.button(icon="close", on_click=self.dialog.close).props('flat round dense aria-label="Đóng"')
            with ui.row().classes("w-full items-center gap-2 no-wrap"):
                self.new_name = ui.input(placeholder="Tên danh mục mới (đúng chữ trong ô “Thể Loại” của CMS)").props("outlined dense").classes("grow")
                self.new_name.on_value_change(lambda e: self._sync_btn())
                self.create_btn = ui.button("+ Tạo", on_click=self._create).props("no-caps unelevated color=primary")
            self.body = ui.column().classes("w-full gap-0")
            ui.label(
                "Tên danh mục phải đúng chữ trong ô “Thể Loại” của CMS. Khi đăng, bot gõ tên này vào ô tìm kiếm và chỉ chọn khi có "
                "đúng một kết quả trùng khớp; không khớp hoặc trùng nhiều mục thì báo CMS lỗi, không đoán."
            ).classes("text-xs muted mt-2")
        self._sync_btn()

    def _sync_btn(self) -> None:
        self.create_btn.set_enabled(bool((self.new_name.value or "").strip()))

    def open(self) -> None:
        self.refresh()
        self.dialog.open()

    def refresh(self) -> None:
        self.body.clear()
        with database.session_scope() as s:
            rows = cs.list_categories(s)
        with self.body:
            if not rows:
                ui.label("Chưa có danh mục. Gõ tên ở trên và bấm “+ Tạo”.").classes("muted py-4")
                return
            with ui.row().classes("w-full no-wrap label-caps py-2").style("border-bottom:1px solid var(--border)"):
                ui.label("Danh mục (đúng chữ trên CMS)").classes("grow")
                ui.label("SP").style("width:50px")
                ui.label("").style("width:190px")
            for r in rows:
                with ui.row().classes("w-full no-wrap items-center py-1").style("border-bottom:1px solid var(--border-soft)"):
                    ui.label(r.name).classes("grow font-semibold")
                    ui.label(str(r.product_count)).style("width:50px")
                    with ui.row().classes("no-wrap gap-1").style("width:190px"):
                        ui.button("Sửa tên", on_click=lambda _, r=r: self._rename(r.id, r.name)).props("flat dense no-caps")
                        ui.button("Xóa", on_click=lambda _, r=r: self._delete(r.id, r.name, r.product_count)).props("flat dense no-caps color=negative")

    def _create(self) -> None:
        name = (self.new_name.value or "").strip()
        try:
            with database.session_scope() as s:
                cs.create_category(s, name)
        except ServiceError as e:
            theme.toast(e.message, "error")
            return
        self.new_name.value = ""
        theme.toast(f"Đã tạo danh mục “{name}”", "ok")
        self.refresh()
        self.on_change()

    def _rename(self, cid: int, old: str) -> None:
        with ui.dialog() as dlg, ui.card().classes("card p-4").style("min-width:380px"):
            ui.label("Đổi tên danh mục").classes("font-bold")
            ui.label("Đổi tên cũng đổi chữ bot sẽ gõ trên CMS.").classes("text-xs muted")
            inp = ui.input(value=old).props("outlined dense autofocus").classes("w-full")

            def save():
                try:
                    with database.session_scope() as s:
                        cs.rename_category(s, cid, inp.value)
                except ServiceError as e:
                    theme.toast(e.message, "error")
                    return
                dlg.close()
                self.refresh()
                self.on_change()

            with ui.row().classes("justify-end w-full gap-2"):
                ui.button("Hủy", on_click=dlg.close).props("flat no-caps")
                ui.button("Lưu", on_click=save).props("no-caps unelevated color=primary")
        dlg.open()

    def _delete(self, cid: int, name: str, count: int) -> None:
        def do():
            with database.session_scope() as s:
                cs.delete_category(s, cid)
            theme.toast(f"Đã xóa danh mục “{name}”", "ok")
            self.refresh()
            self.on_change()

        if count:
            theme.confirm_dialog(
                f"Danh mục “{name}” đang gán cho {count} sản phẩm. Xóa và đưa các sản phẩm về Chưa phân loại?",
                do, yes="Xóa", danger=True,
            )
        else:
            do()
