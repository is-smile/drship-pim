# TÀI LIỆU THIẾT KẾ CƠ SỞ DỮ LIỆU SQLITE & BẢNG ÁNH XẠ DỮ LIỆU
## Dự án: SmartPost Robotic Process Automation (HoReCa Content Automation)

> **Phiên bản 2.0.** Cập nhật theo mockup và prototype đã chốt (List, Thư viện, Settings, Review, Publish, Help). Xem `docs/FRD.md` và `docs/UI_SPEC.md`.
> Thay đổi so với phiên bản 1.x được tổng hợp ở mục 9.

---

## 1. Tổng quan Kiến trúc Lưu trữ

Hệ thống dùng mô hình **SQLite kết hợp Storage vật lý**:

* **Cơ sở dữ liệu SQLite (`rpa_store.db`):**
  * Lưu 100% dữ liệu có cấu trúc: thương hiệu, sản phẩm, nội dung theo ngôn ngữ, thuộc tính, danh mục, catalog, gói ảnh, prompt, cấu hình, trạng thái đăng và nhật ký.
  * Dùng Transaction của SQLite, không còn lỗi khóa file `PermissionError` như khi dùng Excel.
* **Storage vật lý (`storage/`):**
  * Chứa file nhị phân lớn: catalog PDF, ảnh Canva đã giải nén, tài liệu đã cắt.
  * Database chỉ lưu **đường dẫn tương đối** và metadata (kích thước, `sha256`) để file `.db` nhẹ và sao lưu nhanh.
* **File `.env`:** giữ bí mật (API Key, user và mật khẩu CMS). Không đưa vào database. Cấu hình không bí mật (nhà cung cấp LLM, tên model, Base URL) lưu ở bảng `app_settings`.

Quy ước chung:
* Khóa ngoại bật bằng `PRAGMA foreign_keys = ON`.
* Thời gian lưu UTC (`DATETIME DEFAULT CURRENT_TIMESTAMP`), UI hiển thị theo giờ máy.
* Ngôn ngữ nội dung (`locale`): `vi` hoặc `en`. Mọi nội dung có ngôn ngữ đều là **một bộ riêng**, vì bản `/en/` trên m2mstore.vn là sản phẩm tách biệt để làm SEO quốc tế.

---

## 2. Sơ đồ Quan hệ Thực thể (ERD)

```mermaid
erDiagram
    BRANDS ||--o{ PRODUCTS : "quản lý"
    BRANDS ||--o{ CATALOGS : "có nhiều catalog PDF"
    BRANDS ||--o{ IMAGE_PACKS : "có nhiều gói ảnh"
    CATEGORIES ||--o{ PRODUCTS : "phân loại (do người dùng tạo)"
    CATALOGS ||--o{ PRODUCT_SOURCES : "nguồn trang PDF"
    IMAGE_PACKS ||--o{ PACK_IMAGES : "chứa ảnh"
    PACK_IMAGES ||--o{ PRODUCT_IMAGES : "được gắp"
    PRODUCTS ||--o| PRODUCT_SOURCES : "nguồn thô"
    PRODUCTS ||--o{ PRODUCT_CONTENTS : "nội dung theo locale"
    PRODUCTS ||--o{ PRODUCT_ATTRIBUTES : "thuộc tính theo locale"
    PRODUCTS ||--o{ PRODUCT_EXTRA_CONTENTS : "nội dung khác (nhóm 4)"
    PRODUCTS ||--o{ PRODUCT_IMAGES : "ảnh đã gắn"
    PRODUCTS ||--o{ PRODUCT_PUBLICATIONS : "kết quả đăng theo locale"
    PRODUCTS ||--o{ ONBOARDING_LOGS : "lịch sử chạy"
    PROMPT_TEMPLATES ||--o{ PRODUCT_EXTRA_CONTENTS : "sinh ra"
    PROMPT_TEMPLATES ||--o{ ONBOARDING_LOGS : "prompt đã dùng"

    BRANDS {
        INTEGER id PK
        TEXT code UK
        TEXT name
        DATETIME created_at
    }
    CATALOGS {
        INTEGER id PK
        INTEGER brand_id FK
        TEXT title
        TEXT file_path
        TEXT sha256
        INTEGER page_count
        BOOLEAN is_default
        DATETIME uploaded_at
    }
    IMAGE_PACKS {
        INTEGER id PK
        INTEGER brand_id FK
        TEXT name
        TEXT source_file
        BOOLEAN is_active
        DATETIME created_at
    }
    PACK_IMAGES {
        INTEGER id PK
        INTEGER pack_id FK
        INTEGER original_index "Số thứ tự lấy từ tên file"
        TEXT original_filename
        TEXT file_path
        TEXT sha256
    }
    CATEGORIES {
        INTEGER id PK
        TEXT name UK "Do người dùng tạo"
        TEXT cms_label_vi "Nhãn trong ô chọn danh mục CMS (VI)"
        TEXT cms_label_en "Nhãn trong ô chọn danh mục CMS (EN)"
        DATETIME created_at
    }
    PRODUCTS {
        INTEGER id PK
        INTEGER brand_id FK
        INTEGER category_id FK "NULL = chưa phân loại"
        INTEGER image_pack_id FK "NULL = dùng gói đang dùng của brand"
        TEXT sku_model
        TEXT product_name
        TEXT source_type
        TEXT image_pattern "vd: 1-3, 5"
        TEXT status
        DATETIME created_at
        DATETIME updated_at
    }
    PRODUCT_SOURCES {
        INTEGER id PK
        INTEGER product_id FK, UK
        INTEGER catalog_id FK "NULL nếu nguồn là web"
        TEXT source_url
        TEXT catalog_pages
        TEXT raw_pdf_path
        TEXT raw_text_path
    }
    PRODUCT_CONTENTS {
        INTEGER id PK
        INTEGER product_id FK
        TEXT locale "vi | en"
        TEXT seo_title
        TEXT seo_keywords
        TEXT slug
        TEXT short_desc
        TEXT full_content_html
        TEXT origin_country
        TEXT source "AI | MACHINE_TRANSLATE | MANUAL"
        TEXT source_hash "Băm nội dung VI đã dịch"
        DATETIME generated_at
        DATETIME reviewed_at
    }
    PRODUCT_ATTRIBUTES {
        INTEGER id PK
        INTEGER product_id FK
        TEXT locale
        TEXT name
        TEXT value
        INTEGER sort_order
        TEXT source
    }
    PRODUCT_EXTRA_CONTENTS {
        INTEGER id PK
        INTEGER product_id FK
        INTEGER prompt_id FK
        TEXT locale
        TEXT content
        DATETIME created_at
    }
    PRODUCT_IMAGES {
        INTEGER id PK
        INTEGER product_id FK
        INTEGER pack_image_id FK
        TEXT image_role "THUMBNAIL | GALLERY"
        INTEGER sort_order
        TEXT published_filename
    }
    PRODUCT_PUBLICATIONS {
        INTEGER id PK
        INTEGER product_id FK
        TEXT locale
        TEXT status "PENDING | PUBLISHED | FAILED"
        TEXT cms_product_id
        TEXT cms_url
        TEXT failed_step
        TEXT last_error
        DATETIME published_at
    }
    PROMPT_TEMPLATES {
        INTEGER id PK
        INTEGER group_no "1-4"
        INTEGER variant_no
        TEXT title
        TEXT body
        BOOLEAN is_active "Nhóm 1-3: đang dùng. Nhóm 4: đang bật"
        BOOLEAN is_system
        TEXT output_target "Nhóm 4"
        TEXT run_mode "Nhóm 4"
        DATETIME updated_at
    }
    APP_SETTINGS {
        INTEGER id PK "Luôn bằng 1"
        INTEGER keyword_count
        INTEGER short_desc_limit
        INTEGER review_timer_seconds
        TEXT on_timeout
        BOOLEAN translate_enabled
        TEXT llm_provider
        TEXT llm_model
        TEXT llm_base_url
        TEXT unrar_path
    }
    ONBOARDING_LOGS {
        INTEGER id PK
        INTEGER product_id FK
        INTEGER prompt_template_id FK "NULL nếu không dùng AI"
        TEXT locale
        TEXT stage
        TEXT action
        TEXT status
        TEXT message
        DATETIME created_at
    }
    HELP_NOTES {
        INTEGER id PK
        TEXT title
        TEXT body
        INTEGER sort_order
    }
    HELP_VIDEOS {
        INTEGER id PK
        TEXT title
        TEXT url
        INTEGER sort_order
    }
```

