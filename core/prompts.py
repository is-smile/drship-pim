"""Prompt hệ thống 1.1, 2.1, 3.1 (seed vào ``prompt_templates``).

Gộp hai bộ prompt cũ (web: ``module2_gemini.py``, catalog: ``module1_catalog_pdf.py``).
Biến hợp lệ: {product_url}, {sku_model}, {product_name}, {brand_name},
{keyword_count}, {short_desc_limit}. Biến không có giá trị -> chuỗi rỗng.
Điền biến bằng ``render_prompt`` (không dùng ``str.format`` vì body có ngoặc JSON).
"""
from __future__ import annotations

VARIABLES = (
    "product_url", "sku_model", "product_name", "brand_name", "keyword_count", "short_desc_limit",
)

PROMPT_1_1 = """Bạn là chuyên gia về thiết bị bếp công nghiệp & F&B (HoReCa).
Tài liệu đính kèm là dữ liệu nguồn của sản phẩm (trang catalog PDF hoặc tài liệu/văn bản từ trang web hãng).
Đường dẫn sản phẩm (nếu có): {product_url}
Model mục tiêu (nếu có): {sku_model}

Hãy đọc tài liệu và đề xuất tên sản phẩm gồm "Tên loại thiết bị" + "MÃ MODEL".
YÊU CẦU CỰC KỲ QUAN TRỌNG:
1. BẮT BUỘC dùng thuật ngữ tiếng Việt chuyên ngành thiết bị HoReCa (Khách sạn, Nhà hàng, F&B).
2. Nếu có Model mục tiêu thì tên sản phẩm BẮT BUỘC chứa đúng mã model đó.
3. TUYỆT ĐỐI KHÔNG xuất hiện tên thương hiệu của nhà sản xuất ("{brand_name}").
Ví dụ: "Máy nắm cơm sushi tự động SSF-JXA", "Bếp chiên nhúng điện EF-4", "Lò nướng tầng gas GO-2".
Trả về DUY NHẤT 1 dòng chứa tên sản phẩm, không thêm lời giải thích hay văn bản nào khác."""

PROMPT_2_1 = """Bạn là chuyên gia viết bài chuẩn SEO cho website thương mại điện tử chuyên ngành thiết bị bếp và F&B (HoReCa).
Đường dẫn sản phẩm (nếu có): {product_url}
Model mục tiêu (nếu có): {sku_model}
Tên sản phẩm CHÍNH THỨC là: "{product_name}"

Hãy đọc kỹ tài liệu đính kèm (trang catalog PDF hoặc tài liệu/văn bản từ trang web hãng).

NGUYÊN TẮC BÓC TÁCH DỮ LIỆU & CHỐNG ẢO GIÁC (CỰC KỲ QUAN TRỌNG):
1. Trên một trang có thể có nhiều model khác nhau: CHỈ trích xuất thông tin và thông số của ĐÚNG model "{sku_model}" (nếu có model). Không lấy nhầm thông số của model khác nằm cùng trang.
2. Với bảng thông số kỹ thuật: giữ nguyên chính xác số liệu, mã ký hiệu và đơn vị đo (mm, cm, W, kW, V, Hz, kg, cmm, m3/h, Lít, bar, ºC...). TUYỆT ĐỐI KHÔNG tự bịa đặt hay suy đoán thông số, tính năng.
3. BẮT BUỘC DỊCH 100% tiêu đề cột, tên thông số, phân loại và chú thích trong bảng sang TIẾNG VIỆT chuẩn chuyên ngành. Ví dụ: "Size (WxDxH)" -> "Kích thước (Rộng x Sâu x Cao)", "Power Consumption" -> "Công suất tiêu thụ", "Power Supply" -> "Nguồn điện", "Weight" -> "Trọng lượng", "Capacity" -> "Dung tích" hoặc "Năng suất", "Material" -> "Chất liệu".
4. Tự suy luận "Quốc gia xuất xứ" của thương hiệu từ tài liệu.
5. TUYỆT ĐỐI KHÔNG xuất hiện tên thương hiệu của nhà sản xuất ("{brand_name}") trong toàn bộ văn bản.
6. Lồng ghép từ khóa SEO tự nhiên vào nội dung chi tiết.
7. TUYỆT ĐỐI KHÔNG dùng dấu ** (markdown bold), KHÔNG in đậm từ khóa.

TRẢ VỀ ĐÚNG JSON (không dùng markdown, không thêm chữ nào ngoài JSON) với 5 trường:
{
  "seo_title": "{product_name}",
  "seo_keywords": ["ĐÚNG {keyword_count} từ khóa SEO, mỗi phần tử một cụm từ, TẤT CẢ viết chữ thường, giữ khoảng trắng tự nhiên"],
  "short_desc": "Mô tả ngắn 3-4 dòng liệt kê tính năng, TỔNG DƯỚI {short_desc_limit} KÝ TỰ, KHÔNG dùng dấu gạch ngang '-' đầu dòng, xuống dòng (\\n) sau mỗi ý, dòng cuối BẮT BUỘC là: Xuất xứ [Tên Quốc Gia]",
  "full_content_html": "Nội dung chi tiết bằng HTML đơn giản (chỉ dùng thẻ <p> và <table>). BỐ CỤC: ĐẦU TIÊN là <p>Thông số kỹ thuật</p>, kế đến bảng <table border='1' cellpadding='5' cellspacing='0'> chỉ chứa thông số của model mục tiêu (đã dịch sang tiếng Việt), rồi <p>&nbsp;</p> và <p>Xuất xứ [Tên Quốc Gia]</p>, DƯỚI CÙNG là phần tính năng chi tiết bám sát tài liệu. KHÔNG dùng thẻ in đậm (<b>, <strong>, <th>) trong bảng.",
  "origin_country": "Tên quốc gia xuất xứ"
}"""

PROMPT_3_1 = """(Giai đoạn 2, MVP không gọi) Trích thuộc tính sản phẩm và gợi ý danh mục từ tài liệu đính kèm."""

SYSTEM_PROMPTS = (
    # (group_no, variant_no, title, body)
    (1, 1, "Đề xuất tên sản phẩm", PROMPT_1_1),
    (2, 1, "Sinh nội dung SEO (JSON)", PROMPT_2_1),
    (3, 1, "Thuộc tính và danh mục (giai đoạn 2)", PROMPT_3_1),
)


def render_prompt(body: str, **values: object) -> str:
    """Thay ``{biến}``; biến thiếu/None -> chuỗi rỗng. Không đụng ngoặc JSON khác."""
    out = body
    for name in VARIABLES:
        v = values.get(name)
        out = out.replace("{" + name + "}", "" if v is None else str(v))
    return out
