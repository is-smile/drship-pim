import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import config, database  # noqa: E402


@pytest.fixture()
def env(tmp_path):
    """Thư mục dự án tạm + database SQLite riêng cho mỗi test."""
    old = config.BASE_DIR
    config.set_base_dir(tmp_path)
    database.configure(tmp_path / "rpa_store.db")
    database.init_db()
    yield tmp_path
    database.get_engine().dispose()
    config.set_base_dir(old)


@pytest.fixture()
def session(env):
    with database.session_scope() as s:
        yield s
