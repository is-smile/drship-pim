"""Màn hình List: brand, thanh công cụ, bảng sản phẩm (AG Grid), nút hành động theo trạng thái."""
from __future__ import annotations

import uuid
from pathlib import Path

from nicegui import events, ui

from core import config, database
from core.state import STATUS_LABELS
from services import category_service, import_service, jobs, media_service, product_service as ps
from services.errors import ServiceError
from services.task_queue import get_queue
from ui import theme
from ui.components.category_dialog import CategoryDialog
from ui.components.library_dialog import LibraryDialog
from ui.theme import esc

UNCLASSIFIED = "Chưa phân loại"
MANAGE = "Quản lý danh mục…"
EDITABLE_STATUS_JS = {
    "link": "['PENDING']",
    "page": "['PENDING']",
    "image": "['PENDING','RAW_EXTRACTED','AI_FAIL','AI_GENERATED','REVIEWED']",
    "name": "['PENDING','RAW_EXTRACTED','AI_FAIL','AI_GENERATED','REVIEWED','IMAGE_SYNCED','CMS_FAIL']",
    "category": "['PENDING','RAW_EXTRACTED','AI_FAIL','AI_GENERATED','REVIEWED','IMAGE_SYNCED','CMS_FAIL']",
}
FIELD_MAP = {"link": "source_url", "page": "catalog_pages", "model": "sku_model", "image": "image_pattern", "name": "product_name"}
LOCK_TEXT = "Ô đang bị khóa theo trạng thái"


def _row_dict(r: ps.GridRow, busy: set[int]) -> dict:
    label, kind = jobs.ACTIONS[r.status]
    working = r.id in busy
    danger = " danger" if label in ("Thử lại AI", "Thử lại CMS") else ""
    if kind == "VIEW" and not r.cms_url:
        action = f'<span class="act busy">{esc(label)}</span>'
    elif working:
        action = '<span class="act busy">⏳ Đang chạy…</span>'
    else:
        action = f'<span class="act{danger}">{esc(label)}</span>'
    thumb_src = theme.media_url(r.thumb)
    thumb = f'<img class="thumb" src="{esc(thumb_src)}">' if thumb_src else '<div class="thumb"></div>'
    miss = ", ".join(str(n) for n in r.missing)
    image_html = '<div style="line-height:1.25">' + esc(r.image or "—") + (f'<div class="miss">thiếu ảnh {esc(miss)}</div>' if miss else "") + "</div>"
    return {
        "id": r.id, "status": r.status, "status_label": STATUS_LABELS[r.status],
        "status_chip": theme.chip_html(r.status), "action_html": action, "thumb_html": thumb,
        "link": r.link or "", "page": r.page or "", "model": r.model or "", "image": r.image or "", "image_html": image_html,
        "category": r.category or UNCLASSIFIED, "name": r.name or "", "cms_url": r.cms_url or "", "busy": working,
    }


