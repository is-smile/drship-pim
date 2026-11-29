# THIẾT KẾ DỮ LIỆU GIAI ĐOẠN 1 (MVP)
## Dự án: SmartPost RPA (HoReCa Content Automation)

> **Phiên bản MVP 1.0 (28/11/2026).** Chỉ mô tả phần dữ liệu **giai đoạn 1 đọc và ghi**. Bản đầy đủ (mọi bảng, DDL, SQLModel): `docs/DATABASE_SCHEMA.md`.
> Nghiệp vụ: `docs/mvp/FRD_MVP.md`.

---

## 1. Nguyên tắc

* **Tạo toàn bộ schema ngay từ MVP** bằng DDL ở `docs/DATABASE_SCHEMA.md` mục 5 (hoặc `SQLModel.metadata.create_all` với toàn bộ model ở mục 6). Lý do:
  * Bảng chưa dùng gần như không tốn gì.
  * `products.category_id` có khóa ngoại tới `categories`; SQLite báo lỗi khi ghi bảng con nếu bảng cha không tồn tại.
  * Giai đoạn 2, 3 không phải viết migration tạo bảng.
* **Code MVP chỉ đọc/ghi các bảng và cột trong tài liệu này.** Bảng, cột còn lại để trống (NULL hoặc giá trị mặc định).
* Một nguồn sự thật cho DDL: `docs/DATABASE_SCHEMA.md`. Tài liệu này không chép lại DDL để tránh hai bản lệch nhau.

### 1.1. Lưu trữ
| Nơi | Nội dung |
| :--- | :--- |
| `rpa_store.db` (SQLite) | Mọi dữ liệu có cấu trúc |
| `storage/catalogs/{brand_code}/{sha256}.pdf` | Catalog PDF |
| `storage/raw_extracts/{product_id}/` | PDF đã cắt, PDF tải về, text cào được |
| `storage/pictures/{brand_code}/{pack_id}/{số}.{đuôi}` | Ảnh trong gói |
| `storage/tmp/{phiên}/` | Giải nén tạm cho bước xem trước |
| `storage/errors/{product_id}/{thời điểm}/` | Ảnh chụp và Playwright trace khi lỗi CMS |
| `storage/backups/` | Bản sao lưu `rpa_store.db` hằng ngày |
| `.env` | `LLM_API_KEY`, `CMS_EMAIL`, `CMS_PASSWORD` (không vào database) |

Database chỉ lưu **đường dẫn tương đối** (tính từ thư mục dự án) để chuyển máy được.

### 1.2. Kết nối
Chạy ở mỗi kết nối (sự kiện `connect` của SQLAlchemy trong `core/database.py`):
```sql
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA busy_timeout = 5000;
```
Mỗi tác vụ nền mở **session riêng**, transaction ngắn; không giữ session qua lần gọi AI hay Playwright (đọc dữ liệu → đóng session → gọi bên ngoài → mở session mới để ghi kết quả).

---

## 2. Sơ đồ các bảng MVP dùng

```mermaid
erDiagram
    BRANDS ||--o{ PRODUCTS : "quản lý"
    BRANDS ||--o{ CATALOGS : "có nhiều catalog PDF"
    BRANDS ||--o{ IMAGE_PACKS : "có nhiều gói ảnh"
    CATEGORIES ||--o{ PRODUCTS : "phân loại (dùng chung mọi brand)"
    CATALOGS ||--o{ PRODUCT_SOURCES : "nguồn trang PDF"
    IMAGE_PACKS ||--o{ PACK_IMAGES : "chứa ảnh"
    PACK_IMAGES ||--o{ PRODUCT_IMAGES : "được gắp"
    PRODUCTS ||--o| PRODUCT_SOURCES : "nguồn thô"
    PRODUCTS ||--o| PRODUCT_CONTENTS : "nội dung vi"
    PRODUCTS ||--o{ PRODUCT_IMAGES : "ảnh đã gắn"
    PRODUCTS ||--o| PRODUCT_PUBLICATIONS : "kết quả đăng vi"
    PRODUCTS ||--o{ ONBOARDING_LOGS : "lịch sử chạy"
    PROMPT_TEMPLATES ||--o{ ONBOARDING_LOGS : "prompt đã dùng"
```
`APP_SETTINGS` là bảng một dòng, không quan hệ.

---

