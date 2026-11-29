import json

import pytest
from sqlmodel import select

from core import config, database
from core.models import OnboardingLog, Product, ProductContent, ProductSource
from services import ai_service as ai
from services import product_service as ps
from services.errors import ServiceError
from services.llm_client import LLMClient, LLMError


def good_data(n=10, **over):
    d = {
        "seo_title": "Máy sấy tay SK-2030",
        "seo_keywords": [f"từ khóa {i}" for i in range(n)],
        "short_desc": "Sấy nhanh\nTiết kiệm điện\nXuất xứ Hàn Quốc",
        "full_content_html": "<p>Thông số kỹ thuật</p><table><tr><td>1</td></tr></table><p>Xuất xứ Hàn Quốc</p>",
        "origin_country": "Hàn Quốc",
    }
    d.update(over)
    return d


def content(**over):
    return ai.to_content(good_data(**over))


def check(c, **kw):
    base = dict(brand_name="Sunkyung", keyword_count=10, short_desc_limit=480, expect_table=True)
    base.update(kw)
    return ai.check_content(c, **base)


# ------------------------------------------------------------------ kiểm tra thuần
def test_good_content_passes():
    assert check(content()) == []


def test_wrong_keyword_count():
    issues = check(content(n=8))
    assert [i.kind for i in issues] == ["keywords"]
    assert "cần đúng 10 từ khóa" in issues[0].message


def test_keywords_string_and_lowercase_normalised():
    c = ai.to_content(good_data(seo_keywords="Máy Sấy, Tay Nhanh ,, KHÔ"))
    assert c.seo_keywords == ["máy sấy", "tay nhanh", "khô"]


def test_short_desc_over_limit():
    issues = check(content(short_desc="x" * 481))
    assert [i.kind for i in issues] == ["length"]
    assert check(content(short_desc="x" * 480)) == []


@pytest.mark.parametrize("leak", ["sunkyung", "SUNKYUNG", "Sun Kyung", "Sünkyung"])
def test_brand_leak_variants(leak):
    issues = check(content(short_desc=f"Máy của {leak} rất tốt\nXuất xứ Hàn Quốc"))
    assert "brand" in [i.kind for i in issues]


def test_brand_check_skipped_when_empty():
    assert check(content(), brand_name="") == []


def test_missing_table_only_when_expected():
    c = content(full_content_html="<p>abc</p>")
    assert [i.kind for i in check(c)] == ["html"]
    assert check(c, expect_table=False) == []


def test_empty_content_is_fatal():
    issues = check(content(full_content_html="", short_desc=""))
    assert {i.kind for i in issues} >= {"empty"}


def test_parse_json_variants():
    assert ai.parse_json_output('```json\n{"a": 1}\n```') == {"a": 1}
    assert ai.parse_json_output('Đây là kết quả: {"a": 1} xong') == {"a": 1}
    for bad in ("", "không có json", "[1,2]", "{a:1}"):
        with pytest.raises(ValueError):
            ai.parse_json_output(bad)


def test_unclosed_tags():
    assert ai.unclosed_tags("<p>a</p><table><tr><td>x</td></tr></table>") == []
    assert ai.unclosed_tags("<p>abc") == ["p"]
    assert ai.unclosed_tags("a<br>b<br/>") == []


def test_double_star_removed():
    c = ai.to_content(good_data(full_content_html="<p>**đậm**</p>", short_desc="**a**"))
    assert "**" not in c.full_content_html and "**" not in c.short_desc


# ------------------------------------------------------------------ luồng chạy với LLM giả
class FakeLLM(LLMClient):
    def __init__(self, responses):
        self.responses = list(responses)
        self.prompts = []

    def generate(self, prompt, file_path=None, text=None, json_schema=None):
        self.prompts.append(prompt)
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r if isinstance(r, str) else json.dumps(r)


@pytest.fixture()
def ready(env):
    """Sản phẩm RAW_EXTRACTED có tài liệu văn bản."""
    with database.session_scope() as s:
        b = ps.create_brand(s, "Sunkyung")
        p = ps.add_product(s, b.id, link="https://x.y/p", model="SK-2030")
        p.status = "RAW_EXTRACTED"
        s.add(p)
        doc = config.storage_dir("raw_extracts", str(p.id))
        doc.mkdir(parents=True)
        (doc / "webpage_content.txt").write_text("nội dung", encoding="utf-8")
        src = s.exec(select(ProductSource).where(ProductSource.product_id == p.id)).one()
        src.raw_text_path = config.rel_path(doc / "webpage_content.txt")
        s.add(src)
        return p.id