---

## 3. Máy Trạng thái Onboarding (State Machine)

Có thêm trạng thái **`REVIEWED`** (nhân sự đã duyệt nội dung ở màn Review). Mỗi bước lưu ngay vào SQLite nên có thể thử lại từng phần.

```mermaid
flowchart TD
    PENDING([PENDING: Mới thêm URL/Model]) -->|Giai đoạn 1: Cào web / Cắt PDF| RAW_EXTRACTED[RAW_EXTRACTED: Đã lấy dữ liệu thô]
    RAW_EXTRACTED -->|Gọi LLM bằng prompt nhóm 1, 2, 3| EVAL_AI{Xử lý AI}
    EVAL_AI -->|Thành công| AI_GENERATED[AI_GENERATED: Đã sinh tên, nội dung, thuộc tính, danh mục]
    EVAL_AI -->|Lỗi API / quá tải / sai key| AI_FAIL[AI_FAIL: Lỗi AI]
    AI_FAIL -->|Thử lại AI, không cần cào lại| RAW_EXTRACTED

    AI_GENERATED -->|Review: Save / Next hoặc hết giờ đã xác nhận tên| REVIEWED[REVIEWED: Đã duyệt]
    REVIEWED -->|Gắn ảnh: dải ảnh khớp đủ gói đang dùng| IMAGE_SYNCED[IMAGE_SYNCED: Đã gắn ảnh]
    REVIEWED -.->|Thiếu ảnh: chặn, mở Thư viện| REVIEWED

    IMAGE_SYNCED -->|Publish: bản VI rồi bản EN| EVAL_CMS{Đăng CMS}
    EVAL_CMS -->|Cả hai bản thành công| PUBLISHED([PUBLISHED: Đã đăng])
    EVAL_CMS -->|Lỗi đăng nhập / selector / mạng| CMS_FAIL[CMS_FAIL: Lỗi CMS]
    CMS_FAIL -->|Thử lại CMS, chỉ chạy bản còn lỗi| IMAGE_SYNCED
```

| Trạng thái | Ý nghĩa | Chuyển tiếp hợp lệ |
| :--- | :--- | :--- |
| `PENDING` | Mới thêm (URL web, hoặc Model và số trang catalog) | `RAW_EXTRACTED` |
| `RAW_EXTRACTED` | Đã có dữ liệu thô (`raw_text_path`, `raw_pdf_path`) | `AI_GENERATED`, `AI_FAIL` |
| `AI_FAIL` | Lỗi gọi LLM (hết quota, 429/503, JSON hỏng) | `RAW_EXTRACTED` (thử lại) |
| `AI_GENERATED` | Đã có nội dung `vi`, thuộc tính, gợi ý danh mục. Chờ duyệt, nằm trong **hàng đợi Review** | `REVIEWED` |
| `REVIEWED` | Nhân sự đã duyệt. Nếu bật dịch máy thì đã có nội dung `en` | `IMAGE_SYNCED` |
| `IMAGE_SYNCED` | Mọi số ảnh trong `image_pattern` đều có trong gói ảnh đang dùng. Sẵn sàng đăng | `PUBLISHED`, `CMS_FAIL` |
| `CMS_FAIL` | Ít nhất một bản (`vi` hoặc `en`) đăng lỗi | `IMAGE_SYNCED` (thử lại) |
| `PUBLISHED` | Mọi bản cần đăng đã có `product_publications.status = PUBLISHED` | (cuối) |

Quy tắc kèm theo:
* **Sản phẩm chỉ vào `IMAGE_SYNCED` khi `image_pattern` được phủ đủ** bởi `pack_images.original_index` của gói áp dụng. Thiếu số nào thì giữ `REVIEWED` và báo "thiếu ảnh x".
* **Đăng theo thứ tự `vi` rồi `en`.** Nếu `vi` thành công mà `en` lỗi thì `product_publications(vi) = PUBLISHED`, `product_publications(en) = FAILED`, `products.status = CMS_FAIL`. Thử lại chỉ chạy bản `en`, không đăng trùng bản `vi`.
* Nếu `app_settings.translate_enabled = 0`, hoặc danh mục của sản phẩm thiếu `cms_label_en`, thì chỉ đăng bản `vi` và `PUBLISHED` chỉ cần bản `vi` (`product_publications(en)` giữ `PENDING` kèm ghi chú).
* Sản phẩm có danh mục **chưa ghép CMS** (không có `cms_label_vi`) không được đưa vào luồng đăng.
* Khi nội dung `vi` được sửa lại sau khi đã dịch, `product_contents(en).source_hash` không còn khớp. UI báo "bản English cũ hơn bản Việt" và cho dịch lại.