## 3. Máy trạng thái ở MVP

```mermaid
flowchart TD
    PENDING([PENDING]) -->|Chạy GĐ1: cào web / cắt PDF| RAW_EXTRACTED[RAW_EXTRACTED]
    RAW_EXTRACTED -->|Prompt 1.1 rồi 2.1| EVAL_AI{AI}
    EVAL_AI -->|Đạt| AI_GENERATED[AI_GENERATED]
    EVAL_AI -->|Lỗi| AI_FAIL[AI_FAIL]
    AI_FAIL -->|Thử lại AI| EVAL_AI
    AI_GENERATED -->|Save / Next hoặc hết giờ đã xác nhận tên| REVIEWED[REVIEWED]
    REVIEWED -->|Gắn ảnh: dải ảnh đủ| IMAGE_SYNCED[IMAGE_SYNCED]
    IMAGE_SYNCED -->|Đăng bản VI| EVAL_CMS{CMS}
    EVAL_CMS -->|Lưu thành công| PUBLISHED([PUBLISHED])
    EVAL_CMS -->|Lỗi| CMS_FAIL[CMS_FAIL]
    CMS_FAIL -->|Thử lại CMS| EVAL_CMS
```

* Ở MVP, `PUBLISHED` = `product_publications(locale='vi').status = 'PUBLISHED'`.
* Chuyển trạng thái chỉ qua một hàm `transition(product_id, to_status)` trong `core/state.py`, kiểm tra bảng chuyển tiếp ở FRD-GEN-01, cập nhật `updated_at` và ghi `onboarding_logs` trong cùng transaction.
* **Phục hồi khi mở ứng dụng:** không có trạng thái "đang chạy" lưu trong database; tác vụ dở dang chỉ chưa đổi trạng thái nên tự trở về bước trước. Riêng `product_publications` có `status = 'PENDING'` mà `cms_product_id` khác NULL thì giữ nguyên: lần đăng sau mở lại theo `cms_url`/`cms_product_id` và cập nhật.

---

## 4. Bảng và cột MVP dùng

Kiểu, ràng buộc, mặc định: xem `docs/DATABASE_SCHEMA.md` mục 4. Dưới đây là **cách MVP dùng**.

### 4.1. `brands`
| Cột | MVP dùng |
| :--- | :--- |
| `code` | Tên bỏ dấu, chữ thường, nối `_`; dùng làm tên thư mục. Không đổi sau khi tạo |
| `name` | Tên hiển thị, giá trị biến `{brand_name}`, dùng để kiểm tra tên brand lọt vào nội dung AI |
| `created_at` | "Ngày tạo brand" ở thẻ brand |

### 4.2. `catalogs`
Dùng đủ các cột. Catalog đầu tiên của brand có `is_default = 1`. "Đang dùng cho n sản phẩm" = `COUNT(product_sources WHERE catalog_id = ?)`.

### 4.3. `image_packs`, `pack_images`
Dùng đủ các cột. `source_file` là tên file `.zip`. Mỗi brand tối đa một gói `is_active = 1` (chỉ mục duy nhất từng phần có sẵn trong DDL).

### 4.4. `products`
| Cột | MVP dùng |
| :--- | :--- |
| `brand_id`, `sku_model`, `product_name`, `image_pattern`, `status`, `created_at`, `updated_at` | Có |
| `source_type` | `WEB_SCRAPE` nếu có Link, ngược lại `CATALOG_PDF` |
| `category_id` | Gán ở ô Danh mục của List hoặc cột Danh mục khi Import Excel; NULL = "Chưa phân loại" |
| `image_pack_id` | **Luôn NULL** (dùng gói đang dùng của brand) |

`product_name` giữ **tên đề xuất của AI** cho tới khi người dùng xác nhận ở Review, sau đó là tên đã xác nhận.

### 4.4a. `categories`
| Cột | MVP dùng |
| :--- | :--- |
| `name` | **Đúng chữ trong ô "Thể Loại" của CMS** (bot gõ chính chữ này); duy nhất không phân biệt hoa thường (`COLLATE NOCASE`); dùng chung mọi brand |
| `cms_label_vi` | **Không dùng trong MVP** (cột có sẵn cho giai đoạn 2 nếu cần tên app khác nhãn CMS) |
| `cms_label_en` | **Không dùng** (giai đoạn 2) |
| `created_at` | Có |