def state(pid):
    with database.session_scope() as s:
        p = s.get(Product, pid)
        c = s.exec(select(ProductContent).where(ProductContent.product_id == pid)).first()
        logs = s.exec(select(OnboardingLog).where(OnboardingLog.product_id == pid)).all()
        return p.status, p.product_name, c, logs


def test_run_success(ready):
    llm = FakeLLM(["Máy sấy tay SK-2030", good_data()])
    ai.run(ready, llm)
    status, name, c, logs = state(ready)
    assert status == "AI_GENERATED" and name == "Máy sấy tay SK-2030"
    assert c.slug == "may-say-tay-sk-2030" and c.source == "AI"
    assert len(c.seo_keywords.split(", ")) == 10
    assert any(l.prompt_template_id for l in logs)
    assert "Sunkyung" in llm.prompts[0]  # biến {brand_name} được điền


def test_wrong_keyword_count_triggers_one_retry_with_reason(ready):
    llm = FakeLLM(["Tên SK-2030", good_data(n=8), good_data(n=10)])
    ai.run(ready, llm)
    assert state(ready)[0] == "AI_GENERATED"
    assert "cần đúng 10 từ khóa" in llm.prompts[-1]
    assert len(llm.prompts) == 3


def test_brand_leak_retried_once(ready):
    llm = FakeLLM(["Tên SK-2030", good_data(short_desc="sunkyung tốt\nXuất xứ Hàn Quốc"), good_data()])
    ai.run(ready, llm)
    assert state(ready)[0] == "AI_GENERATED"
    assert "tên thương hiệu" in llm.prompts[-1]


def test_still_failing_length_saved_with_warning(ready):
    bad = good_data(short_desc="x" * 600)
    llm = FakeLLM(["Tên SK-2030", bad, bad])
    ai.run(ready, llm)
    status, _, c, logs = state(ready)
    assert status == "AI_GENERATED" and len(c.short_desc) == 600
    assert any(l.status == "WARNING" and "Còn cảnh báo" in (l.message or "") for l in logs)


def test_invalid_json_twice_goes_to_ai_fail(ready):
    llm = FakeLLM(["Tên SK-2030", "không phải json", "vẫn không"])
    with pytest.raises(LLMError):
        ai.run(ready, llm)
    status, _, c, logs = state(ready)
    assert status == "AI_FAIL" and c is None
    assert any(l.status == "ERROR" for l in logs)


def test_api_error_goes_to_ai_fail_then_retry_ok(ready):
    llm = FakeLLM([LLMError("Lỗi gọi AI: 503")])
    with pytest.raises(LLMError):
        ai.run(ready, llm)
    assert state(ready)[0] == "AI_FAIL"
    ai.run(ready, FakeLLM(["Tên SK-2030", good_data()]))  # thử lại từ AI_FAIL không cần cào lại
    assert state(ready)[0] == "AI_GENERATED"


def test_empty_content_fatal_after_retry(ready):
    bad = good_data(full_content_html="")
    with pytest.raises(LLMError):
        ai.run(ready, FakeLLM(["Tên", bad, bad]))
    assert state(ready)[0] == "AI_FAIL"


def test_no_api_key_does_not_change_status(ready, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ServiceError) as e:
        ai.run(ready)
    assert e.value.message == "Chưa có API Key, kiểm tra Settings"
    assert state(ready)[0] == "RAW_EXTRACTED"


def test_wrong_state_rejected(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        pid = ps.add_product(s, b.id, link="https://x").id
    with pytest.raises(ServiceError):
        ai.run(pid, FakeLLM([]))


def test_regenerate_keeps_old_content_on_failure(ready):
    ai.run(ready, FakeLLM(["Tên A SK-2030", good_data()]))
    before = state(ready)[2].short_desc
    with pytest.raises(LLMError):
        ai.regenerate_content(ready, "Tên B", FakeLLM(["rác", "rác"]))
    after = state(ready)
    assert after[2].short_desc == before and after[1] == "Tên A SK-2030"
    ai.regenerate_content(ready, "Tên B", FakeLLM([good_data(short_desc="Mới\nXuất xứ Hàn Quốc")]))
    after = state(ready)
    assert after[1] == "Tên B" and after[2].slug == "ten-b" and after[2].short_desc.startswith("Mới")
