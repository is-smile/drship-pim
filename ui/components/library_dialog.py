"""Hộp thoại Thư viện: Catalog PDF và Kho ảnh (.zip, xem trước rồi mới ghi)."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Callable

from nicegui import events, ui

from core import config, database
from core.models import Brand
from core.utils import compact_ranges, parse_ranges
from services import library_service as lib
from services import media_service as ms
from services import product_service as ps
from services.errors import ServiceError
from ui import theme


async def _save_upload(file, suffix: str) -> Path:
    tmp = config.storage_dir("tmp", "uploads")
    tmp.mkdir(parents=True, exist_ok=True)
    dest = tmp / f"{uuid.uuid4().hex}{suffix}"
    await file.save(dest)
    return dest


class LibraryDialog:
    def __init__(self, on_change: Callable[[], None] | None = None):
        self.on_change = on_change or (lambda: None)
        self.brand_id: int | None = None
        self.preview: ms.PackPreview | None = None
        with ui.dialog().props("persistent") as self.dialog:
            self.card = ui.card().classes("card p-0").props('aria-label="Thư viện"').style("width:1080px;max-width:96vw;height:760px;max-height:94vh")
        self.dialog.on("keydown.esc", lambda: self.request_close())

    # ------------------------------------------------------------ mở / đóng
    def open(self, brand_id: int, tab: str = "catalog") -> None:
        self.brand_id = brand_id
        self.preview = None
        self._build(tab)
        self.dialog.open()

    def request_close(self) -> None:
        if self.preview is not None:
            theme.confirm_dialog("Bỏ gói ảnh đang xem trước?", self._discard_and_close, yes="Bỏ gói", danger=True)
        else:
            self.dialog.close()
            self.on_change()

    def _discard_and_close(self) -> None:
        if self.preview is not None:
            ms.discard_preview(self.preview)
            self.preview = None
        self.dialog.close()
        self.on_change()

    # ------------------------------------------------------------ khung
    def _build(self, tab: str) -> None:
        self.card.clear()
        with database.session_scope() as s:
            brand = s.get(Brand, self.brand_id)
            n_cat = len(lib.list_catalogs(s, self.brand_id))
            n_pack = len(ms.list_packs(s, self.brand_id))
            brand_name = brand.name
        with self.card:
            with ui.row().classes("w-full items-center justify-between px-5 pt-4 no-wrap"):
                with ui.row().classes("items-center gap-3"):
                    ui.label("Thư viện").classes("text-lg font-bold")
                    ui.label(f"Brand: {brand_name}").classes("chip").style("background:var(--primary-soft);color:var(--primary-dark)")
                ui.button(icon="close", on_click=self.request_close).props('flat round dense aria-label="Đóng thư viện"')
            with ui.tabs().classes("w-full") as tabs:
                t_cat = ui.tab("catalog", label=f"Catalog PDF ({n_cat})").props("no-caps")
                t_img = ui.tab("images", label=f"Kho ảnh ({n_pack} gói)").props("no-caps")
            tabs.set_value(t_img if tab == "images" else t_cat)
            with ui.tab_panels(tabs, value=t_img if tab == "images" else t_cat).classes("w-full grow").style("overflow:auto"):
                with ui.tab_panel(t_cat).classes("p-4"):
                    self.cat_panel = ui.row().classes("w-full no-wrap gap-4 items-start")
                with ui.tab_panel(t_img).classes("p-4"):
                    self.img_panel = ui.row().classes("w-full no-wrap gap-4 items-start")
        self._render_catalog()
        self._render_images()

    # ------------------------------------------------------------ tab Catalog
    def _render_catalog(self) -> None:
        self.cat_panel.clear()
        with database.session_scope() as s:
            rows = lib.list_catalogs(s, self.brand_id)
        with self.cat_panel:
            with ui.column().classes("grow gap-2"):
                ui.label(f"CATALOG PDF CỦA BRAND · {len(rows)}").classes("label-caps")
                if not rows:
                    ui.label("Chưa có catalog. Kéo thả file PDF để bắt đầu.").classes("muted")
                for r in rows:
                    with ui.card().classes("card w-full p-3"):
                        with ui.row().classes("w-full no-wrap items-center gap-3"):
                            with ui.column().classes("grow gap-0"):
                                ui.label(r.title).classes("font-bold")
                                ui.label(f"{r.page_count} trang · nạp ngày {r.uploaded_at:%d/%m/%Y}").classes("text-xs muted")
                                ui.label(f"Đang dùng cho {r.used_by} sản phẩm" if r.used_by else "Chưa sản phẩm nào dùng").classes("text-xs muted")
                            if r.is_default:
                                ui.label("Mặc định").classes("chip").style("background:var(--ok-bg);color:var(--ok)")
                            else:
                                ui.label("Phụ").classes("chip").style("background:#E8EBF1;color:#3B4252")
                            url = theme.media_url(r.file_path)
                            ui.button("Mở PDF", on_click=lambda _, u=url: ui.navigate.to(u, new_tab=True)).props("outline dense no-caps")
                            ui.button("Đặt mặc định", on_click=lambda _, r=r: self._set_default(r.id, r.title)).props("outline dense no-caps").set_enabled(not r.is_default)
                            b = ui.button("Xóa", on_click=lambda _, r=r: self._delete_catalog(r.id, r.title)).props("outline dense no-caps color=negative")
                            if r.used_by:
                                b.classes("opacity-40")  # vẫn bấm được để hiện lý do
            with ui.column().classes("gap-2").style("width:380px"):
                ui.upload(
                    label="Kéo thả file PDF vào đây hoặc bấm để chọn (chỉ .pdf, tối đa 200 MB, trùng nội dung sẽ bị chặn)",
                    on_upload=self._on_catalog_upload, auto_upload=True, max_file_size=200 * 1024 * 1024,
                    on_rejected=lambda: theme.toast("File vượt 200 MB, không nạp", "error"),
                ).props('accept=".pdf" flat bordered').classes("w-full drop")
                ui.label("Bấm “Mở PDF” để tra số trang điền cột Page trong List").classes("text-xs muted")

    async def _on_catalog_upload(self, e: events.UploadEventArguments) -> None:
        name = e.file.name
        if not name.lower().endswith(".pdf"):
            theme.toast("Không đọc được file PDF", "error")
            return
        path = await _save_upload(e.file, ".pdf")
        try:
            with database.session_scope() as s:
                cat = lib.add_catalog(s, self.brand_id, path, title=Path(name).stem)
                msg = f"Đã nạp “{cat.title}” ({cat.page_count} trang)"
            theme.toast(msg, "ok")
        except ServiceError as err:
            theme.toast(err.message, "error")
        finally:
            path.unlink(missing_ok=True)
        self._build("catalog")

    def _set_default(self, cid: int, title: str) -> None:
        with database.session_scope() as s:
            lib.set_default(s, cid)
        theme.toast(f"Đã đặt “{title}” làm catalog mặc định", "ok")
        self._build("catalog")

    def _delete_catalog(self, cid: int, title: str) -> None:
        try:
            with database.session_scope() as s:
                lib.delete_catalog(s, cid)
            theme.toast(f"Đã xóa catalog “{title}”", "ok")
        except ServiceError as err:
            theme.toast(err.message, "error")
            return
        self._build("catalog")

    # ------------------------------------------------------------ tab Kho ảnh
    def _render_images(self) -> None:
        self.img_panel.clear()
        with database.session_scope() as s:
            packs = ms.list_packs(s, self.brand_id)
        with self.img_panel:
            with ui.column().classes("gap-2").style("width:360px"):
                ui.label(f"GÓI ẢNH CỦA BRAND · {len(packs)}").classes("label-caps")
                if not packs:
                    ui.label("Chưa có gói ảnh. Kéo thả file .zip.").classes("muted")
                for p in packs:
                    with ui.card().classes("card w-full p-3 gap-1"):
                        with ui.row().classes("w-full items-center justify-between no-wrap"):
                            ui.label(p.name).classes("font-bold")
                            if p.is_active:
                                ui.label("Đang dùng").classes("chip").style("background:var(--ok-bg);color:var(--ok)")
                            else:
                                ui.label("Không dùng").classes("chip").style("background:#E8EBF1;color:#3B4252")
                        ui.label(f"{p.source_file or '—'} · nạp ngày {p.created_at:%d/%m/%Y} · {len(p.numbers)} ảnh").classes("text-xs muted")
                        ui.label(f"Số ảnh có: {compact_ranges(p.numbers) or '—'}").classes("text-xs")
                        with ui.row().classes("gap-2"):
                            ui.button("Dùng gói này", on_click=lambda _, p=p: self._use_pack(p.id, p.name)).props("outline dense no-caps").set_enabled(not p.is_active)
                            b = ui.button("Xóa gói", on_click=lambda _, p=p: self._delete_pack(p.id)).props("outline dense no-caps color=negative")
                            if p.is_active:
                                b.classes("opacity-40")
            self.right = ui.column().classes("grow gap-2")
        self._render_right()

    def _render_right(self) -> None:
        self.right.clear()
        with self.right:
            if self.preview is None:
                ui.upload(
                    label="Kéo thả gói ảnh .zip vào đây hoặc bấm để chọn. Sau khi nạp sẽ có bước xem trước, chưa ghi gì vào kho",
                    on_upload=self._on_zip_upload, auto_upload=True, max_file_size=ms.MAX_ZIP_BYTES,
                    on_rejected=lambda: theme.toast("File nén vượt 500 MB, không nạp", "error"),
                ).props('flat bordered').classes("w-full drop")
                with ui.card().classes("card p-3 w-full"):
                    ui.label("Quy tắc nhận ảnh").classes("card-title")
                    for line in (
                        "Số thứ tự là số đầu tiên trong tên file (Design 5.png → 5).",
                        "Dải “1-3, 5” trong List gắp theo số này; số nhỏ nhất là Thumbnail.",
                        "Chỉ nhận jpg, jpeg, png, webp.",
                        "Trùng số trong cùng gói nén: giữ ảnh đầu theo thứ tự tên.",
                    ):
                        ui.label("• " + line).classes("text-xs")
            else:
                self._render_preview()

    async def _on_zip_upload(self, e: events.UploadEventArguments) -> None:
        name = e.file.name
        low = name.lower()
        if low.endswith(".rar"):
            theme.toast("Chưa hỗ trợ .rar, hãy nén lại thành .zip", "error")
            return
        if not low.endswith(".zip"):
            theme.toast("Chỉ nhận .zip", "error")
            return
        path = await _save_upload(e.file, ".zip")
        try:
            self.preview = ms.analyze_zip(path, original_name=name)
        except ServiceError as err:
            theme.toast(err.message, "error")
            return
        finally:
            path.unlink(missing_ok=True)
        self._render_right()

    def _render_preview(self) -> None:
        pv = self.preview
        assert pv is not None
        with database.session_scope() as s:
            active = ms.active_pack(s, self.brand_id)
            active_name = active.name if active else None
            default_new = ms.next_pack_name(s, self.brand_id)
            rows = ps.list_rows(s, self.brand_id)
            existing_numbers = set()
            if active:
                existing_numbers = {n for p in ms.list_packs(s, self.brand_id) if p.id == active.id for n in p.numbers}
        with self.right:
            with ui.row().classes("w-full items-center justify-between"):
                ui.label(f"XEM TRƯỚC: {pv.source_name}").classes("label-caps")
                ui.label("Chưa ghi vào kho").classes("text-xs muted")
            with ui.row().classes("gap-2"):
                for verdict, txt, bg, fg in (
                    ("valid", "ảnh hợp lệ", "#D6F2DE", "#14602C"), ("duplicate", "trùng số", "#FFEBC2", "#7A4A00"),
                    ("no_number", "không có số", "#FFEBC2", "#7A4A00"), ("bad_format", "sai định dạng", "#FDE0E0", "#A4161A"),
                    ("system", "file hệ thống bỏ qua", "#E8EBF1", "#3B4252"),
                ):
                    n = pv.count(verdict)
                    if n:
                        ui.label(f"{n} {txt}").classes("chip").style(f"background:{bg};color:{fg}")
            with ui.element("div").classes("w-full").style("display:grid;grid-template-columns:repeat(4,1fr);gap:8px;max-height:300px;overflow:auto"):
                for it in pv.items:
                    color = {"valid": "#7FD39A", "duplicate": "#E8B84A", "no_number": "#E8B84A"}.get(it.verdict, "#E57373")
                    with ui.element("div").style(f"border:2px solid {color};border-radius:8px;padding:4px;background:#fff;{'opacity:.7' if it.verdict in ('bad_format','unsafe','system') else ''}"):
                        if it.path and str(it.path) != ".":
                            src = theme.media_url(config.rel_path(it.path))
                            with ui.element("div").style("height:64px;position:relative;background:#F4F5F8;border-radius:4px;overflow:hidden"):
                                if src:
                                    ui.image(src).style("height:64px;width:100%;object-fit:cover;opacity:.55")
                                ui.label(str(it.number) if it.number is not None else "—").style(
                                    "position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:18px")
                        ui.label(it.filename).classes("text-xs").style("overflow:hidden;text-overflow:ellipsis;white-space:nowrap")
                        ui.label(it.label).classes("text-xs muted")
            after = sorted(existing_numbers | set(pv.numbers))
            wanted_missing = sorted({m for r in rows for m in ps.missing_numbers(r.image, set(after)) })
            note = f"Sau khi nạp, gói có số: {compact_ranges(after) or '—'}. " + (
                "Mọi dải ảnh trong List đều đủ ảnh." if not wanted_missing else f"List còn thiếu ảnh số {', '.join(map(str, wanted_missing))}."
            )
            ui.label(note).classes("w-full p-2 text-xs").style("background:var(--warn-bg);color:var(--warn);border-radius:6px")
            ui.label("Ghi vào").classes("label-caps")
            options = {}
            if active_name:
                options["add"] = f"Thêm vào gói “{active_name}” (trùng số sẽ được hỏi lại)"
            options["new"] = "Tạo gói mới tên"
            mode = ui.radio(options, value="add" if active_name else "new").props("dense")
            new_name = ui.input(value=default_new).props("outlined dense").classes("w-72")
            new_name.bind_visibility_from(mode, "value", backward=lambda v: v == "new")
            with ui.row().classes("w-full justify-end gap-2"):
                ui.button("Hủy", on_click=self._cancel_preview).props("flat no-caps")
                n_ok = len(pv.valid)
                confirm = ui.button(f"Xác nhận nạp {n_ok} ảnh", on_click=lambda: self._confirm(mode.value, new_name.value)).props("no-caps unelevated color=primary")
                confirm.set_enabled(n_ok > 0)
                if n_ok == 0:
                    ui.label("Không có ảnh hợp lệ").classes("text-xs").style("color:var(--danger)")

    def _cancel_preview(self) -> None:
        if self.preview is not None:
            ms.discard_preview(self.preview)
        self.preview = None
        self._render_right()

    def _confirm(self, mode: str, new_name: str) -> None:
        pv = self.preview
        assert pv is not None
        replace = False
        if mode == "add":
            with database.session_scope() as s:
                pack = ms.active_pack(s, self.brand_id)
                conflicts = ms.conflicts_with_pack(s, pack.id, pv) if pack else []
            if conflicts:
                self._ask_conflict(conflicts, lambda rep: self._commit(mode, new_name, rep))
                return
        self._commit(mode, new_name, replace)

    def _ask_conflict(self, numbers: list[int], then: Callable[[bool], None]) -> None:
        with ui.dialog() as dlg, ui.card().classes("card p-5").style("min-width:420px"):
            ui.label(f"Thay ảnh số {', '.join(map(str, numbers))} bằng ảnh mới?").classes("font-bold")
            with ui.row().classes("justify-end w-full gap-2 mt-3"):
                ui.button("Giữ ảnh cũ", on_click=lambda: (dlg.close(), then(False))).props("flat no-caps")
                ui.button("Thay tất cả", on_click=lambda: (dlg.close(), then(True))).props("no-caps unelevated color=primary")
        dlg.open()

    def _commit(self, mode: str, new_name: str, replace: bool) -> None:
        pv = self.preview
        assert pv is not None
        try:
            with database.session_scope() as s:
                pack, added = ms.commit_preview(s, self.brand_id, pv, mode=mode, new_pack_name=new_name, replace_existing=replace)
                pack_name = pack.name
        except ServiceError as err:
            theme.toast(err.message, "error")
            return
        except Exception as err:  # noqa: BLE001  rollback đã xảy ra, kho giữ nguyên
            theme.toast(f"Lỗi ghi gói ảnh, kho giữ nguyên: {err}", "error")
            return
        self.preview = None
        theme.toast(
            f"Đã thêm {added} ảnh vào gói “{pack_name}”" if mode == "add" else f"Đã tạo gói “{pack_name}” và đặt làm gói đang dùng", "ok"
        )
        self._build("images")
        self.on_change()

    def _use_pack(self, pid: int, name: str) -> None:
        with database.session_scope() as s:
            ms.set_active_pack(s, pid)
        theme.toast(f"Đang dùng gói “{name}” để kiểm tra dải ảnh", "ok")
        self._build("images")
        self.on_change()

    def _delete_pack(self, pid: int) -> None:
        try:
            with database.session_scope() as s:
                ms.delete_pack(s, pid)
        except ServiceError as err:
            theme.toast(err.message, "error")
            return
        theme.toast("Đã xóa gói ảnh", "ok")
        self._build("images")
        self.on_change()