Lưu `name` sau khi bỏ khoảng trắng đầu cuối. Xóa danh mục: `ON DELETE SET NULL` ở `products.category_id` đưa sản phẩm về "Chưa phân loại".

### 4.5. `product_sources`
| Cột | MVP dùng |
| :--- | :--- |
| `source_url` | Cột Link |
| `catalog_pages` | Cột Page |
| `catalog_id` | NULL khi tạo; ghi **id catalog mặc định tại thời điểm chạy GĐ1** |
| `raw_pdf_path` | PDF đã cắt (catalog) hoặc PDF tải về (web) |
| `raw_text_path` | Text cào được (web) |

Một dòng `product_sources` được tạo cùng lúc với `products`.

### 4.6. `product_contents` (chỉ `locale = 'vi'`)
| Cột | MVP dùng |
| :--- | :--- |
| `seo_title`, `short_desc`, `full_content_html`, `origin_country` | Từ prompt 2.1, người dùng sửa ở Review |
| `seo_keywords` | Lưu chuỗi phân cách bằng dấu phẩy (AI trả mảng, ghép lại) |
| `slug` | Tạo từ `product_name` khi xác nhận tên ở Review; trước đó lấy từ tên đề xuất |
| `source` | `AI` khi sinh; `MANUAL` khi người dùng sửa bất kỳ trường nào |
| `generated_at` | Lần sinh gần nhất |
| `reviewed_at` | Khi Save / Next hoặc tự duyệt do hết giờ |
| `source_hash` | **Không dùng** (giai đoạn 2) |

Ở Review, mỗi lần sửa xong một ô là **lưu thật** vào dòng này (FRD-REV-08 AF4), không có bản nháp riêng; trạng thái sản phẩm chỉ đổi khi Save / Next hoặc hết giờ.

### 4.7. `product_images`
Dùng đủ các cột. Gắn lại ảnh: xóa mọi dòng của sản phẩm rồi tạo mới trong một transaction.

### 4.8. `product_publications` (chỉ `locale = 'vi'`)
| Cột | MVP dùng |
| :--- | :--- |
| `status` | `PENDING` khi sản phẩm vào `IMAGE_SYNCED`; `PUBLISHED` hoặc `FAILED` |
| `cms_product_id`, `cms_url` | Ghi **ngay** khi CMS báo lưu thành công, hoặc khi bước 1 tìm thấy sản phẩm có sẵn (chỉ `cms_product_id`) |
| `failed_step` | Khóa bước (đã chốt dạng chữ): `LOGIN_FIND`, `FILL_BASIC`, `CATEGORY`, `FILL_CONTENT`, `UPLOAD_IMAGES`, `SAVE_VI`. Giai đoạn 2 thêm `ATTRIBUTES`, `SWITCH_EN`, `FILL_EN`, `SAVE_EN` |
| `last_error` | Thông báo lỗi ngắn (không chứa mật khẩu) |
| `published_at` | Thời điểm lưu thành công |

Số lần lỗi liên tiếp (FRD-PUB-04 AF1) đếm từ `onboarding_logs` (`stage = 'PHASE_2_CMS'`, `status = 'ERROR'` sau lần `SUCCESS` gần nhất), không thêm cột.

### 4.9. `prompt_templates` (chỉ đọc ở MVP)
Seed khi khởi tạo database:
| Mã | `group_no` | `variant_no` | `is_system` | `is_active` | Nguồn nội dung |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1.1 | 1 | 1 | 1 | 1 | Gộp prompt đề xuất tên của `module2_gemini.py` (nguồn web) và `module1_catalog_pdf.py` (nguồn catalog) |
| 2.1 | 2 | 1 | 1 | 1 | Gộp prompt sinh nội dung của hai file trên, **thêm yêu cầu trả JSON** |
| 3.1 | 3 | 1 | 1 | 1 | Seed sẵn cho giai đoạn 2, MVP không gọi |

Quy tắc khi gộp:
* Thay tên thương hiệu viết cứng bằng `{brand_name}`, "dưới 400 ký tự" bằng `{short_desc_limit}`, "10 từ khóa" bằng `{keyword_count}`.
* Hai nguồn khác nhau ở phần mở đầu thì dùng biến `{product_url}` và `{sku_model}`; biến không có giá trị thì thay bằng chuỗi rỗng.
* Biến hợp lệ ở MVP: `{product_url}`, `{sku_model}`, `{product_name}`, `{brand_name}`, `{keyword_count}`, `{short_desc_limit}`.