def register() -> None:
    @ui.page("/")
    def list_page():
        q = get_queue()
        st = {"digest": None, "cursor": theme.current_seq(), "adding": False}
        with theme.frame("List"):
            with ui.row().classes("w-full no-wrap items-start gap-4"):
                brand_col = ui.column().classes("gap-2").style("width:300px")
                right = ui.column().classes("grow gap-3").style("min-width:0")

            cat_dialog = CategoryDialog(on_change=lambda: rebuild_grid())
            lib_dialog = LibraryDialog(on_change=lambda: (rebuild_brands(), refresh_rows(force=True)))

        # ------------------------------------------------------------ dữ liệu
        def brands() -> list[tuple[int, str]]:
            with database.session_scope() as s:
                return [(b.id, b.name) for b in ps.list_brands(s)]

        def current_brand() -> int | None:
            return theme.selected_brand_id([b[0] for b in brands()])

        def category_names() -> list[str]:
            with database.session_scope() as s:
                return [c.name for c in category_service.list_categories(s)]

        def build_rows() -> list[dict]:
            bid = current_brand()
            if bid is None:
                return []
            busy = q.busy_ids()
            with database.session_scope() as s:
                return [_row_dict(r, busy) for r in ps.list_rows(s, bid)]

        # ------------------------------------------------------------ cột trái: brand
        def rebuild_brands() -> None:
            brand_col.clear()
            bid = current_brand()
            with brand_col:
                with ui.row().classes("w-full items-center justify-between"):
                    ui.label("Brand").classes("card-title")
                    ui.button(icon="add", on_click=start_add_brand).props('dense round outline aria-label="Thêm brand mới"')
                if st["adding"]:
                    inp = ui.input(value="Name").props("outlined dense autofocus").classes("w-full")
                    inp.on("keydown.enter", lambda: finish_add_brand(inp.value))
                    inp.on("blur", lambda: finish_add_brand(inp.value))
                with database.session_scope() as s:
                    all_brands = ps.list_brands(s)
                    stats = {b.id: ps.brand_stats(s, b.id) for b in all_brands}
                for b in all_brands:
                    s_ = stats[b.id]
                    if b.id == bid:
                        with ui.card().classes("card w-full p-0").style("border:2px solid var(--primary)"):
                            with ui.row().classes("w-full items-center justify-between px-3 py-2").style("background:var(--primary-soft)"):
                                ui.label(b.name).classes("font-bold")
                                ui.icon("expand_less")
                            with ui.column().classes("px-3 py-2 gap-1 w-full"):
                                def kv(k, v, red=False):
                                    with ui.row().classes("w-full justify-between no-wrap"):
                                        ui.label(k).classes("text-xs muted")
                                        ui.label(v).classes("text-xs font-semibold").style("color:var(--danger)" if red else "")
                                kv("Tổng sản phẩm", str(s_.total))
                                kv("Chờ duyệt", str(s_.pending_review))
                                kv("Đã đăng", str(s_.published))
                                kv("Lỗi (AI / CMS)", f"{s_.ai_fail} / {s_.cms_fail}", red=bool(s_.ai_fail or s_.cms_fail))
                                kv("Lần đăng cuối", f"{s_.last_published_at:%d/%m/%Y %H:%M}" if s_.last_published_at else "—")
                                kv("Ngày tạo brand", f"{b.created_at:%d/%m/%Y}")
                                kv("Catalog PDF", f"{s_.catalog_count} file (mặc định: {s_.default_catalog})" if s_.catalog_count else "Chưa có")
                                kv("Ảnh Canva đã nạp", f"{s_.image_count} ảnh · {s_.pack_count} gói")
                            with ui.row().classes("w-full no-wrap gap-2 p-2"):
                                ui.button("Catalog PDF", on_click=lambda _, i=b.id: lib_dialog.open(i, "catalog")).props("outline no-caps").classes("grow")
                                ui.button("Nạp ảnh .zip", on_click=lambda _, i=b.id: lib_dialog.open(i, "images")).props("outline no-caps").classes("grow")
                    else:
                        with ui.card().classes("card w-full p-3 cursor-pointer").on("click", lambda _, i=b.id: select_brand(i)):
                            with ui.row().classes("w-full items-center justify-between no-wrap"):
                                ui.label(b.name).classes("font-semibold")
                                ui.label(f"{s_.pending_review} chờ duyệt").classes("text-xs muted")

        def start_add_brand() -> None:
            st["adding"] = True
            rebuild_brands()

        def finish_add_brand(name: str) -> None:
            if not st["adding"]:
                return
            st["adding"] = False
            try:
                with database.session_scope() as s:
                    b = ps.create_brand(s, name)
                    new_id, new_name = b.id, b.name
                theme.set_brand(new_id)
                theme.toast(f"Đã tạo brand “{new_name}”", "ok")
            except ServiceError as e:
                theme.toast(e.message, "error")
            rebuild_brands()
            rebuild_right()

        def select_brand(i: int) -> None:
            theme.set_brand(i)
            rebuild_brands()
            rebuild_right()

        # ------------------------------------------------------------ cột phải: công cụ + bảng
        grid_ref: dict = {}

        def column_defs() -> list[dict]:
            cats = [UNCLASSIFIED] + category_names() + [MANAGE]
            return [
                {"headerName": "Ảnh", "field": "thumb_html", "width": 70, ":cellRenderer": "p => p.value", "sortable": False},
                {"headerName": "Link", "field": "link", "width": 110, ":editable": f"p => {EDITABLE_STATUS_JS['link']}.includes(p.data.status)",
                 "cellStyle": {"color": "#2457D6"}, "tooltipField": "link"},
                {"headerName": "Page", "field": "page", "width": 70, ":editable": f"p => {EDITABLE_STATUS_JS['page']}.includes(p.data.status)"},
                {"headerName": "Model", "field": "model", "width": 100, "editable": True, "cellStyle": {"fontWeight": "700"}},
                {"headerName": "Image", "field": "image", "width": 110, ":editable": f"p => {EDITABLE_STATUS_JS['image']}.includes(p.data.status)",
                 ":cellRenderer": "p => p.data.image_html"},
                {"headerName": "Danh mục", "field": "category", "width": 140, ":editable": f"p => {EDITABLE_STATUS_JS['category']}.includes(p.data.status)",
                 "cellEditor": "agSelectCellEditor", "cellEditorParams": {"values": cats},
                 ":cellRenderer": f"p => p.value === '{UNCLASSIFIED}' ? '<span style=\"color:#8A93A6\">—</span>' : '<span style=\"border-bottom:1px dashed #8A93A6\">' + p.value.replace(/</g,'&lt;') + '</span>'"},
                {"headerName": "Product", "field": "name", "flex": 1, "minWidth": 150, ":editable": f"p => {EDITABLE_STATUS_JS['name']}.includes(p.data.status)"},
                {"headerName": "Status", "field": "status_label", "width": 130, ":cellRenderer": "p => p.data.status_chip"},
                {"headerName": "Hành động", "field": "id", "width": 130, ":cellRenderer": "p => p.data.action_html", "sortable": False, "colId": "action"},
            ]

        def grid_options() -> dict:
            return {
                "columnDefs": column_defs(), "rowData": build_rows(), "rowHeight": 58, "headerHeight": 44,
                "animateRows": False, "singleClickEdit": True, "stopEditingWhenCellsLoseFocus": True,
                ":getRowId": "p => String(p.data.id)", "suppressCellFocus": False,
            }

        def rebuild_right() -> None:
            right.clear()
            bid = current_brand()
            with right:
                if bid is None:
                    ui.label("Chưa có brand. Bấm + để tạo brand đầu tiên.").classes("muted")
                    return
                with ui.row().classes("w-full items-center gap-2 no-wrap"):
                    filt = ui.input(placeholder="Lọc theo model, tên sản phẩm, trạng thái, danh mục…").props("outlined dense clearable").classes("grow")
                    ui.button("Danh mục", on_click=cat_dialog.open).props("outline no-caps")
                    ui.button("Thư viện", on_click=lambda: lib_dialog.open(bid, "catalog")).props("outline no-caps color=primary")
                    ui.button("Import Excel", on_click=lambda: import_dialog(bid)).props("outline no-caps")
                    ui.button("+ Thêm sản phẩm", on_click=add_product).props("no-caps unelevated color=primary")
                g = ui.aggrid(grid_options()).classes("w-full ag-theme-quartz").style("height:560px")
                g.on("cellValueChanged", on_cell_changed)
                g.on("cellClicked", on_cell_clicked)
                grid_ref["grid"] = g
                filt.on_value_change(lambda e: g.run_grid_method("setGridOption", "quickFilterText", e.value or ""))
                with ui.row().classes("w-full items-center justify-between px-3").style("height:44px;background:var(--bg-page);border:1px solid var(--border);border-radius:8px"):
                    grid_ref["count"] = ui.label("").classes("text-sm")
                    grid_ref["progress"] = ui.label("").classes("text-sm muted")
                if not g.options["rowData"]:
                    ui.label("Thêm sản phẩm hoặc Import Excel").classes("muted text-sm")
            st["digest"] = None
            refresh_rows(force=True)

        def rebuild_grid() -> None:
            g = grid_ref.get("grid")
            if g is not None:
                g.options["columnDefs"] = column_defs()
                refresh_rows(force=True)

        def refresh_rows(force: bool = False) -> None:
            g = grid_ref.get("grid")
            if g is None:
                return
            rows = build_rows()
            digest = repr(rows)
            if force or digest != st["digest"]:
                st["digest"] = digest
                g.options["rowData"] = rows
                g.update()
            if "count" in grid_ref:
                grid_ref["count"].set_text(f"Tổng {len(rows)} dòng")
                busy = q.busy_ids()
                grid_ref["progress"].set_text(f"Đang chạy nền: {len(busy)} sản phẩm" if busy else "")

        # ------------------------------------------------------------ thao tác
        def add_product() -> None:
            bid = current_brand()
            with database.session_scope() as s:
                ps.add_product(s, bid)
            refresh_rows(force=True)

        def on_cell_changed(e: events.GenericEventArguments) -> None:
            a = e.args
            col, new, row = a.get("colId"), a.get("newValue"), a["data"]
            pid = row["id"]
            try:
                with database.session_scope() as s:
                    if col == "category":
                        if new == MANAGE:
                            cat_dialog.open()
                            raise ServiceError("", code="silent")
                        cid = None
                        if new and new != UNCLASSIFIED:
                            c = category_service.find_by_name(s, new)
                            cid = c.id if c else None
                        ps.update_field(s, pid, "category_id", cid)
                    elif col in FIELD_MAP:
                        ps.update_field(s, pid, FIELD_MAP[col], new)
            except ServiceError as err:
                if err.message:
                    theme.toast(err.message, "error")
            refresh_rows(force=True)  # đồng bộ lại giá trị đã chuẩn hóa hoặc hoàn tác khi lỗi

        def on_cell_clicked(e: events.GenericEventArguments) -> None:
            a = e.args
            if a.get("colId") != "action":
                return
            row = a["data"]
            if row.get("busy"):
                return
            run_action(row["id"], row["status"], row.get("cms_url") or None)

        def run_action(pid: int, status: str, cms_url: str | None) -> None:
            label, kind = jobs.ACTIONS[status]
            try:
                if kind == "SOURCE":
                    jobs.start_source(pid, q)
                elif kind == "AI":
                    jobs.start_ai(pid, q)
                elif kind == "REVIEW":
                    ui.navigate.to(f"/review?id={pid}")
                    return
                elif kind == "SYNC":
                    info = jobs.sync_images(pid)
                    theme.toast(f"Đã gắn ảnh theo dải {info['pattern']}", "ok")
                elif kind == "PUBLISH":
                    jobs.start_publish(pid, q)
                    ui.navigate.to("/publish")
                    return
                elif kind == "VIEW":
                    if cms_url:
                        ui.navigate.to(cms_url, new_tab=True)
                    return
            except ServiceError as err:
                theme.toast(err.message, "error")
                if err.open_library:
                    lib_dialog.open(current_brand(), err.open_library)
            refresh_rows(force=True)

        def import_dialog(bid: int) -> None:
            with ui.dialog() as dlg, ui.card().classes("card p-5").style("width:520px"):
                ui.label("Import Excel").classes("font-bold text-lg")
                ui.label("Cột hợp lệ: " + ", ".join(import_service.VALID_COLUMNS) + ". Cần có Link, Page, Model, Image (ô có thể trống).").classes("text-xs muted")
                out = ui.column().classes("w-full gap-1")

                async def on_upload(ev: events.UploadEventArguments):
                    if not ev.file.name.lower().endswith((".xlsx", ".xlsm")):
                        out.clear()
                        with out:
                            ui.label("Chỉ nhận file .xlsx").style("color:var(--danger)")
                        return
                    tmp = config.storage_dir("tmp", "uploads")
                    tmp.mkdir(parents=True, exist_ok=True)
                    path = tmp / f"{uuid.uuid4().hex}.xlsx"
                    await ev.file.save(path)
                    out.clear()
                    try:
                        with database.session_scope() as s:
                            rep = import_service.import_excel(s, bid, path)
                    except ServiceError as err:
                        with out:
                            ui.label(err.message).style("color:var(--danger);font-weight:600")
                        return
                    except Exception as err:  # noqa: BLE001
                        with out:
                            ui.label(f"Không đọc được file Excel: {err}").style("color:var(--danger)")
                        return
                    finally:
                        path.unlink(missing_ok=True)
                    theme.toast(f"Đã nhập {rep.imported} sản phẩm", "ok")
                    with out:
                        ui.label(rep.summary()).classes("font-semibold")
                        if rep.invalid_rows:
                            ui.label("Dòng thiếu Link hoặc Model + Page: " + ", ".join(map(str, rep.invalid_rows))).classes("text-xs")
                        if rep.fixed_range_rows:
                            ui.label("Dòng cần sửa Page/Image: " + ", ".join(map(str, rep.fixed_range_rows))).classes("text-xs")
                        for name, lines in rep.unknown_categories.items():
                            ui.label(f"Danh mục chưa có “{name}” (dòng {', '.join(map(str, lines))}) → Chưa phân loại").classes("text-xs")
                    refresh_rows(force=True)

                ui.upload(label="Chọn file .xlsx", on_upload=on_upload, auto_upload=True).props('accept=".xlsx,.xlsm" flat bordered').classes("w-full drop")
                with ui.row().classes("justify-end w-full"):
                    ui.button("Đóng", on_click=dlg.close).props("flat no-caps")
            dlg.open()

        # ------------------------------------------------------------ vòng lặp cập nhật
        def tick() -> None:
            refresh_rows()
            st["cursor"], notes = theme.drain_notices(st["cursor"])
            for kind, msg in notes:
                theme.toast(msg, kind)

        rebuild_brands()
        rebuild_right()
        ui.timer(1.5, tick)
