import os
import time

import pytest

from core import config, database
from core.models import AppSettings, Product
from services import jobs, settings_service as ss
from services import product_service as ps
from services.errors import ServiceError
from services.task_queue import TaskQueue


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("LLM_API_KEY", "GEMINI_API_KEY", "CMS_EMAIL", "CMS_PASSWORD"):
        monkeypatch.delenv(k, raising=False)


def test_review_validation_ranges():
    ok = dict(keyword_count=10, short_desc_limit=480, review_timer_seconds=60, on_timeout="WAIT")
    assert ss.validate_review(ok) == {}
    assert "keyword_count" in ss.validate_review({**ok, "keyword_count": 0})
    assert "keyword_count" in ss.validate_review({**ok, "keyword_count": 31})
    assert "short_desc_limit" in ss.validate_review({**ok, "short_desc_limit": 99})
    assert "review_timer_seconds" in ss.validate_review({**ok, "review_timer_seconds": "abc"})
    assert "on_timeout" in ss.validate_review({**ok, "on_timeout": "X"})


def test_save_review_persists(session):
    ss.save_review(session, dict(keyword_count=12, short_desc_limit=500, review_timer_seconds=90, on_timeout="WAIT"))
    cfg = session.get(AppSettings, 1)
    assert (cfg.keyword_count, cfg.short_desc_limit, cfg.review_timer_seconds, cfg.on_timeout) == (12, 500, 90, "WAIT")
    with pytest.raises(ServiceError):
        ss.save_review(session, dict(keyword_count=0, short_desc_limit=500, review_timer_seconds=90, on_timeout="WAIT"))


def test_credentials_go_to_env_only_not_database(session, env):
    ss.save_credentials(session, model="gemini-2.5-flash", api_key="AIzaSyREALKEY123", cms_email="me@x.vn", cms_password="s3cret!")
    text = (env / ".env").read_text(encoding="utf-8")
    assert "LLM_API_KEY=AIzaSyREALKEY123" in text and "CMS_PASSWORD=s3cret!" in text
    # không bí mật nào lọt vào database
    import sqlite3
    con = sqlite3.connect(env / "rpa_store.db")
    dump = "\n".join(con.iterdump())
    con.close()
    for secret in ("AIzaSyREALKEY123", "s3cret!", "me@x.vn"):
        assert secret not in dump
    st = ss.credential_status()
    assert st.complete


def test_blank_secret_keeps_old_value(session, env):
    ss.save_credentials(session, model="m", api_key="KEY-ONE-1234", cms_email="a@b.vn", cms_password="pw1")
    ss.save_credentials(session, model="m2", api_key="", cms_email="", cms_password="pw2")
    env_map = config.read_env()
    assert env_map["LLM_API_KEY"] == "KEY-ONE-1234" and env_map["CMS_EMAIL"] == "a@b.vn" and env_map["CMS_PASSWORD"] == "pw2"
    assert session.get(AppSettings, 1).llm_model == "m2"


def test_first_time_requires_all_fields(session, env):
    with pytest.raises(ServiceError):
        ss.save_credentials(session, model="m", api_key="", cms_email="a@b.vn", cms_password="p")


def test_placeholder_values_count_as_unconfigured(env):
    (env / ".env").write_text("LLM_API_KEY=your_gemini_api_key\nCMS_EMAIL=your_email@example.com\nCMS_PASSWORD=your_password\n")
    st = ss.credential_status()
    assert not st.llm_key and not st.cms_email and not st.cms_password


def test_legacy_gemini_key_is_read_then_migrated(session, env):
    (env / ".env").write_text("GEMINI_API_KEY=AIzaLEGACYKEY999\nOTHER=keep\n")
    assert config.get_secret("LLM_API_KEY") == "AIzaLEGACYKEY999"
    ss.save_credentials(session, model="m", api_key="", cms_email="a@b.vn", cms_password="p")
    # chưa nhập key mới: giữ nguyên key cũ; nhập mới thì đổi tên khóa
    ss.save_credentials(session, model="m", api_key="AIzaNEWKEY12345", cms_email="", cms_password="")
    text = (env / ".env").read_text()
    assert "LLM_API_KEY=AIzaNEWKEY12345" in text and "GEMINI_API_KEY" not in text and "OTHER=keep" in text


def test_start_ai_without_key_does_not_change_state(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        p = ps.add_product(s, b.id, link="https://x")
        p.status = "RAW_EXTRACTED"
        s.add(p)
        pid = p.id
    q = TaskQueue()
    with pytest.raises(ServiceError) as e:
        jobs.start_ai(pid, q)
    assert e.value.message == "Chưa có API Key, kiểm tra Settings"
    with database.session_scope() as s:
        assert s.get(Product, pid).status == "RAW_EXTRACTED"
    q.shutdown()


def test_start_source_requires_input(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        pid = ps.add_product(s, b.id).id
    q = TaskQueue()
    with pytest.raises(ServiceError) as e:
        jobs.start_source(pid, q)
    assert e.value.message == "Dòng này chưa có Link hoặc Page"
    q.shutdown()


def test_publish_ready_none_and_requires_account(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        bid = b.id
    q = TaskQueue()
    with pytest.raises(ServiceError) as e:
        jobs.publish_ready(bid, q)
    assert e.value.message == "Chưa có sản phẩm sẵn sàng"
    with database.session_scope() as s:
        p = ps.add_product(s, bid, model="M", page="1")
        p.status = "IMAGE_SYNCED"
        s.add(p)
    with pytest.raises(ServiceError) as e:
        jobs.publish_ready(bid, q)
    assert e.value.code == "no_cms_account"
    q.shutdown()


def test_actions_cover_every_status():
    from core.models import STATUSES
    assert set(jobs.ACTIONS) == set(STATUSES)
    assert jobs.ACTIONS["PENDING"][0] == "Chạy GĐ1" and jobs.ACTIONS["CMS_FAIL"][0] == "Thử lại CMS"
