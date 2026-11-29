import json

import pytest
from openpyxl import Workbook
from pypdf import PdfWriter
from PIL import Image
from sqlmodel import select

from core import database
from core.models import Brand, Catalog, ImagePack, PackImage, Product, ProductContent, ProductPublication
from scripts import migrate_from_excel as mg


def _xlsx(path, header, rows):
    wb = Workbook()
    ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    wb.save(path)


def _old_project(root):
    root.mkdir()
    _xlsx(root / "sunkyung_catalog.xlsx", ["Link", "Page", "Model", "Image", "Product", "Danh mục", "Tình trạng"], [
        [None, "1-2", "SK-1", "1-2", "Máy A", "Máy sấy tay", "Hoàn thành"],
        [None, "3", "SK-2", "1", "", "", ""],
        [None, "", "SK-3", "", "", "", ""],  # thiếu Page: bỏ qua
    ])
    (root / "tempdata").mkdir()
    w = PdfWriter()
    w.add_blank_page(100, 100)
    w.add_blank_page(110, 100)
    with open(root / "tempdata" / "sunkyung.pdf", "wb") as f:
        w.write(f)
    pics = root / "picture" / "sunkyung picture"
    pics.mkdir(parents=True)
    for n in ("1.png", "2.png", "2 copy.png", "logo.png"):
        Image.new("RGB", (2, 2)).save(pics / n)
    prod = root / "temp_data" / "sunkyung" / "Máy A"
    prod.mkdir(parents=True)
    (prod / "data.json").write_text(json.dumps({
        "seo_title": "Máy A", "seo_keywords": "a, b", "slug": "may-a", "short_desc": "mô tả", "full_content": "<p>x</p>",
    }, ensure_ascii=False), encoding="utf-8")
    (prod / "catalog_pages.pdf").write_bytes(b"%PDF-1.4")
    (prod / "posted.txt").write_text("ok")


def test_migration_end_to_end_and_idempotent(env):
    old = env / "old"
    _old_project(old)
    with database.session_scope() as s:
        rep = mg.migrate(old, s)
    assert rep.brands == 1 and rep.catalogs == 1 and rep.images_imported == 2
    assert any("trùng số 2" in x for x in rep.skipped) and any("không có số" in x for x in rep.skipped)
    assert any("thiếu Link hoặc Model + Page" in x for x in rep.skipped)
    assert rep.products_by_status.get("PUBLISHED") == 1
    with database.session_scope() as s:
        a = s.exec(select(Product).where(Product.sku_model == "SK-1")).one()
        b = s.exec(select(Product).where(Product.sku_model == "SK-2")).one()
        assert a.status == "PUBLISHED" and b.status == "PENDING"
        assert s.exec(select(ProductContent).where(ProductContent.product_id == a.id)).one().slug == "may-a"
        assert s.exec(select(ProductPublication).where(ProductPublication.product_id == a.id)).one().status == "PUBLISHED"
        assert s.exec(select(Catalog)).one().is_default
        pack = s.exec(select(ImagePack)).one()
        assert pack.is_active and sorted(i.original_index for i in s.exec(select(PackImage)).all()) == [1, 2]
        assert a.category_id is not None
        n_products = len(s.exec(select(Product)).all())
    # chạy lại: không tạo trùng
    with database.session_scope() as s:
        rep2 = mg.migrate(old, s)
    with database.session_scope() as s:
        assert len(s.exec(select(Product)).all()) == n_products
        assert len(s.exec(select(Brand)).all()) == 1
        assert len(s.exec(select(ImagePack)).all()) == 1
    assert rep2.catalogs == 0 and rep2.images_imported == 0


def test_old_column_names_are_reported_not_imported(env):
    old = env / "old2"
    old.mkdir()
    _xlsx(old / "abc_catalog.xlsx", ["Số trang", "Model", "Hình ảnh"], [["1", "M1", "1"]])
    with database.session_scope() as s:
        rep = mg.migrate(old, s)
    assert any("thiếu cột" in x for x in rep.skipped)
    with database.session_scope() as s:
        assert s.exec(select(Product)).all() == []


def test_empty_source_reports_note(env):
    (env / "empty").mkdir()
    with database.session_scope() as s:
        rep = mg.migrate(env / "empty", s)
    assert rep.brands == 0 and rep.notes