---

## 4. Chi tiết Bảng Schema (Data Dictionary)

### 4.0. Bảng theo giai đoạn
Khuyến nghị **tạo toàn bộ schema ngay từ MVP** (tạo bảng chưa dùng gần như không tốn gì và tránh phải viết migration sớm), nhưng code chỉ đọc/ghi các bảng của giai đoạn đang làm. Giai đoạn xem `docs/SYSTEM_ARCHITECTURE.md` mục 5.

| Bảng | Giai đoạn bắt đầu dùng | Ghi chú |
| :--- | :--- | :--- |
| `brands`, `products`, `product_sources` | **MVP** | |
| `catalogs` | **MVP** | |
| `image_packs`, `pack_images`, `product_images` | **MVP** | Chỉ gói `.zip` |
| `product_contents` | **MVP** (chỉ `locale = 'vi'`) | Dòng `en` từ giai đoạn 2 |
| `product_publications` | **MVP** (chỉ `vi`) | Dòng `en` từ giai đoạn 2 |
| `prompt_templates` | **MVP** (chỉ 3 prompt hệ thống 1.1, 2.1, 3.1 được seed, chưa có UI) | Biến thể và nhóm 4 từ giai đoạn 3 |
| `app_settings`, `onboarding_logs` | **MVP** | `llm_provider` chỉ `gemini` ở MVP |
| `categories` (+ `products.category_id`), `product_attributes` | 2 | |
| `product_extra_contents`, `help_notes`, `help_videos` | 3 | |

### 4.1. `brands` (Thương hiệu)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK AUTOINCREMENT | |
| `code` | TEXT | NOT NULL UNIQUE | Mã không dấu, dùng cho thư mục (vd `suzumo`) |
| `name` | TEXT | NOT NULL | Tên hiển thị. Cũng là giá trị cho biến `{brand_name}` trong prompt |
| `created_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

> Cột `catalog_pdf_path` của bản 1.x **đã bỏ**: một thương hiệu có nhiều catalog, xem `catalogs`.

### 4.2. `catalogs` (Catalog PDF của thương hiệu)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `brand_id` | INTEGER | NOT NULL FK `brands(id)` ON DELETE CASCADE | |
| `title` | TEXT | NOT NULL | Tên hiển thị (mặc định lấy từ tên file) |
| `file_path` | TEXT | NOT NULL | `storage/catalogs/{brand_code}/{sha256}.pdf` |
| `sha256` | TEXT | NOT NULL | Chặn nạp trùng nội dung |
| `page_count` | INTEGER | NOT NULL | Đọc bằng `pypdf` khi nạp |
| `is_default` | BOOLEAN | NOT NULL DEFAULT 0 | Mỗi brand tối đa một catalog mặc định |
| `uploaded_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

Ràng buộc: `UNIQUE(brand_id, sha256)`; chỉ mục duy nhất một dòng `is_default = 1` mỗi brand. **Không xóa được** catalog còn `product_sources` tham chiếu (`ON DELETE RESTRICT` ở khóa ngoại phía `product_sources`).

### 4.3. `image_packs` (Gói ảnh) và `pack_images` (Ảnh trong gói)

`image_packs`:

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `brand_id` | INTEGER | NOT NULL FK `brands(id)` ON DELETE CASCADE | |
| `name` | TEXT | NOT NULL | Vd "Canva đợt 1" |
| `source_file` | TEXT | NULL | Tên file zip/rar đã nạp |
| `is_active` | BOOLEAN | NOT NULL DEFAULT 0 | Gói dùng để kiểm tra dải ảnh. Mỗi brand tối đa một gói đang dùng |
| `created_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

`UNIQUE(brand_id, name)`.

`pack_images`:

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `pack_id` | INTEGER | NOT NULL FK `image_packs(id)` ON DELETE CASCADE | |
| `original_index` | INTEGER | NOT NULL | **Số đầu tiên trong tên file** (Design 5.png → 5) |
| `original_filename` | TEXT | NOT NULL | |
| `file_path` | TEXT | NOT NULL | `storage/pictures/{brand_code}/{pack_id}/{original_index}.{ext}` |
| `sha256` | TEXT | NOT NULL | |

`UNIQUE(pack_id, original_index)`. Chỉ nhận `jpg`, `jpeg`, `png`, `webp`.

### 4.4. `categories` (Danh mục do người dùng tạo)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `name` | TEXT | NOT NULL UNIQUE (không phân biệt hoa thường) | Tên người dùng đặt. **Đây là danh sách duy nhất mà AI được phép chọn** |
| `cms_label_vi` | TEXT | NULL | Nhãn đúng như hiện trong ô chọn danh mục của CMS (bản tiếng Việt) |
| `cms_label_en` | TEXT | NULL | Nhãn tương ứng ở bản `/en/` |
| `created_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

Trạng thái ghép nối (tính, không lưu): **đã ghép** (cả hai nhãn), **thiếu EN** (chỉ có VI: chỉ đăng được bản tiếng Việt), **chưa ghép** (không có nhãn nào: sản phẩm thuộc danh mục này chưa đăng được). Bot chỉ chọn khi ô tìm kiếm của "Thể Loại" trên CMS có đúng một kết quả khớp nhãn; không khớp hoặc trùng nhiều thì báo lỗi bước đó, không đoán. Sản phẩm "Chưa phân loại" (`category_id` NULL) vẫn đăng được, bot bỏ qua bước chọn danh mục và ghi cảnh báo.

