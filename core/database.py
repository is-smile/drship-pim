"""Engine SQLite (WAL), tạo schema, seed, sao lưu hằng ngày, session ngắn."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine, select

from core import config
from core.models import AppSettings, PromptTemplate
from core.prompts import SYSTEM_PROMPTS

_engine: Engine | None = None


def _set_pragmas(dbapi_con, _record) -> None:
    cur = dbapi_con.cursor()
    cur.execute("PRAGMA foreign_keys = ON")
    cur.execute("PRAGMA journal_mode = WAL")
    cur.execute("PRAGMA busy_timeout = 5000")
    cur.close()


def configure(db_file: str | Path | None = None) -> Engine:
    """Tạo engine mới (unit test truyền đường dẫn tạm hoặc ``:memory:``)."""
    global _engine
    if _engine is not None:
        _engine.dispose()
    path = str(db_file) if db_file is not None else str(config.db_path())
    url = "sqlite://" if path == ":memory:" else f"sqlite:///{path}"
    kwargs = {"connect_args": {"check_same_thread": False}}
    if path == ":memory:":
        from sqlalchemy.pool import StaticPool
        kwargs["poolclass"] = StaticPool
    _engine = create_engine(url, **kwargs)
    event.listen(_engine, "connect", _set_pragmas)
    return _engine


def get_engine() -> Engine:
    return _engine if _engine is not None else configure()


def init_db() -> None:
    """Tạo toàn bộ bảng, chỉ mục từng phần, dòng cấu hình và prompt hệ thống."""
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        if s.get(AppSettings, 1) is None:
            s.add(AppSettings(id=1))
        for group_no, variant_no, title, body in SYSTEM_PROMPTS:
            exists = s.exec(
                select(PromptTemplate).where(
                    PromptTemplate.group_no == group_no, PromptTemplate.variant_no == variant_no
                )
            ).first()
            if exists is None:  # không ghi đè prompt người dùng đã sửa
                s.add(PromptTemplate(
                    group_no=group_no, variant_no=variant_no, title=title, body=body,
                    is_active=True, is_system=True,
                ))
        s.commit()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Session ngắn: commit khi xong, rollback khi lỗi.

    Không giữ session qua lần gọi AI hay Playwright.
    """
    with Session(get_engine(), expire_on_commit=False) as s:
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise


# ---------------------------------------------------------------- sao lưu
def daily_backup(keep: int = 14) -> Path | None:
    """Lần đầu mở ứng dụng mỗi ngày: sqlite3 backup API, giữ ``keep`` bản mới nhất."""
    src_path = config.db_path()
    if not src_path.exists():
        return None
    folder = config.storage_dir("backups")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"rpa_store_{date.today():%Y%m%d}.db"
    if not target.exists():
        src = sqlite3.connect(src_path)
        dst = sqlite3.connect(target)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
    backups = sorted(folder.glob("rpa_store_*.db"))
    for old in backups[:-keep]:
        old.unlink(missing_ok=True)
    return target