> **Đã chốt (29/11/2026):** gộp hai bộ prompt (web và catalog) thành 1.1 và 2.1, thêm biến `{sku_model}`. Biến này đã được thêm vào danh sách biến ở `docs/DATABASE_SCHEMA.md` 4.12, `docs/FRD.md` (FRD-SET-04) và `docs/UI_SPEC.md` 7.3.

Seed chỉ chạy khi bảng trống (`INSERT OR IGNORE` theo `(group_no, variant_no)`), không ghi đè prompt người dùng đã sửa ở giai đoạn sau.

### 4.10. `app_settings`
| Cột | MVP dùng |
| :--- | :--- |
| `keyword_count`, `short_desc_limit`, `review_timer_seconds`, `on_timeout` | Tab "Cấu hình Review" |
| `llm_model` | Tab "Thông tin tài khoản CMS và API Key" |
| `llm_provider` | Cố định `gemini` |
| `translate_enabled`, `llm_base_url`, `unrar_path` | **Không dùng** |

### 4.11. `onboarding_logs`
| `stage` | `action` | Khi nào |
| :--- | :--- | :--- |
| `PHASE_1_DATA` | `SCRAPE`, `PDF_SLICE` | Chạy GĐ1 |
| `PHASE_1_DATA` | `LLM_CALL` | Mỗi lần gọi prompt 1.1, 2.1 (kèm `prompt_template_id`); lần gọi lại do trượt kiểm tra ghi `WARNING` kèm lý do |
| `REVIEW` | `REVIEW_SAVE` | Save / Next (`SUCCESS`), tự duyệt do hết giờ (`WARNING`, "Tự duyệt do hết giờ") |
| `MEDIA` | `IMAGE_SYNC` | Gắn ảnh thành công hoặc bị chặn vì thiếu ảnh |
| `PHASE_2_CMS` | `CMS_PLAYWRIGHT` | Mỗi bước đăng xong hoặc lỗi; `locale = 'vi'`; lỗi kèm đường dẫn thư mục `storage/errors/...` trong `message`; bỏ qua bước `CATEGORY` vì "Chưa phân loại" ghi `WARNING` |

`message` không bao giờ chứa API Key, mật khẩu hay nội dung `.env`.

### 4.12. Bảng chưa dùng ở MVP
`product_attributes`, `product_extra_contents`, `help_notes`, `help_videos`: tạo sẵn, để trống.

---

## 5. Truy vấn chính

**Thiếu ảnh của một sản phẩm** (dải ảnh đã tách thành danh sách số ở Python):
```sql
SELECT pi.original_index
FROM pack_images pi
JOIN image_packs ip ON ip.id = pi.pack_id
WHERE ip.brand_id = :brand_id AND ip.is_active = 1;
-- thiếu = set(dải ảnh) - set(kết quả)
```
List tính thiếu ảnh cho cả brand bằng **một** truy vấn trên rồi so ở Python, không truy vấn từng dòng.

**Hàng đợi Review:**
```sql
SELECT p.id, p.sku_model, b.name AS brand
FROM products p JOIN brands b ON b.id = p.brand_id
LEFT JOIN product_contents c ON c.product_id = p.id AND c.locale = 'vi'
WHERE p.status = 'AI_GENERATED'
ORDER BY b.name, c.generated_at;
```

**Sẵn sàng đăng của một brand:**
```sql
SELECT p.id FROM products p
WHERE p.brand_id = :brand_id AND p.status = 'IMAGE_SYNCED'
ORDER BY p.updated_at;
```

**Danh sách danh mục cho hộp Quản lý danh mục:**
```sql
SELECT c.id, c.name, COUNT(p.id) AS so_san_pham
FROM categories c LEFT JOIN products p ON p.category_id = c.id
GROUP BY c.id ORDER BY c.name COLLATE NOCASE;
```

**Số liệu thẻ brand:**
```sql
SELECT
  COUNT(*)                                                     AS tong,
  SUM(status = 'AI_GENERATED')                                 AS cho_duyet,
  SUM(status = 'PUBLISHED')                                    AS da_dang,
  SUM(status = 'AI_FAIL')                                      AS loi_ai,
  SUM(status = 'CMS_FAIL')                                     AS loi_cms
FROM products WHERE brand_id = :brand_id;
```

