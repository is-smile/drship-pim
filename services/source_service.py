"""Giai đoạn 1: cắt trang catalog PDF hoặc cào web hãng -> dữ liệu thô -> ``RAW_EXTRACTED``.

Giữ logic ``module1_catalog_pdf.extract_pdf_pages`` và ``module1_scraper.get_product_data``,
nhưng nhận ``product_id`` và ghi vào ``storage/raw_extracts/{product_id}/``.
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader, PdfWriter
from sqlmodel import select

from core import config, database
from core.models import Catalog, Product, ProductSource
from core.state import log_event, transition
from core.utils import parse_ranges
from services.errors import ServiceError

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
REQUEST_TIMEOUT = 30


def slice_pdf(catalog_file: str | Path, pages: str, out_file: str | Path) -> int:
    """Cắt các trang trong dải ``pages`` (1-based) ra ``out_file``. Trả số trang đã cắt."""
    numbers = parse_ranges(pages)
    if not numbers:
        raise ServiceError("Dòng này chưa có Link hoặc Page", code="no_input")
    reader = PdfReader(str(catalog_file))
    total = len(reader.pages)
    if max(numbers) > total:
        raise ServiceError(f"Catalog chỉ có {total} trang", code="page_out_of_range")
    writer = PdfWriter()
    for n in numbers:
        writer.add_page(reader.pages[n - 1])
    out = Path(out_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        writer.write(f)
    return len(numbers)


def _download(url: str, dest: Path) -> None:
    r = requests.get(url, stream=True, timeout=REQUEST_TIMEOUT, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)


def scrape_web(url: str, out_dir: str | Path) -> dict:
    """Tải HTML, bóc văn bản, tải PDF tài liệu đính kèm nếu có."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
    except requests.RequestException as e:
        raise ServiceError(f"Không tải được trang web: {e}", code="http") from e
    soup = BeautifulSoup(resp.text, "html.parser")
    pdf_url = None
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if ".pdf" in href.lower() or ("hubfs" in href.lower() and "pdf" in href.lower()):
            pdf_url = urljoin(url, href)
            break
    pdf_path = None
    if pdf_url:
        pdf_path = out / "document.pdf"
        try:
            _download(pdf_url, pdf_path)
        except requests.RequestException:
            pdf_path = None  # còn văn bản để AI đọc
    for el in soup(["script", "style", "nav", "footer", "header"]):
        el.extract()
    text_path = out / "webpage_content.txt"
    text_path.write_text(soup.get_text(separator="\n", strip=True), encoding="utf-8")
    return {"pdf_path": pdf_path, "text_path": text_path}


def run_phase1(product_id: int) -> None:
    """Chạy GĐ1 cho một sản phẩm ``PENDING``. Session ngắn, không giữ khi làm việc nặng."""
    with database.session_scope() as s:
        p = s.get(Product, product_id)
        if p is None:
            raise ServiceError("Sản phẩm không tồn tại", code="missing")
        if p.status != "PENDING":
            raise ServiceError("Sản phẩm không ở trạng thái Chờ xử lý", code="bad_state")
        src = s.exec(select(ProductSource).where(ProductSource.product_id == product_id)).one()
        link, pages, source_type = src.source_url, src.catalog_pages, p.source_type
        catalog_id = catalog_rel = None
        if source_type == "CATALOG_PDF":
            if not (p.sku_model and pages):
                raise ServiceError("Dòng này chưa có Link hoặc Page", code="no_input")
            cat = s.exec(
                select(Catalog).where(Catalog.brand_id == p.brand_id, Catalog.is_default == True)  # noqa: E712
            ).first()
            if cat is None:
                raise ServiceError("Brand chưa có catalog PDF", code="no_catalog", open_library="catalog")
            if max(parse_ranges(pages) or [0]) > cat.page_count:
                raise ServiceError(f"Catalog chỉ có {cat.page_count} trang", code="page_out_of_range")
            catalog_id, catalog_rel = cat.id, cat.file_path
        elif not link:
            raise ServiceError("Dòng này chưa có Link hoặc Page", code="no_input")

    out_dir = config.storage_dir("raw_extracts", str(product_id))
    try:
        if source_type == "CATALOG_PDF":
            out_pdf = out_dir / "catalog_pages.pdf"
            n = slice_pdf(config.abs_path(catalog_rel), pages, out_pdf)
            action, message = "PDF_SLICE", f"Đã cắt {n} trang ({pages}) từ catalog"
            raw_pdf, raw_text = config.rel_path(out_pdf), None
        else:
            res = scrape_web(link, out_dir)
            action = "SCRAPE"
            message = "Đã cào trang web" + (" và tải PDF tài liệu" if res["pdf_path"] else " (chỉ có văn bản)")
            raw_pdf = config.rel_path(res["pdf_path"]) if res["pdf_path"] else None
            raw_text = config.rel_path(res["text_path"])
    except ServiceError:
        raise
    except Exception as e:  # lỗi đĩa, PDF hỏng...
        raise ServiceError(f"Lỗi lấy dữ liệu thô: {e}", code="phase1") from e

    with database.session_scope() as s:
        src = s.exec(select(ProductSource).where(ProductSource.product_id == product_id)).one()
        src.raw_pdf_path, src.raw_text_path, src.catalog_id = raw_pdf, raw_text, catalog_id
        s.add(src)
        log_event(s, product_id, "PHASE_1_DATA", action, "SUCCESS", message)
        transition(s, product_id, "RAW_EXTRACTED", stage="PHASE_1_DATA", action=action, message=message)
