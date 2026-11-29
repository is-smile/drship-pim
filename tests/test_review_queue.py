import threading
import time

import pytest
from sqlmodel import select

from core import database
from core.models import OnboardingLog, Product, ProductContent
from services import product_service as ps
from services import review_service as rv
from services.errors import ServiceError
from services.task_queue import Event, StopRequested, TaskQueue


def make_ai_generated(session, brand, model, name="Tên AI"):
    p = ps.add_product(session, brand.id, model=model, page="1", image="1-2")
    p.status = "AI_GENERATED"
    p.product_name = name
    session.add(p)
    session.flush()
    from core.models import ProductContent
    session.add(ProductContent(
        product_id=p.id, seo_title=name, seo_keywords=", ".join(f"k{i}" for i in range(10)),
        slug="x", short_desc="mô tả", full_content_html="<p>a</p>",
    ))
    session.flush()
    return p


@pytest.fixture()
def brand(session):
    return ps.create_brand(session, "Sunkyung")


def test_queue_orders_by_brand_then_generated(session, brand):
    other = ps.create_brand(session, "Alpha")
    a = make_ai_generated(session, brand, "S1")
    b = make_ai_generated(session, other, "A1")
    ids = [i.id for i in rv.queue(session)]
    assert ids == [b.id, a.id]  # Alpha trước Sunkyung


def test_confirm_name_slug_and_flags(session, brand):
    p = make_ai_generated(session, brand, "S1", name="Tên AI")
    r = rv.confirm_name(session, p.id, "Máy rửa chén băng chuyền")
    assert r["slug"] == "may-rua-chen-bang-chuyen" and r["changed"] and not r["brand_warning"]
    r2 = rv.confirm_name(session, p.id, "Máy rửa chén băng chuyền")
    assert not r2["changed"]
    r3 = rv.confirm_name(session, p.id, "Máy Sunkyung X")
    assert r3["brand_warning"]
    with pytest.raises(ServiceError):
        rv.confirm_name(session, p.id, "   ")


def test_save_field_persists_and_marks_manual(session, brand):
    p = make_ai_generated(session, brand, "S1")
    rv.save_field(session, p.id, "short_desc", "mới")
    c = session.exec(select(ProductContent).where(ProductContent.product_id == p.id)).one()
    assert c.short_desc == "mới" and c.source == "MANUAL"
    with pytest.raises(ServiceError):
        rv.save_field(session, p.id, "bogus", "x")


def test_warnings_counters():
    kw = ", ".join(f"k{i}" for i in range(9))
    w = rv.warnings(kw, "x" * 500, "<p></p>", keyword_count=10, short_desc_limit=480)
    assert "9 / 10 từ khóa" in w[0] and "dư 20 ký tự" in w[1]
    assert rv.warnings(", ".join("k" * (i + 1) for i in range(10)), "ok", "", keyword_count=10, short_desc_limit=480) == []


def test_finish_review_moves_to_next_and_logs(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        p1 = make_ai_generated(s, b, "M1").id
        p2 = make_ai_generated(s, b, "M2").id
    nxt = rv.finish_review(p1)
    assert nxt == p2
    with database.session_scope() as s:
        assert s.get(Product, p1).status == "REVIEWED"
        assert s.exec(select(ProductContent).where(ProductContent.product_id == p1)).one().reviewed_at is not None
    assert rv.finish_review(p2, auto=True) is None
    with database.session_scope() as s:
        logs = s.exec(select(OnboardingLog).where(OnboardingLog.product_id == p2, OnboardingLog.stage == "REVIEW")).all()
        assert logs[0].status == "WARNING" and logs[0].message == "Tự duyệt do hết giờ"


def test_not_in_queue_after_review(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        pid = make_ai_generated(s, b, "M1").id
    rv.finish_review(pid)
    with database.session_scope() as s:
        with pytest.raises(ServiceError):
            rv.get_review(s, pid)


# ------------------------------------------------------------------ task queue
def wait_for(cond, timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.01)
    return False


def test_general_lane_dedupes_and_reports():
    q = TaskQueue(general_workers=2)
    events: list[Event] = []
    q.subscribe(events.append)
    gate = threading.Event()
    assert q.submit_general("AI", 1, gate.wait)
    assert not q.submit_general("AI", 1, lambda: None)  # trùng khi đang chạy
    assert q.is_busy(1)
    gate.set()
    assert wait_for(lambda: not q.is_busy(1))
    assert [e.phase for e in events if e.product_id == 1] == ["queued", "started", "finished"]
    assert q.submit_general("SOURCE", 1, lambda: None)  # rảnh thì nhận lại
    q.shutdown()


def test_general_failure_event_carries_message():
    q = TaskQueue()
    events = []
    q.subscribe(events.append)

    def boom():
        from services.errors import ServiceError
        raise ServiceError("Chưa có API Key, kiểm tra Settings")

    q.submit_general("AI", 7, boom)
    assert wait_for(lambda: any(e.phase == "failed" for e in events))
    assert next(e for e in events if e.phase == "failed").message == "Chưa có API Key, kiểm tra Settings"
    assert not q.is_busy(7)
    q.shutdown()


def test_cms_lane_is_strictly_serial_and_idle_hook_fires():
    q = TaskQueue()
    running, peak, done = [0], [0], []
    lock = threading.Lock()
    idle = threading.Event()
    q.on_cms_idle = idle.set

    def job(pid):
        def run():
            with lock:
                running[0] += 1
                peak[0] = max(peak[0], running[0])
            time.sleep(0.05)
            with lock:
                running[0] -= 1
            done.append(pid)
        return run

    positions = [q.submit_publish(i, job(i)) for i in (1, 2, 3)]
    assert positions[0] == 1 and positions[1] >= 2
    assert q.submit_publish(2, job(2)) is None  # đang chờ: không nhận trùng
    assert idle.wait(5)
    assert done == [1, 2, 3] and peak[0] == 1
    q.shutdown()


def test_publish_stop_is_not_an_error():
    q = TaskQueue()
    events = []
    q.subscribe(events.append)

    def run():
        raise StopRequested()

    q.submit_publish(5, run)
    assert wait_for(lambda: any(e.phase == "stopped" for e in events))
    assert not any(e.phase == "failed" for e in events)
    q.shutdown()