---

## 6. Chuyển dữ liệu từ hệ thống cũ (script `scripts/migrate_from_excel.py`)

Chạy một lần, đọc dữ liệu cũ, **không sửa hay xóa** file cũ. Chạy lại được (bỏ qua dòng đã có theo `brand_id + sku_model`, hoặc `brand_id + source_url` khi không có Model).

| Bước | Nguồn cũ | Ghi vào |
| :--- | :--- | :--- |
| 1 | Mỗi file `{brand}_danh_sach_san_pham.xlsx` / `{brand}_catalog.xlsx` | `brands` (một brand mỗi tên) |
| 2 | `tempdata/{brand}.pdf` | `catalogs` (`is_default = 1`), chép file vào `storage/catalogs/` theo `sha256` |
| 3 | Ảnh trong `picture/{brand}/` | Một `image_packs` "Nhập từ thư mục cũ" (`is_active = 1`), `pack_images` theo số đầu tiên trong tên file; file trùng số hoặc không có số ghi vào báo cáo |
| 4 | Mỗi dòng Excel | `products` + `product_sources`: Link → `source_url`, Model → `sku_model`, Page → `catalog_pages`, Image → `image_pattern`, Product → `product_name`, Danh mục → `category_id` (tạo danh mục nếu chưa có; tên phải đúng chữ như trên CMS) |
| 5 | `data.json` của sản phẩm (nếu có) | `product_contents(vi, source='AI')`; trạng thái `AI_GENERATED` |
| 6 | `posted.txt` / cột Trạng thái là đã đăng | `products.status = 'PUBLISHED'`, `product_publications(vi, 'PUBLISHED')` (không có `cms_url` thì để NULL) |
| 7 | Dòng không có dữ liệu thô | `PENDING` |

Cuối script in báo cáo: số brand, sản phẩm theo trạng thái, ảnh nhập, dòng bị bỏ qua và lý do. Chạy trên bản sao `rpa_store.db` trước, kiểm tra ở giao diện, rồi mới chạy thật.

> **Đã chốt (29/11/2026):** người dùng **đổi tên cột** trong các file Excel cũ sang tên mới (Link, Page, Model, Image, Product, Danh mục) trước khi chạy script; script và Import Excel chỉ nhận tên cột mới. Đường dẫn `tempdata/`, `picture/`, `data.json`, `posted.txt` cần kiểm tra lại trên dữ liệu thật trước khi viết script.

---

## 7. Sao lưu
* Lần đầu mở ứng dụng mỗi ngày: `sqlite3.Connection.backup()` sang `storage/backups/rpa_store_YYYYMMDD.db`; xóa bản cũ, giữ 14 bản mới nhất.
* An toàn khi đang ở chế độ WAL (backup API đọc nhất quán).
* Thư mục `storage/` (PDF, ảnh) **không** sao lưu tự động ở MVP; Help hướng dẫn người dùng tự chép.

---

## 8. Kiểm thử dữ liệu (thuộc NFR-10)
| Hàm / luồng | Trường hợp cần có |
| :--- | :--- |
| Tách dải (`parse_ranges`) | `"1-3, 5"`, `"16-17"`, `"5"`, `" 1 - 3 ,5 "`, rỗng, `"1-"`, `"3-1"`, `"a"` |
| Lấy số từ tên file | `Design 5.png`, `03.webp`, `Design 6 copy.jpg`, `logo.png`, `Ảnh 12 (1).jpg` |
| Tạo slug | Có dấu, `đ`, ký tự đặc biệt, nhiều khoảng trắng, chữ hoa |
| `transition()` | Mọi cặp hợp lệ; ít nhất 3 cặp không hợp lệ bị từ chối; log được ghi |
| Kiểm tra đầu ra AI | Sai số từ khóa, vượt ký tự, chứa tên brand (có dấu, không dấu, hoa thường), JSON thiếu khóa |
| Import Excel | Đúng tên cột, tên cột cũ bị từ chối, thiếu cột, trùng Model, ô sai cú pháp, tên danh mục chưa có |
| Danh mục | Tạo trùng (khác hoa thường) bị từ chối; xóa đưa sản phẩm về NULL |
| Ghi gói ảnh | Lỗi giữa chừng thì rollback và không còn file rác |
