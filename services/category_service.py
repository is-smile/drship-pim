"""Danh mục (tên = đúng chữ trong ô "Thể Loại" của CMS), dùng chung mọi brand."""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func
from sqlmodel import Session, select

from core.models import Category, Product
from services.errors import ServiceError


@dataclass
class CategoryRow:
    id: int
    name: str
    product_count: int


def _clean(name: str | None) -> str:
    return (name or "").strip()


def _find_by_name(session: Session, name: str, exclude_id: int | None = None) -> Category | None:
    """So khớp không phân biệt hoa thường kể cả chữ có dấu (NOCASE của SQLite chỉ gập ASCII)."""
    key = name.casefold()
    for c in session.exec(select(Category)).all():
        if c.id != exclude_id and c.name.casefold() == key:
            return c
    return None


def list_categories(session: Session) -> list[CategoryRow]:
    rows = session.exec(
        select(Category.id, Category.name, func.count(Product.id))
        .join(Product, Product.category_id == Category.id, isouter=True)
        .group_by(Category.id)
    ).all()
    out = [CategoryRow(id=r[0], name=r[1], product_count=r[2]) for r in rows]
    out.sort(key=lambda r: r.name.casefold())
    return out


def create_category(session: Session, name: str) -> Category:
    name = _clean(name)
    if not name:
        raise ServiceError("Tên danh mục không được để trống", code="empty")
    if _find_by_name(session, name):
        raise ServiceError("Danh mục đã tồn tại", code="duplicate")
    cat = Category(name=name)
    session.add(cat)
    session.flush()
    return cat


def rename_category(session: Session, category_id: int, new_name: str) -> Category:
    new_name = _clean(new_name)
    cat = session.get(Category, category_id)
    if cat is None:
        raise ServiceError("Danh mục không tồn tại", code="missing")
    if not new_name:
        raise ServiceError("Tên danh mục không được để trống", code="empty")
    if _find_by_name(session, new_name, exclude_id=category_id):
        raise ServiceError("Danh mục đã tồn tại", code="duplicate")
    cat.name = new_name
    session.add(cat)
    session.flush()
    return cat


def count_products(session: Session, category_id: int) -> int:
    return session.exec(
        select(func.count(Product.id)).where(Product.category_id == category_id)
    ).one()


def delete_category(session: Session, category_id: int) -> int:
    """Xóa; sản phẩm đang gán về "Chưa phân loại". Trả số sản phẩm bị ảnh hưởng.

    Việc hỏi xác nhận (AF3) do giao diện làm bằng ``count_products`` trước.
    """
    cat = session.get(Category, category_id)
    if cat is None:
        raise ServiceError("Danh mục không tồn tại", code="missing")
    affected = count_products(session, category_id)
    # Gỡ tay thay vì dựa vào ON DELETE SET NULL để chắc chắn dù PRAGMA bị tắt.
    for p in session.exec(select(Product).where(Product.category_id == category_id)).all():
        p.category_id = None
        session.add(p)
    session.flush()
    session.delete(cat)
    session.flush()
    return affected


def find_by_name(session: Session, name: str) -> Category | None:
    name = _clean(name)
    return _find_by_name(session, name) if name else None
