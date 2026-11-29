"""Import Excel (chỉ nhận tên cột mới: Link, Page, Model, Image, Product, Danh mục)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook
from sqlmodel import Session, select

from core.models import Product
from core.utils import is_valid_ranges
from services import category_service, product_service
from services.errors import ServiceError

REQUIRED = ("Link", "Page", "Model", "Image")
OPTIONAL = ("Product", "Danh mục")
VALID_COLUMNS = REQUIRED + OPTIONAL


@dataclass
class ImportReport:
    imported: int = 0
    skipped_duplicate_model: int = 0
    blank_rows: int = 0
    invalid_rows: list[int] = field(default_factory=list)  # dòng thiếu Link hoặc (Model và Page)
    fixed_range_rows: list[int] = field(default_factory=list)  # Page/Image sai cú pháp -> để trống
    unknown_categories: dict[str, list[int]] = field(default_factory=dict)

    def summary(self) -> str:
        parts = [f"Đã nhập {self.imported} sản phẩm"]
        if self.skipped_duplicate_model:
            parts.append(f"Bỏ qua {self.skipped_duplicate_model} dòng trùng Model")
        if self.invalid_rows:
            parts.append(f"{len(self.invalid_rows)} dòng thiếu Link hoặc Model + Page")
        if self.fixed_range_rows:
            parts.append(f"{len(self.fixed_range_rows)} dòng có Page/Image sai cú pháp cần sửa")
        if self.unknown_categories:
            parts.append(f"{len(self.unknown_categories)} tên danh mục chưa có")
        return ". ".join(parts)


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def read_rows(path: str | Path) -> tuple[list[str], list[tuple[int, dict[str, str]]]]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    it = ws.iter_rows(values_only=True)
    try:
        header = [_cell(c) for c in next(it)]
    except StopIteration:
        raise ServiceError("File Excel trống", code="empty")
    rows = []
    for i, values in enumerate(it, start=2):
        rows.append((i, {header[j]: _cell(v) for j, v in enumerate(values) if j < len(header) and header[j]}))
    wb.close()
    return header, rows


def import_excel(session: Session, brand_id: int, path: str | Path) -> ImportReport:
    header, rows = read_rows(path)
    present = {h.casefold(): h for h in header if h}
    missing = [c for c in REQUIRED if c.casefold() not in present]
    if missing:
        raise ServiceError(
            f"Thiếu cột: {', '.join(missing)}. Cột hợp lệ: {', '.join(VALID_COLUMNS)}", code="missing_columns"
        )
    col = {name: present.get(name.casefold()) for name in VALID_COLUMNS}

    def get(row: dict[str, str], name: str) -> str:
        key = col.get(name)
        return row.get(key, "") if key else ""

    report = ImportReport()
    existing_models = {
        (m or "").casefold()
        for m in session.exec(select(Product.sku_model).where(Product.brand_id == brand_id)).all() if m
    }
    for lineno, row in rows:
        link, page, model, image = get(row, "Link"), get(row, "Page"), get(row, "Model"), get(row, "Image")
        name, cat_name = get(row, "Product"), get(row, "Danh mục")
        if not any((link, page, model, image, name, cat_name)):
            report.blank_rows += 1
            continue
        if not link and not (model and page):
            report.invalid_rows.append(lineno)
            continue
        if model and model.casefold() in existing_models:
            report.skipped_duplicate_model += 1
            continue
        fixed = False
        if page and not is_valid_ranges(page):
            page, fixed = "", True
        if image and not is_valid_ranges(image):
            image, fixed = "", True
        if fixed:
            report.fixed_range_rows.append(lineno)
        category_id = None
        if cat_name:
            cat = category_service.find_by_name(session, cat_name)
            if cat:
                category_id = cat.id
            else:
                report.unknown_categories.setdefault(cat_name, []).append(lineno)
        product_service.add_product(
            session, brand_id, link=link, model=model, page=page, image=image, name=name, category_id=category_id,
        )
        if model:
            existing_models.add(model.casefold())
        report.imported += 1
    return report
