import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from core.models import AppSettings, Brand, Category, OnboardingLog, Product, PromptTemplate
from core.state import TRANSITIONS, InvalidTransition, can_transition, transition


def _product(session, status="PENDING"):
    b = Brand(code="b", name="B")
    session.add(b)
    session.flush()
    p = Product(brand_id=b.id, status=status)
    session.add(p)
    session.flush()
    return p


def test_seed_settings_and_prompts(session):
    assert session.get(AppSettings, 1).keyword_count == 10
    prompts = session.exec(select(PromptTemplate)).all()
    assert {(p.group_no, p.variant_no) for p in prompts} == {(1, 1), (2, 1), (3, 1)}
    assert all(p.is_active and p.is_system for p in prompts)


def test_init_db_is_idempotent(env, session):
    from core import database
    database.init_db()
    assert len(session.exec(select(PromptTemplate)).all()) == 3


@pytest.mark.parametrize("src,dst", [(s, d) for s, ds in TRANSITIONS.items() for d in ds])
def test_valid_transitions(session, src, dst):
    p = _product(session, src)
    transition(session, p.id, dst)
    session.flush()
    assert session.get(Product, p.id).status == dst
    logs = session.exec(select(OnboardingLog).where(OnboardingLog.product_id == p.id)).all()
    assert len(logs) == 1


@pytest.mark.parametrize("src,dst", [
    ("PENDING", "PUBLISHED"), ("PENDING", "AI_GENERATED"), ("REVIEWED", "PUBLISHED"),
    ("PUBLISHED", "PENDING"), ("AI_GENERATED", "IMAGE_SYNCED"),
])
def test_invalid_transitions_rejected(session, src, dst):
    p = _product(session, src)
    assert not can_transition(src, dst)
    with pytest.raises(InvalidTransition):
        transition(session, p.id, dst)
    assert session.get(Product, p.id).status == src


def test_category_unique_nocase_ascii(session):
    # SQLite NOCASE chỉ gập chữ ASCII; chữ có dấu do category_service kiểm tra.
    session.add(Category(name="Xe day"))
    session.flush()
    session.add(Category(name="XE DAY"))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_foreign_keys_enforced(session):
    session.add(Product(brand_id=9999))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()
