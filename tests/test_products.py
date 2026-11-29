import pytest
from sqlmodel import select

from core.models import Product, ProductSource
from services import product_service as ps
from services.errors import ServiceError


def test_brand_default_names(session):
    assert ps.create_brand(session, None).name == "Name"
    assert ps.create_brand(session, "").name == "Name1"
    assert ps.create_brand(session, "  ").name == "Name2"


def test_brand_duplicate_rejected(session):
    ps.create_brand(session, "Sun Kyung")
    with pytest.raises(ServiceError) as e:
        ps.create_brand(session, "sun kyung")
    assert e.value.message == "Brand đã tồn tại"


def test_source_type_by_link(session):
    b = ps.create_brand(session, "B")
    web = ps.add_product(session, b.id, link="https://a.b/c")
    cat = ps.add_product(session, b.id, model="M", page="3")
    assert web.source_type == "WEB_SCRAPE" and cat.source_type == "CATALOG_PDF"


def test_edit_locks_by_status(session):
    b = ps.create_brand(session, "B")
    p = ps.add_product(session, b.id, model="M", page="3", image="1")
    ps.update_field(session, p.id, "catalog_pages", "4-5")
    p.status = "RAW_EXTRACTED"
    session.add(p)
    with pytest.raises(ServiceError) as e:
        ps.update_field(session, p.id, "catalog_pages", "9")
    assert e.value.code == "locked"
    ps.update_field(session, p.id, "image_pattern", "1-3, 5")
    p.status = "IMAGE_SYNCED"
    session.add(p)
    with pytest.raises(ServiceError):
        ps.update_field(session, p.id, "image_pattern", "1")
    p.status = "PUBLISHED"
    session.add(p)
    with pytest.raises(ServiceError):
        ps.update_field(session, p.id, "product_name", "x")


@pytest.mark.parametrize("bad", ["1-", "3-1", "a", "1,,"])
def test_reject_bad_image_pattern(session, bad):
    b = ps.create_brand(session, "B")
    p = ps.add_product(session, b.id, model="M", page="3", image="1")
    with pytest.raises(ServiceError) as e:
        ps.update_field(session, p.id, "image_pattern", bad)
    assert e.value.code == "bad_range"
    session.refresh(p)
    assert p.image_pattern == "1"


def test_missing_numbers():
    assert ps.missing_numbers("1-3, 5", {1, 2, 3, 4}) == [5]
    assert ps.missing_numbers("", set()) == []
    assert ps.missing_numbers("1-2", set()) == [1, 2]


def test_link_edit_changes_source_type(session):
    b = ps.create_brand(session, "B")
    p = ps.add_product(session, b.id, model="M", page="3")
    ps.update_field(session, p.id, "source_url", "https://x.y")
    session.refresh(p)
    assert p.source_type == "WEB_SCRAPE"
    assert ps.has_input(session, p.id)
    src = session.exec(select(ProductSource).where(ProductSource.product_id == p.id)).one()
    assert src.source_url == "https://x.y"
