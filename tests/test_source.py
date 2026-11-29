import pytest
from pypdf import PdfReader, PdfWriter
from sqlmodel import select

from core import config, database
from core.models import OnboardingLog, Product, ProductSource
from services import library_service as lib
from services import product_service as ps
from services import source_service as src
from services.errors import ServiceError


def make_pdf(path, pages):
    w = PdfWriter()
    for i in range(pages):
        w.add_blank_page(width=100 + i, height=100)
    with open(path, "wb") as f:
        w.write(f)
    return path


def setup_catalog_product(env, pages_in_catalog=20, page="16-17", model="SK-1"):
    with database.session_scope() as s:
        b = ps.create_brand(s, "Sunkyung")
        lib.add_catalog(s, b.id, make_pdf(env / "cat.pdf", pages_in_catalog))
        p = ps.add_product(s, b.id, model=model, page=page)
        return b.id, p.id


def test_slice_pdf_pages(env):
    cat = make_pdf(env / "c.pdf", 10)
    n = src.slice_pdf(cat, "2-3, 7", env / "out" / "x.pdf")
    assert n == 3 and len(PdfReader(str(env / "out" / "x.pdf")).pages) == 3


def test_slice_out_of_range(env):
    cat = make_pdf(env / "c.pdf", 5)
    with pytest.raises(ServiceError) as e:
        src.slice_pdf(cat, "4-9", env / "x.pdf")
    assert e.value.message == "Catalog chỉ có 5 trang"


def test_run_phase1_catalog(env):
    _, pid = setup_catalog_product(env)
    src.run_phase1(pid)
    with database.session_scope() as s:
        p = s.get(Product, pid)
        ps_ = s.exec(select(ProductSource).where(ProductSource.product_id == pid)).one()
        logs = s.exec(select(OnboardingLog).where(OnboardingLog.product_id == pid)).all()
        assert p.status == "RAW_EXTRACTED"
        assert ps_.catalog_id is not None  # ghi catalog đã dùng
        assert (config.abs_path(ps_.raw_pdf_path)).exists()
        assert len(PdfReader(str(config.abs_path(ps_.raw_pdf_path))).pages) == 2
        assert any(l.action == "PDF_SLICE" for l in logs)


def test_phase1_requires_catalog(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        pid = ps.add_product(s, b.id, model="M", page="1").id
    with pytest.raises(ServiceError) as e:
        src.run_phase1(pid)
    assert e.value.message == "Brand chưa có catalog PDF" and e.value.open_library == "catalog"


def test_phase1_page_beyond_catalog(env):
    _, pid = setup_catalog_product(env, pages_in_catalog=5, page="4-9")
    with pytest.raises(ServiceError) as e:
        src.run_phase1(pid)
    assert e.value.message == "Catalog chỉ có 5 trang"
    with database.session_scope() as s:
        assert s.get(Product, pid).status == "PENDING"


def test_phase1_missing_input(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        pid = ps.add_product(s, b.id, model="M").id  # có Model nhưng không có Page
    with pytest.raises(ServiceError) as e:
        src.run_phase1(pid)
    assert e.value.message == "Dòng này chưa có Link hoặc Page"


def test_phase1_only_from_pending(env):
    _, pid = setup_catalog_product(env)
    src.run_phase1(pid)
    with pytest.raises(ServiceError):
        src.run_phase1(pid)


class FakeResp:
    def __init__(self, text="", content=b"", status=200):
        self.text, self._content, self.status_code = text, content, status

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"{self.status_code}")

    def iter_content(self, chunk_size=8192):
        yield self._content


def test_scrape_web_with_pdf(env, monkeypatch):
    html = '<html><nav>menu</nav><body><h1>Máy</h1><a href="/files/spec.pdf">PDF</a><script>x()</script></body></html>'
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        return FakeResp(text=html) if url.endswith("/p") else FakeResp(content=b"%PDF-1.4 data")

    monkeypatch.setattr(src.requests, "get", fake_get)
    res = src.scrape_web("https://hang.com/p", env / "raw")
    assert res["pdf_path"].read_bytes().startswith(b"%PDF")
    text = res["text_path"].read_text(encoding="utf-8")
    assert "Máy" in text and "menu" not in text and "x()" not in text
    assert calls[1] == "https://hang.com/files/spec.pdf"


def test_scrape_web_text_only_and_http_error(env, monkeypatch):
    monkeypatch.setattr(src.requests, "get", lambda url, **kw: FakeResp(text="<body>chỉ chữ</body>"))
    res = src.scrape_web("https://a/p", env / "raw")
    assert res["pdf_path"] is None and "chỉ chữ" in res["text_path"].read_text(encoding="utf-8")
    monkeypatch.setattr(src.requests, "get", lambda url, **kw: FakeResp(status=404))
    with pytest.raises(ServiceError):
        src.scrape_web("https://a/p", env / "raw2")


def test_run_phase1_web(env, monkeypatch):
    monkeypatch.setattr(src.requests, "get", lambda url, **kw: FakeResp(text="<body>nội dung</body>"))
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        pid = ps.add_product(s, b.id, link="https://a/p").id
    src.run_phase1(pid)
    with database.session_scope() as s:
        row = s.exec(select(ProductSource).where(ProductSource.product_id == pid)).one()
        assert s.get(Product, pid).status == "RAW_EXTRACTED"
        assert row.raw_pdf_path is None and config.abs_path(row.raw_text_path).exists()
