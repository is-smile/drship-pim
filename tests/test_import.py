import pytest
from openpyxl import Workbook
from sqlmodel import select

from core.models import Product, ProductSource
from services import category_service as cs
from services import import_service as imp
from services import product_service as ps
from services.errors import ServiceError


def _xlsx(tmp_path, header, rows, name="in.xlsx"):
    wb = Workbook()
    ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    path = tmp_path / name
    wb.save(path)
    return path


@pytest.fixture()
def brand(session):
    return ps.create_brand(session, "Sunkyung")


def test_import_ok(session, env, brand):
    cs.create_category(session, "Máy sấy tay")
    path = _xlsx(env, ["Link", "Page", "Model", "Image", "Product", "Danh mục"], [
        [None, "16-17", "SK-2030", "1-3, 5", "Máy A", "máy sấy tay"],
        ["https://x.com/p", None, None, "1", None, None],
    ])
    rep = imp.import_excel(session, brand.id, path)
    assert rep.imported == 2
    prods = session.exec(select(Product)).all()
    by_model = {p.sku_model: p for p in prods}
    assert by_model["SK-2030"].source_type == "CATALOG_PDF"
    assert by_model["SK-2030"].category_id is not None
    assert by_model["SK-2030"].image_pattern == "1-3, 5"
    web = next(p for p in prods if p.sku_model is None)
    assert web.source_type == "WEB_SCRAPE"
    src = session.exec(select(ProductSource).where(ProductSource.product_id == by_model["SK-2030"].id)).one()
    assert src.catalog_pages == "16-17"


def test_old_column_names_rejected(session, env, brand):
    path = _xlsx(env, ["Đường dẫn", "Model", "Số trang", "Hình ảnh"], [["x", "M", "1", "1"]])
    with pytest.raises(ServiceError) as e:
        imp.import_excel(session, brand.id, path)
    msg = e.value.message
    assert msg.startswith("Thiếu cột:") and "Link" in msg and "Page" in msg and "Image" in msg
    assert session.exec(select(Product)).all() == []


def test_missing_one_column(session, env, brand):
    path = _xlsx(env, ["Link", "Page", "Model"], [["x", None, None]])
    with pytest.raises(ServiceError) as e:
        imp.import_excel(session, brand.id, path)
    assert "Image" in e.value.message


def test_duplicate_model_skipped(session, env, brand):
    ps.add_product(session, brand.id, model="SK-1", page="1")
    path = _xlsx(env, ["Link", "Page", "Model", "Image"], [
        [None, "2", "sk-1", None], [None, "3", "SK-2", None], [None, "4", "SK-2", None],
    ])
    rep = imp.import_excel(session, brand.id, path)
    assert rep.imported == 1 and rep.skipped_duplicate_model == 2


def test_bad_syntax_kept_but_blanked(session, env, brand):
    path = _xlsx(env, ["Link", "Page", "Model", "Image"], [["https://x", "1-", "M1", "a"]])
    rep = imp.import_excel(session, brand.id, path)
    assert rep.imported == 1 and rep.fixed_range_rows == [2]
    p = session.exec(select(Product)).one()
    assert p.image_pattern is None


def test_rows_without_input_reported(session, env, brand):
    path = _xlsx(env, ["Link", "Page", "Model", "Image"], [[None, None, "M-only", None], [None, None, None, None]])
    rep = imp.import_excel(session, brand.id, path)
    assert rep.imported == 0 and rep.invalid_rows == [2] and rep.blank_rows == 1


def test_unknown_category_reported(session, env, brand):
    path = _xlsx(env, ["Link", "Page", "Model", "Image", "Danh mục"], [[None, "1", "M1", None, "Không có"]])
    rep = imp.import_excel(session, brand.id, path)
    assert rep.imported == 1 and "Không có" in rep.unknown_categories
    assert session.exec(select(Product)).one().category_id is None


def test_numeric_cells_from_excel(session, env, brand):
    path = _xlsx(env, ["Link", "Page", "Model", "Image"], [[None, 16.0, "M1", 1.0]])
    imp.import_excel(session, brand.id, path)
    p = session.exec(select(Product)).one()
    assert p.image_pattern == "1"
