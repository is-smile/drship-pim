"""Prompt 1.1 (tên) rồi 2.1 (nội dung JSON), kiểm tra đầu ra, gọi lại một lần, ghi nội dung."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from sqlmodel import Session, select

from core import config, database
from core.models import (
    AppSettings, Brand, Product, ProductContent, ProductSource, PromptTemplate, utcnow,
)
from core.prompts import render_prompt
from core.state import log_event, transition
from core.utils import normalize_text, slugify
from services.errors import ServiceError
from services.llm_client import LLMClient, LLMError, get_default_client

REQUIRED_KEYS = ("seo_title", "seo_keywords", "short_desc", "full_content_html")
# Loại lỗi: "schema" và "empty" là nặng (AI_FAIL nếu vẫn sai sau khi gọi lại); còn lại chỉ cảnh báo.
FATAL_KINDS = {"schema", "empty"}


@dataclass
class Issue:
    kind: str  # schema | empty | keywords | length | brand | html
    message: str


@dataclass
class ContentData:
    seo_title: str = ""
    seo_keywords: list[str] = field(default_factory=list)
    short_desc: str = ""
    full_content_html: str = ""
    origin_country: str | None = None


# ---------------------------------------------------------------- phân tích và kiểm tra (thuần, dễ test)
def parse_json_output(raw: str) -> dict:
    """Bỏ hàng rào ```json ... ``` và lấy khối ``{...}`` ngoài cùng. Sai -> ValueError."""
    text = (raw or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("Không thấy JSON")
    data = json.loads(text[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("JSON không phải đối tượng")
    return data


def normalize_keywords(value) -> list[str]:
    if isinstance(value, str):
        value = value.split(",")
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for k in value:
        k = str(k).strip().lower()
        if k:
            out.append(k)
    return out


def to_content(data: dict) -> ContentData:
    html = str(data.get("full_content_html") or data.get("full_content") or "").replace("**", "")
    return ContentData(
        seo_title=str(data.get("seo_title") or "").strip(),
        seo_keywords=normalize_keywords(data.get("seo_keywords")),
        short_desc=str(data.get("short_desc") or "").replace("**", "").strip(),
        full_content_html=html.strip(),
        origin_country=(str(data["origin_country"]).strip() or None) if data.get("origin_country") else None,
    )


def contains_brand(text: str, brand_name: str) -> bool:
    """Không phân biệt hoa thường và dấu (bắt cả ``Sunkyung``, ``sunkyung``, ``SUN KYUNG`` không dấu)."""
    if not brand_name.strip():
        return False
    needle = normalize_text(brand_name)
    hay = normalize_text(text)
    return needle in hay or needle.replace(" ", "") in hay.replace(" ", "")


def unclosed_tags(html: str) -> list[str]:
    stack: list[str] = []
    void = {"br", "hr", "img", "meta", "link", "input"}
    bad: list[str] = []
    for m in re.finditer(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)[^>]*?(/?)>", html):
        closing, tag, selfclose = m.group(1), m.group(2).lower(), m.group(3)
        if tag in void or selfclose:
            continue
        if not closing:
            stack.append(tag)
        elif stack and stack[-1] == tag:
            stack.pop()
        elif tag in stack:
            while stack and stack[-1] != tag:
                bad.append(stack.pop())
            stack.pop()
        else:
            bad.append(tag)
    return bad + stack


def check_content(
    c: ContentData, *, brand_name: str, keyword_count: int, short_desc_limit: int, expect_table: bool = False
) -> list[Issue]:
    issues: list[Issue] = []
    if not c.seo_title:
        issues.append(Issue("schema", "thiếu seo_title"))
    if not c.full_content_html:
        issues.append(Issue("empty", "full_content_html rỗng"))
    if not c.short_desc:
        issues.append(Issue("empty", "short_desc rỗng"))
    if len(c.seo_keywords) != keyword_count:
        issues.append(Issue("keywords", f"cần đúng {keyword_count} từ khóa (đang có {len(c.seo_keywords)})"))
    if len(c.short_desc) > short_desc_limit:
        issues.append(Issue("length", f"short_desc dài {len(c.short_desc)} ký tự, tối đa {short_desc_limit}"))
    blob = " ".join([c.seo_title, ", ".join(c.seo_keywords), c.short_desc, c.full_content_html])
    if contains_brand(blob, brand_name):
        issues.append(Issue("brand", f"nội dung chứa tên thương hiệu \"{brand_name}\", hãy bỏ hoàn toàn"))
    if expect_table and "<table" not in c.full_content_html.lower():
        issues.append(Issue("html", "tài liệu có bảng thông số nhưng full_content_html thiếu thẻ <table>"))
    return issues


def clean_name(raw: str) -> str:
    line = (raw or "").strip().splitlines()[0] if (raw or "").strip() else ""
    return line.strip().strip('"').strip("'").strip()


# ---------------------------------------------------------------- dữ liệu đầu vào cho một lần chạy
@dataclass
class _Ctx:
    product_id: int
    brand_name: str
    sku_model: str | None
    url: str | None
    name: str | None
    doc_path: Path | None
    keyword_count: int
    short_desc_limit: int
    model: str
    p1: PromptTemplate
    p2: PromptTemplate
    expect_table: bool


def _load_ctx(session: Session, product_id: int) -> _Ctx:
    p = session.get(Product, product_id)
    if p is None:
        raise ServiceError("Sản phẩm không tồn tại", code="missing")
    brand = session.get(Brand, p.brand_id)
    src = session.exec(select(ProductSource).where(ProductSource.product_id == product_id)).one()
    cfg = session.get(AppSettings, 1)
    prompts = {
        pt.group_no: pt for pt in session.exec(
            select(PromptTemplate).where(PromptTemplate.is_active == True, PromptTemplate.group_no <= 2)  # noqa: E712
        ).all()
    }
    doc = src.raw_pdf_path or src.raw_text_path
    doc_path = config.abs_path(doc) if doc else None
    return _Ctx(
        product_id=product_id, brand_name=brand.name, sku_model=p.sku_model, url=src.source_url,
        name=p.product_name, doc_path=doc_path, keyword_count=cfg.keyword_count,
        short_desc_limit=cfg.short_desc_limit, model=cfg.llm_model, p1=prompts[1], p2=prompts[2],
        expect_table=bool(src.raw_pdf_path),
    )


def _vars(ctx: _Ctx, name: str | None) -> dict:
    return dict(
        product_url=ctx.url, sku_model=ctx.sku_model, product_name=name, brand_name=ctx.brand_name,
        keyword_count=ctx.keyword_count, short_desc_limit=ctx.short_desc_limit,
    )


def _log(product_id: int, status: str, message: str, prompt_id: int | None = None) -> None:
    with database.session_scope() as s:
        log_event(s, product_id, "PHASE_1_DATA", "LLM_CALL", status, message, prompt_template_id=prompt_id)


# ---------------------------------------------------------------- gọi AI
def _suggest_name(llm: LLMClient, ctx: _Ctx) -> str:
    prompt = render_prompt(ctx.p1.body, **_vars(ctx, ctx.name))
    name = clean_name(llm.generate(prompt, file_path=ctx.doc_path))
    _log(ctx.product_id, "SUCCESS", "Đề xuất tên (prompt 1.1)", ctx.p1.id)
    if name and contains_brand(name, ctx.brand_name):
        reason = f"tên chứa tên thương hiệu \"{ctx.brand_name}\", hãy bỏ hoàn toàn"
        _log(ctx.product_id, "WARNING", f"Gọi lại prompt 1.1: {reason}", ctx.p1.id)
        retry = prompt + f"\n\nLẦN TRƯỚC SAI: {reason}. Trả lại DUY NHẤT 1 dòng tên đúng."
        name = clean_name(llm.generate(retry, file_path=ctx.doc_path)) or name
    if not name:
        raise LLMError("AI không trả về tên sản phẩm", code="empty_name")
    return name


def _generate_content(llm: LLMClient, ctx: _Ctx, name: str) -> tuple[ContentData, list[Issue]]:
    """Gọi 2.1; trượt kiểm tra thì gọi lại đúng một lần kèm lý do. Trả kết quả cuối và lỗi còn lại."""
    base = render_prompt(ctx.p2.body, **_vars(ctx, name))

    def once(prompt: str) -> tuple[ContentData | None, list[Issue]]:
        raw = llm.generate(prompt, file_path=ctx.doc_path, json_schema={"type": "object"})
        try:
            content = to_content(parse_json_output(raw))
        except (ValueError, json.JSONDecodeError) as e:
            return None, [Issue("schema", f"JSON không hợp lệ ({e})")]
        content.seo_title = content.seo_title or name
        return content, check_content(
            content, brand_name=ctx.brand_name, keyword_count=ctx.keyword_count,
            short_desc_limit=ctx.short_desc_limit, expect_table=ctx.expect_table,
        )

    content, issues = once(base)
    _log(ctx.product_id, "SUCCESS" if not issues else "WARNING",
         "Sinh nội dung (prompt 2.1)" + ("" if not issues else ": " + "; ".join(i.message for i in issues)), ctx.p2.id)
    if issues:
        reason = "; ".join(i.message for i in issues)
        _log(ctx.product_id, "WARNING", f"Gọi lại prompt 2.1 một lần: {reason}", ctx.p2.id)
        retry_prompt = base + f"\n\nLẦN TRƯỚC SAI: {reason}. Hãy sửa đúng và trả lại JSON đầy đủ."
        content2, issues2 = once(retry_prompt)
        if content2 is not None:
            content, issues = content2, issues2
        elif content is None:
            issues = issues2
    return content, issues  # type: ignore[return-value]


def _save_content(session: Session, product_id: int, name: str, c: ContentData) -> ProductContent:
    row = session.exec(
        select(ProductContent).where(ProductContent.product_id == product_id, ProductContent.locale == "vi")
    ).first() or ProductContent(product_id=product_id, locale="vi")
    row.seo_title = c.seo_title or name
    row.seo_keywords = ", ".join(c.seo_keywords)
    row.slug = slugify(name)
    row.short_desc = c.short_desc
    row.full_content_html = c.full_content_html
    row.origin_country = c.origin_country
    row.source = "AI"
    row.generated_at = utcnow()
    row.reviewed_at = None
    session.add(row)
    return row


def run(product_id: int, llm: LLMClient | None = None) -> None:
    """``RAW_EXTRACTED`` / ``AI_FAIL`` -> ``AI_GENERATED`` hoặc ``AI_FAIL``.

    Thử lại dùng dữ liệu thô có sẵn (không cào lại, không cắt lại).
    """
    with database.session_scope() as s:
        p = s.get(Product, product_id)
        if p is None:
            raise ServiceError("Sản phẩm không tồn tại", code="missing")
        if p.status not in ("RAW_EXTRACTED", "AI_FAIL"):
            raise ServiceError("Sản phẩm chưa có dữ liệu thô để chạy AI", code="bad_state")
        ctx = _load_ctx(s, product_id)
    if ctx.doc_path is None or not ctx.doc_path.exists():
        raise ServiceError("Chưa có tài liệu nguồn, hãy chạy GĐ1 lại", code="no_doc")
    if llm is None:
        llm = get_default_client(ctx.model)  # ném "Chưa có API Key" trước khi đổi trạng thái (AF4)

    try:
        name = _suggest_name(llm, ctx)
        content, issues = _generate_content(llm, ctx, name)
        fatal = [i for i in issues if i.kind in FATAL_KINDS]
        if content is None or fatal:
            raise LLMError("AI trả nội dung sai định dạng: " + "; ".join(i.message for i in issues), code="bad_output")
    except (ServiceError, Exception) as e:  # noqa: BLE001
        msg = e.message if isinstance(e, ServiceError) else f"Lỗi AI: {str(e)[:300]}"
        with database.session_scope() as s:
            transition(s, product_id, "AI_FAIL", stage="PHASE_1_DATA", action="LLM_CALL", message=msg, log_status="ERROR")
        raise LLMError(msg, code="ai_fail") from e

    with database.session_scope() as s:
        p = s.get(Product, product_id)
        p.product_name = name
        s.add(p)
        _save_content(s, product_id, name, content)
        for it in issues:
            log_event(s, product_id, "PHASE_1_DATA", "LLM_CALL", "WARNING", f"Còn cảnh báo: {it.message}",
                      prompt_template_id=ctx.p2.id)
        transition(s, product_id, "AI_GENERATED", stage="PHASE_1_DATA", action="LLM_CALL",
                   message="Đã sinh tên và nội dung")


def regenerate_content(product_id: int, name: str, llm: LLMClient | None = None) -> None:
    """Review: người dùng đổi tên rồi chọn "Sinh lại". Lỗi thì giữ nội dung cũ và báo lỗi."""
    with database.session_scope() as s:
        p = s.get(Product, product_id)
        if p is None or p.status != "AI_GENERATED":
            raise ServiceError("Chỉ sinh lại được khi sản phẩm đang ở AI đã sinh", code="bad_state")
        ctx = _load_ctx(s, product_id)
    if ctx.doc_path is None or not ctx.doc_path.exists():
        raise ServiceError("Chưa có tài liệu nguồn", code="no_doc")
    llm = llm or get_default_client(ctx.model)
    content, issues = _generate_content(llm, ctx, name)
    if content is None or any(i.kind in FATAL_KINDS for i in issues):
        raise LLMError("AI trả nội dung sai định dạng, giữ nội dung cũ", code="bad_output")
    with database.session_scope() as s:
        p = s.get(Product, product_id)
        p.product_name = name
        s.add(p)
        _save_content(s, product_id, name, content)
        for it in issues:
            log_event(s, product_id, "PHASE_1_DATA", "LLM_CALL", "WARNING", f"Còn cảnh báo: {it.message}")