### 4.5. `products` (Sản phẩm)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `brand_id` | INTEGER | NOT NULL FK `brands(id)` ON DELETE CASCADE | |
| `category_id` | INTEGER | NULL FK `categories(id)` ON DELETE SET NULL | Gán hàng loạt ở List, hoặc do AI gợi ý rồi người dùng duyệt |
| `image_pack_id` | INTEGER | NULL FK `image_packs(id)` ON DELETE SET NULL | NULL = dùng gói đang dùng của brand. Dự phòng, chưa có ô chọn trên UI |
| `sku_model` | TEXT | NULL | |
| `product_name` | TEXT | NULL | Tên chính thức (VI) đã được người dùng xác nhận |
| `source_type` | TEXT | NOT NULL CHECK IN (`WEB_SCRAPE`, `CATALOG_PDF`) | |
| `image_pattern` | TEXT | NULL | Chuỗi dải ảnh, vd `1-3, 5` |
| `status` | TEXT | NOT NULL DEFAULT `PENDING` CHECK IN (`PENDING`, `RAW_EXTRACTED`, `AI_FAIL`, `AI_GENERATED`, `REVIEWED`, `IMAGE_SYNCED`, `CMS_FAIL`, `PUBLISHED`) | |
| `created_at`, `updated_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

### 4.6. `product_sources` (Nguồn thô)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `product_id` | INTEGER | NOT NULL UNIQUE FK `products(id)` ON DELETE CASCADE | 1-1 |
| `catalog_id` | INTEGER | NULL FK `catalogs(id)` ON DELETE RESTRICT | Catalog dùng để cắt trang. NULL = dùng catalog mặc định của brand |
| `source_url` | TEXT | NULL | URL trang web hãng |
| `catalog_pages` | TEXT | NULL | Dải trang, vd `16-17` hoặc `16, 18-20` |
| `raw_pdf_path` | TEXT | NULL | PDF đã cắt hoặc tải về |
| `raw_text_path` | TEXT | NULL | Text trích từ HTML |

### 4.7. `product_contents` (Nội dung chuẩn SEO theo ngôn ngữ)

Thay bảng 1-1 cũ bằng **mỗi sản phẩm một dòng cho mỗi `locale`**.

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `product_id` | INTEGER | NOT NULL FK `products(id)` ON DELETE CASCADE | |
| `locale` | TEXT | NOT NULL CHECK IN (`vi`, `en`) | |
| `seo_title` | TEXT | NOT NULL | |
| `seo_keywords` | TEXT | NOT NULL | Đúng `app_settings.keyword_count` từ khóa, chữ thường, phân cách bằng dấu phẩy |
| `slug` | TEXT | NOT NULL | Chữ thường, không dấu, gạch ngang |
| `short_desc` | TEXT | NOT NULL | Tối đa `app_settings.short_desc_limit` ký tự, dòng cuối "Xuất xứ ..." |
| `full_content_html` | TEXT | NOT NULL | HTML nội dung và bảng thông số |
| `origin_country` | TEXT | NULL | |
| `source` | TEXT | NOT NULL DEFAULT `AI` CHECK IN (`AI`, `MACHINE_TRANSLATE`, `MANUAL`) | `en` do dịch máy mang `MACHINE_TRANSLATE`; người dùng sửa tay thì thành `MANUAL` |
| `source_hash` | TEXT | NULL | Chỉ dùng cho `en`: băm của nội dung `vi` tại thời điểm dịch, để phát hiện bản dịch cũ |
| `generated_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |
| `reviewed_at` | DATETIME | NULL | Thời điểm người dùng duyệt |

`UNIQUE(product_id, locale)`. Dịch máy chỉ dịch **phần chữ**; thẻ HTML, số liệu, đơn vị và mã hiệu giữ nguyên.

### 4.8. `product_attributes` (Thuộc tính sản phẩm)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `product_id` | INTEGER | NOT NULL FK `products(id)` ON DELETE CASCADE | |
| `locale` | TEXT | NOT NULL CHECK IN (`vi`, `en`) | |
| `name` | TEXT | NOT NULL | Vd "Màu sắc", "Công suất" |
| `value` | TEXT | NOT NULL | Vd "Inox", "1500 W" |
| `sort_order` | INTEGER | NOT NULL DEFAULT 1 | |
| `source` | TEXT | NOT NULL DEFAULT `AI` CHECK IN (`AI`, `MACHINE_TRANSLATE`, `MANUAL`) | |

### 4.9. `product_extra_contents` (Nội dung khác, nhóm prompt 4)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `product_id` | INTEGER | NOT NULL FK `products(id)` ON DELETE CASCADE | |
| `prompt_id` | INTEGER | NOT NULL FK `prompt_templates(id)` ON DELETE CASCADE | Mỗi loại nội dung khác là một prompt nhóm 4 |
| `locale` | TEXT | NOT NULL CHECK IN (`vi`, `en`) | |
| `content` | TEXT | NOT NULL | |
| `created_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

`UNIQUE(product_id, prompt_id, locale)`.

### 4.10. `product_images` (Ảnh đã gắn cho sản phẩm)

Mỗi dòng là một ảnh trong gói được **gắp theo `image_pattern`**. Không sao chép file ảnh.

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `product_id` | INTEGER | NOT NULL FK `products(id)` ON DELETE CASCADE | |
| `pack_image_id` | INTEGER | NOT NULL FK `pack_images(id)` ON DELETE RESTRICT | |
| `image_role` | TEXT | NOT NULL CHECK IN (`THUMBNAIL`, `GALLERY`) | Số nhỏ nhất là `THUMBNAIL` |
| `sort_order` | INTEGER | NOT NULL DEFAULT 1 | Thứ tự upload lên CMS |
| `published_filename` | TEXT | NULL | Tên file khi upload, vd `Tên SP 1.jpg` |

`UNIQUE(product_id, pack_image_id)`. Gói ảnh có ảnh đã gắn cho sản phẩm `PUBLISHED` thì không cho xóa.

### 4.11. `product_publications` (Kết quả đăng theo ngôn ngữ)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `product_id` | INTEGER | NOT NULL FK `products(id)` ON DELETE CASCADE | |
| `locale` | TEXT | NOT NULL CHECK IN (`vi`, `en`) | |
| `status` | TEXT | NOT NULL DEFAULT `PENDING` CHECK IN (`PENDING`, `PUBLISHED`, `FAILED`) | |
| `cms_product_id` | TEXT | NULL | ID sản phẩm trên CMS |
| `cms_url` | TEXT | NULL | `https://m2mstore.vn/...` hoặc `https://m2mstore.vn/en/...` |
| `failed_step` | TEXT | NULL | Bước trong luồng 9 bước (xem FRD mục Publish) |
| `last_error` | TEXT | NULL | |
| `published_at` | DATETIME | NULL | |

