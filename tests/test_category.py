import pytest

from services import category_service as cs
from services import product_service as ps
from services.errors import ServiceError


def test_create_and_list(session):
    cs.create_category(session, "  Máy sấy tay ")
    cs.create_category(session, "Xe đẩy")
    names = [r.name for r in cs.list_categories(session)]
    assert names == ["Máy sấy tay", "Xe đẩy"]


def test_create_empty_rejected(session):
    with pytest.raises(ServiceError):
        cs.create_category(session, "   ")


@pytest.mark.parametrize("dup", ["MÁY SẤY TAY", "máy sấy tay", " Máy sấy tay "])
def test_duplicate_case_insensitive_with_accents(session, dup):
    cs.create_category(session, "Máy sấy tay")
    with pytest.raises(ServiceError) as e:
        cs.create_category(session, dup)
    assert e.value.message == "Danh mục đã tồn tại"


def test_rename_conflict(session):
    a = cs.create_category(session, "A")
    cs.create_category(session, "B")
    with pytest.raises(ServiceError):
        cs.rename_category(session, a.id, "b")
    assert cs.rename_category(session, a.id, "A mới").name == "A mới"


def test_delete_sets_products_unclassified(session):
    brand = ps.create_brand(session, "Sunkyung")
    cat = cs.create_category(session, "Xe đẩy")
    p = ps.add_product(session, brand.id, model="SK-1", page="1", category_id=cat.id)
    assert cs.count_products(session, cat.id) == 1
    assert cs.delete_category(session, cat.id) == 1
    session.refresh(p)
    assert p.category_id is None
    assert cs.list_categories(session) == []