`UNIQUE(product_id, locale)`.

### 4.12. `prompt_templates` (Prompt và các biến thể)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `group_no` | INTEGER | NOT NULL CHECK BETWEEN 1 AND 4 | 1 tên sản phẩm; 2 nội dung đầy đủ; 3 thuộc tính và danh mục; 4 nội dung khác |
| `variant_no` | INTEGER | NOT NULL | Biến thể 1.1, 1.2... (số sau dấu chấm) |
| `title` | TEXT | NOT NULL | |
| `body` | TEXT | NOT NULL | Nội dung prompt, hỗ trợ biến `{product_url}`, `{sku_model}`, `{product_name}`, `{brand_name}`, `{keyword_count}`, `{short_desc_limit}`, `{category_list}` |
| `is_active` | BOOLEAN | NOT NULL DEFAULT 0 | **Nhóm 1-3:** biến thể đang dùng (mỗi nhóm đúng một). **Nhóm 4:** mục đang bật |
| `is_system` | BOOLEAN | NOT NULL DEFAULT 0 | Prompt mặc định (x.1) không xóa được |
| `output_target` | TEXT | NULL CHECK IN (`SHOW_ONLY`, `APPEND_TO_CONTENT`) | Chỉ nhóm 4: kết quả chỉ để xem, hay nối vào nội dung đăng |
| `run_mode` | TEXT | NULL CHECK IN (`MANUAL`, `AUTO_WITH_PHASE_1`) | Chỉ nhóm 4: tự chạy cùng Giai đoạn 1 hay bấm Chạy ở tab "Nội dung khác" |
| `updated_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

`UNIQUE(group_no, variant_no)`. Chỉ mục duy nhất từng phần: `CREATE UNIQUE INDEX ... ON prompt_templates(group_no) WHERE is_active = 1 AND group_no <= 3`. Mã hiển thị là `group_no.variant_no`.

### 4.13. `app_settings` (Cấu hình, một dòng duy nhất)

| Cột | Kiểu | Mặc định | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | 1 | `CHECK (id = 1)` |
| `keyword_count` | INTEGER | 10 | Số từ khóa SEO, 1 đến 30 |
| `short_desc_limit` | INTEGER | 480 | Giới hạn ký tự mô tả ngắn, 100 đến 2000 |
| `review_timer_seconds` | INTEGER | 60 | Đồng hồ đối chiếu PDF, 10 đến 600 |
| `on_timeout` | TEXT | `AUTO_NEXT_IF_NAME_CONFIRMED` | Hoặc `WAIT` |
| `translate_enabled` | BOOLEAN | 1 | Bật dịch máy sang tiếng Anh |
| `llm_provider` | TEXT | `gemini` | `gemini`, `openai`, `anthropic`, `openai_compatible` |
| `llm_model` | TEXT | `gemini-2.5-flash` | |
| `llm_base_url` | TEXT | NULL | Chỉ dùng cho `openai_compatible` |
| `unrar_path` | TEXT | NULL | Đường dẫn `UnRAR.exe`/WinRAR, NULL = tự tìm |

API Key LLM (`LLM_API_KEY`), API Key dịch máy (`GOOGLE_TRANSLATE_API_KEY`), `CMS_EMAIL`, `CMS_PASSWORD` **ở `.env`**.

### 4.14. `onboarding_logs` (Nhật ký)

| Cột | Kiểu | Ràng buộc | Mô tả |
| :--- | :--- | :--- | :--- |
| `id` | INTEGER | PK | |
| `product_id` | INTEGER | NOT NULL FK `products(id)` ON DELETE CASCADE | |
| `prompt_template_id` | INTEGER | NULL FK `prompt_templates(id)` ON DELETE SET NULL | Prompt đã dùng cho lần gọi AI này |
| `locale` | TEXT | NULL | Với log đăng CMS |
| `stage` | TEXT | NOT NULL | `PHASE_1_DATA`, `REVIEW`, `MEDIA`, `PHASE_2_CMS` |
| `action` | TEXT | NOT NULL | `SCRAPE`, `PDF_SLICE`, `LLM_CALL`, `TRANSLATE`, `IMAGE_SYNC`, `CMS_PLAYWRIGHT` |
| `status` | TEXT | NOT NULL CHECK IN (`SUCCESS`, `WARNING`, `ERROR`) | |
| `message` | TEXT | NULL | |
| `created_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | |

### 4.15. `help_notes` và `help_videos`

`help_notes(id, title, body, sort_order)` và `help_videos(id, title, url, sort_order)`. Nội dung Help sửa được trong ứng dụng.

---

## 5. Mã SQL Khởi tạo Cơ sở Dữ liệu (SQLite DDL)

```sql
-- Chạy ở MỖI kết nối (đặt trong core/database.py, sự kiện "connect" của SQLAlchemy):
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;     -- giao diện đọc không bị chặn khi tác vụ nền ghi
PRAGMA busy_timeout = 5000;    -- chờ tối đa 5 giây khi DB đang bận thay vì báo lỗi ngay

CREATE TABLE IF NOT EXISTS brands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS catalogs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    file_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    page_count INTEGER NOT NULL,
    is_default BOOLEAN NOT NULL DEFAULT 0,
    uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (brand_id, sha256),
    FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_catalog_default ON catalogs(brand_id) WHERE is_default = 1;

CREATE TABLE IF NOT EXISTS image_packs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    source_file TEXT,
    is_active BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (brand_id, name),
    FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_pack_active ON image_packs(brand_id) WHERE is_active = 1;

CREATE TABLE IF NOT EXISTS pack_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pack_id INTEGER NOT NULL,
    original_index INTEGER NOT NULL,
    original_filename TEXT NOT NULL,
    file_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    UNIQUE (pack_id, original_index),
    FOREIGN KEY (pack_id) REFERENCES image_packs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    cms_label_vi TEXT,
    cms_label_en TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_id INTEGER NOT NULL,
    category_id INTEGER,
    image_pack_id INTEGER,
    sku_model TEXT,
    product_name TEXT,
    source_type TEXT NOT NULL CHECK (source_type IN ('WEB_SCRAPE', 'CATALOG_PDF')),
    image_pattern TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING','RAW_EXTRACTED','AI_FAIL','AI_GENERATED',
                          'REVIEWED','IMAGE_SYNCED','CMS_FAIL','PUBLISHED')),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    FOREIGN KEY (image_pack_id) REFERENCES image_packs(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS product_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL UNIQUE,
    catalog_id INTEGER,
    source_url TEXT,
    catalog_pages TEXT,
    raw_pdf_path TEXT,
    raw_text_path TEXT,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (catalog_id) REFERENCES catalogs(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS prompt_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_no INTEGER NOT NULL CHECK (group_no BETWEEN 1 AND 4),
    variant_no INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT 0,
    is_system BOOLEAN NOT NULL DEFAULT 0,
    output_target TEXT CHECK (output_target IN ('SHOW_ONLY','APPEND_TO_CONTENT')),
    run_mode TEXT CHECK (run_mode IN ('MANUAL','AUTO_WITH_PHASE_1')),
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (group_no, variant_no)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_prompt_active
    ON prompt_templates(group_no) WHERE is_active = 1 AND group_no <= 3;

CREATE TABLE IF NOT EXISTS product_contents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    locale TEXT NOT NULL CHECK (locale IN ('vi','en')),
    seo_title TEXT NOT NULL,
    seo_keywords TEXT NOT NULL,
    slug TEXT NOT NULL,
    short_desc TEXT NOT NULL,
    full_content_html TEXT NOT NULL,
    origin_country TEXT,
    source TEXT NOT NULL DEFAULT 'AI' CHECK (source IN ('AI','MACHINE_TRANSLATE','MANUAL')),
    source_hash TEXT,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at DATETIME,
    UNIQUE (product_id, locale),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS product_attributes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    locale TEXT NOT NULL CHECK (locale IN ('vi','en')),
    name TEXT NOT NULL,
    value TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 1,
    source TEXT NOT NULL DEFAULT 'AI' CHECK (source IN ('AI','MACHINE_TRANSLATE','MANUAL')),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS product_extra_contents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    prompt_id INTEGER NOT NULL,
    locale TEXT NOT NULL CHECK (locale IN ('vi','en')),
    content TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (product_id, prompt_id, locale),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (prompt_id) REFERENCES prompt_templates(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS product_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    pack_image_id INTEGER NOT NULL,
    image_role TEXT NOT NULL CHECK (image_role IN ('THUMBNAIL','GALLERY')),
    sort_order INTEGER NOT NULL DEFAULT 1,
    published_filename TEXT,
    UNIQUE (product_id, pack_image_id),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (pack_image_id) REFERENCES pack_images(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS product_publications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    locale TEXT NOT NULL CHECK (locale IN ('vi','en')),
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','PUBLISHED','FAILED')),
    cms_product_id TEXT,
    cms_url TEXT,
    failed_step TEXT,
    last_error TEXT,
    published_at DATETIME,
    UNIQUE (product_id, locale),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS app_settings (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    keyword_count INTEGER NOT NULL DEFAULT 10,
    short_desc_limit INTEGER NOT NULL DEFAULT 480,
    review_timer_seconds INTEGER NOT NULL DEFAULT 60,
    on_timeout TEXT NOT NULL DEFAULT 'AUTO_NEXT_IF_NAME_CONFIRMED'
        CHECK (on_timeout IN ('AUTO_NEXT_IF_NAME_CONFIRMED','WAIT')),
    translate_enabled BOOLEAN NOT NULL DEFAULT 1,
    llm_provider TEXT NOT NULL DEFAULT 'gemini'
        CHECK (llm_provider IN ('gemini','openai','anthropic','openai_compatible')),
    llm_model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',
    llm_base_url TEXT,
    unrar_path TEXT
);
INSERT OR IGNORE INTO app_settings (id) VALUES (1);

CREATE TABLE IF NOT EXISTS onboarding_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    prompt_template_id INTEGER,
    locale TEXT,
    stage TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('SUCCESS','WARNING','ERROR')),
    message TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (prompt_template_id) REFERENCES prompt_templates(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS help_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS help_videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_products_brand_status ON products(brand_id, status);
CREATE INDEX IF NOT EXISTS idx_products_sku_model ON products(sku_model);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_pack_images_pack ON pack_images(pack_id, original_index);
CREATE INDEX IF NOT EXISTS idx_product_images_product ON product_images(product_id, image_role);
CREATE INDEX IF NOT EXISTS idx_attributes_product ON product_attributes(product_id, locale, sort_order);
CREATE INDEX IF NOT EXISTS idx_onboarding_logs_product ON onboarding_logs(product_id);
```

Dữ liệu khởi tạo (seed) bắt buộc: prompt hệ thống `1.1`, `2.1`, `3.1` (`is_system = 1`, `is_active = 1`), lấy nội dung từ `module2_gemini.py` và **thay tên thương hiệu cố định bằng `{brand_name}`**, thay "dưới 400 ký tự" bằng `{short_desc_limit}`.

---

## 6. Khai báo Mô hình Dữ liệu Bằng SQLModel (Python)

```python
from typing import Optional, List
from datetime import datetime
from enum import Enum
from sqlmodel import SQLModel, Field, Relationship


class SourceType(str, Enum):
    WEB_SCRAPE = "WEB_SCRAPE"
    CATALOG_PDF = "CATALOG_PDF"


class ProductStatus(str, Enum):
    PENDING = "PENDING"
    RAW_EXTRACTED = "RAW_EXTRACTED"
    AI_FAIL = "AI_FAIL"
    AI_GENERATED = "AI_GENERATED"
    REVIEWED = "REVIEWED"
    IMAGE_SYNCED = "IMAGE_SYNCED"
    CMS_FAIL = "CMS_FAIL"
    PUBLISHED = "PUBLISHED"


class Locale(str, Enum):
    VI = "vi"
    EN = "en"


class ContentSource(str, Enum):
    AI = "AI"
    MACHINE_TRANSLATE = "MACHINE_TRANSLATE"
    MANUAL = "MANUAL"


class ImageRole(str, Enum):
    THUMBNAIL = "THUMBNAIL"
    GALLERY = "GALLERY"


class PublicationStatus(str, Enum):
    PENDING = "PENDING"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"


class LogStatus(str, Enum):
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Brand(SQLModel, table=True):
    __tablename__ = "brands"
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True)
    name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    products: List["Product"] = Relationship(back_populates="brand")
    catalogs: List["Catalog"] = Relationship(back_populates="brand")
    image_packs: List["ImagePack"] = Relationship(back_populates="brand")


class Catalog(SQLModel, table=True):
    __tablename__ = "catalogs"
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_id: int = Field(foreign_key="brands.id", index=True)
    title: str
    file_path: str
    sha256: str
    page_count: int
    is_default: bool = False
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)

    brand: Optional[Brand] = Relationship(back_populates="catalogs")


class ImagePack(SQLModel, table=True):
    __tablename__ = "image_packs"
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_id: int = Field(foreign_key="brands.id", index=True)
    name: str
    source_file: Optional[str] = None
    is_active: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    brand: Optional[Brand] = Relationship(back_populates="image_packs")
    images: List["PackImage"] = Relationship(back_populates="pack")


class PackImage(SQLModel, table=True):
    __tablename__ = "pack_images"
    id: Optional[int] = Field(default=None, primary_key=True)
    pack_id: int = Field(foreign_key="image_packs.id", index=True)
    original_index: int
    original_filename: str
    file_path: str
    sha256: str

    pack: Optional[ImagePack] = Relationship(back_populates="images")


class Category(SQLModel, table=True):
    __tablename__ = "categories"
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    cms_label_vi: Optional[str] = None
    cms_label_en: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Product(SQLModel, table=True):
    __tablename__ = "products"
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_id: int = Field(foreign_key="brands.id", index=True)
    category_id: Optional[int] = Field(default=None, foreign_key="categories.id", index=True)
    image_pack_id: Optional[int] = Field(default=None, foreign_key="image_packs.id")
    sku_model: Optional[str] = Field(default=None, index=True)
    product_name: Optional[str] = None
    source_type: SourceType
    image_pattern: Optional[str] = None
    status: ProductStatus = Field(default=ProductStatus.PENDING, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    brand: Optional[Brand] = Relationship(back_populates="products")
    source: Optional["ProductSource"] = Relationship(back_populates="product")
    contents: List["ProductContent"] = Relationship(back_populates="product")
    attributes: List["ProductAttribute"] = Relationship(back_populates="product")
    images: List["ProductImage"] = Relationship(back_populates="product")
    publications: List["ProductPublication"] = Relationship(back_populates="product")
    logs: List["OnboardingLog"] = Relationship(back_populates="product")


class ProductSource(SQLModel, table=True):
    __tablename__ = "product_sources"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id", unique=True)
    catalog_id: Optional[int] = Field(default=None, foreign_key="catalogs.id")
    source_url: Optional[str] = None
    catalog_pages: Optional[str] = None
    raw_pdf_path: Optional[str] = None
    raw_text_path: Optional[str] = None

    product: Optional[Product] = Relationship(back_populates="source")


class ProductContent(SQLModel, table=True):
    __tablename__ = "product_contents"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    locale: Locale
    seo_title: str
    seo_keywords: str
    slug: str
    short_desc: str
    full_content_html: str
    origin_country: Optional[str] = None
    source: ContentSource = ContentSource.AI
    source_hash: Optional[str] = None
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed_at: Optional[datetime] = None

    product: Optional[Product] = Relationship(back_populates="contents")


class ProductAttribute(SQLModel, table=True):
    __tablename__ = "product_attributes"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    locale: Locale
    name: str
    value: str
    sort_order: int = 1
    source: ContentSource = ContentSource.AI

    product: Optional[Product] = Relationship(back_populates="attributes")


class PromptTemplate(SQLModel, table=True):
    __tablename__ = "prompt_templates"
    id: Optional[int] = Field(default=None, primary_key=True)
    group_no: int
    variant_no: int
    title: str
    body: str
    is_active: bool = False
    is_system: bool = False
    output_target: Optional[str] = None
    run_mode: Optional[str] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def code(self) -> str:
        return f"{self.group_no}.{self.variant_no}"


class ProductExtraContent(SQLModel, table=True):
    __tablename__ = "product_extra_contents"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    prompt_id: int = Field(foreign_key="prompt_templates.id")
    locale: Locale
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProductImage(SQLModel, table=True):
    __tablename__ = "product_images"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    pack_image_id: int = Field(foreign_key="pack_images.id")
    image_role: ImageRole
    sort_order: int = 1
    published_filename: Optional[str] = None

    product: Optional[Product] = Relationship(back_populates="images")


class ProductPublication(SQLModel, table=True):
    __tablename__ = "product_publications"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    locale: Locale
    status: PublicationStatus = PublicationStatus.PENDING
    cms_product_id: Optional[str] = None
    cms_url: Optional[str] = None
    failed_step: Optional[str] = None
    last_error: Optional[str] = None
    published_at: Optional[datetime] = None

    product: Optional[Product] = Relationship(back_populates="publications")


class AppSettings(SQLModel, table=True):
    __tablename__ = "app_settings"
    id: int = Field(default=1, primary_key=True)
    keyword_count: int = 10
    short_desc_limit: int = 480
    review_timer_seconds: int = 60
    on_timeout: str = "AUTO_NEXT_IF_NAME_CONFIRMED"
    translate_enabled: bool = True
    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.5-flash"
    llm_base_url: Optional[str] = None
    unrar_path: Optional[str] = None


class OnboardingLog(SQLModel, table=True):
    __tablename__ = "onboarding_logs"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    prompt_template_id: Optional[int] = Field(default=None, foreign_key="prompt_templates.id")
    locale: Optional[Locale] = None
    stage: str
    action: str
    status: LogStatus
    message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

    product: Optional[Product] = Relationship(back_populates="logs")


class HelpNote(SQLModel, table=True):
    __tablename__ = "help_notes"
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    body: str
    sort_order: int = 1


class HelpVideo(SQLModel, table=True):
    __tablename__ = "help_videos"
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    url: str
    sort_order: int = 1
```

---

## 7. Bảng Ánh Xạ Toàn Diện (Hệ Thống Cũ → SQLite)

| Thành phần cũ (Excel / Folder / File) | Trường CSDL mới | Ý nghĩa chuyển đổi |
| :--- | :--- | :--- |
| File Excel `{brand}_danh_sach_san_pham.xlsx` hoặc `{brand}_catalog.xlsx` | `brands.name`, `brands.code` | Mọi thương hiệu gom về một bảng. |
| File catalog PDF `tempdata/{brand}.pdf` | `catalogs` (nhiều file mỗi brand, có `sha256`, `page_count`) | Quản lý nhiều catalog, chặn nạp trùng, chặn xóa khi còn sản phẩm dùng. |
| Dòng sản phẩm trong Excel | `products` | Mỗi dòng một bản ghi. |
| Cột `Đường dẫn` | `product_sources.source_url` | |
| Cột `Model` | `products.sku_model` | |
| Cột `Số trang` (vd `16-17`) | `product_sources.catalog_pages` (+ `catalog_id`) | |
| Cột `Sản phẩm` | `products.product_name` | Tên VI đã xác nhận. |
| Cột `Hình ảnh` (vd `1-3, 5`) | `products.image_pattern` → `product_images` (qua `pack_images`) | Không đổi tên hay chép file; chỉ tham chiếu ảnh trong gói. |
| Thư mục `picture/{brand}/` (ảnh Canva) | `image_packs` + `pack_images` + `storage/pictures/` | Nhiều gói mỗi brand, có kiểm tra thiếu ảnh. |
| Cột `Trạng thái` / file `posted.txt` | `products.status`, `product_publications` | Có `REVIEWED`; trạng thái đăng theo từng ngôn ngữ. |
| File `data.json` | `product_contents` (một dòng mỗi `locale`) | Thêm bản `en`. |
| (mới) Thuộc tính, danh mục | `product_attributes`, `categories`, `products.category_id` | |
| (mới) Prompt cố định trong `module2_gemini.py` | `prompt_templates` | Nhiều biến thể, chọn trong Review, quản lý trong Settings. |
| (mới) Tham số cứng (10 từ khóa, 480 ký tự, 60 giây) | `app_settings` | |
| `.env` (`GEMINI_API_KEY`, `CMS_*`) | `.env` (`LLM_API_KEY`, `CMS_EMAIL`, `CMS_PASSWORD`) | Không đổi nơi lưu, đổi tên biến key để không gắn riêng một nhà cung cấp. |
| Ghi đè file Excel | Transaction SQLite | Hết lỗi `PermissionError`. |

Migration: script đọc từng file Excel, tạo `brands`, `products`, `product_sources`; gán `catalog_id` về catalog mặc định mới tạo từ file `tempdata/{brand}.pdf`; ảnh trong `picture/{brand}/` thành một gói "Nhập từ thư mục cũ" (đặt `is_active = 1`); nội dung `data.json` thành `product_contents(locale = 'vi', source = 'AI')`; trạng thái `posted.txt` thành `PUBLISHED` kèm `product_publications(vi)`.

---

## 8. Định Hướng Triển Khai

1. **Bảo mật:** API Key và mật khẩu CMS chỉ ở `.env`. Settings ghi file `.env` an toàn, hiển thị che bằng dấu `*` sau khi lưu.
2. **Bất đồng bộ:** Playwright, LLM, cào web, giải nén chạy qua `nicegui.run.io_bound(...)` hoặc `asyncio.to_thread(...)`. Đăng CMS đi qua hàng đợi, một trình duyệt tại một thời điểm.
2a. **WAL và session:** mọi kết nối bật `journal_mode=WAL`, `busy_timeout=5000`, `foreign_keys=ON`; mỗi tác vụ nền dùng session riêng, transaction ngắn. Sao lưu hằng ngày bằng SQLite backup API (an toàn khi đang ở chế độ WAL) vào `storage/backups/`, giữ 14 bản.
3. **Giải nén ảnh:** `zipfile` (có sẵn) và `rarfile` (cần `UnRAR.exe` hoặc WinRAR). Chống zip-slip (chuẩn hóa đường dẫn, bỏ `..` và đường dẫn tuyệt đối), giới hạn tổng dung lượng và số file, bỏ `__MACOSX` và `Thumbs.db`. Luôn qua bước **xem trước** trước khi ghi vào `pack_images`.
4. **Ghi gói ảnh nguyên tử:** giải nén vào thư mục tạm, chỉ khi người dùng xác nhận mới chuyển vào `storage/pictures/...` và ghi database trong một transaction. Hủy thì xóa thư mục tạm.
5. **AG Grid:** badge theo `status`; cột Image báo "thiếu ảnh x" bằng truy vấn đối chiếu `image_pattern` với `pack_images.original_index` của gói áp dụng; ảnh thu nhỏ lấy từ `/media` (`app.add_static_files('/media', 'storage')`).
6. **LLM đa nhà cung cấp:** một lớp `LLMClient` đọc `llm_provider`, `llm_model`, `llm_base_url`. Gemini nhận thẳng PDF; nhà cung cấp khác không nhận PDF thì tài liệu được đổi sang text bằng `pypdf` (hoặc ảnh trang).

---

## 9. Tóm tắt Thay đổi so với Phiên bản 1.x

| Thay đổi | Lý do |
| :--- | :--- |
| Thêm trạng thái `REVIEWED` | Tách bước người duyệt khỏi bước AI sinh |
| Bỏ `brands.catalog_pdf_path`, thêm `catalogs` | Một brand có nhiều catalog |
| Thêm `image_packs`, `pack_images`; `product_images` trỏ tới `pack_images` | Nhiều gói ảnh, kiểm tra thiếu ảnh, không chép file |
| `product_contents`: thêm `locale`, `source`, `source_hash`, `reviewed_at`; `UNIQUE(product_id, locale)` | Nội dung tiếng Anh là bộ riêng |
| Thêm `product_publications` | Theo dõi đăng từng ngôn ngữ, retry đúng bản lỗi |
| Thêm `categories`, `products.category_id` | Danh mục do người dùng tạo, ghép nhãn CMS VI và EN |
| Thêm `product_attributes` | Thuộc tính theo ngôn ngữ |
| Thêm `prompt_templates`, `product_extra_contents`, `onboarding_logs.prompt_template_id` | Biến thể prompt, nội dung khác, truy vết prompt đã dùng |
| Thêm `app_settings` | Số từ khóa, giới hạn ký tự, đồng hồ, dịch máy, nhà cung cấp LLM |
| Thêm `help_notes`, `help_videos` | Tab Help |

**Câu hỏi còn mở:** sản phẩm có cần chọn gói ảnh riêng không? Hiện thiết kế dùng gói đang dùng của brand (`products.image_pack_id = NULL`); cột đã dự phòng nếu sau này cần.
