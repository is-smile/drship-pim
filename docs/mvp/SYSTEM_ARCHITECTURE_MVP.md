# KIẾN TRÚC HỆ THỐNG GIAI ĐOẠN 1 (MVP)
## Dự án: SmartPost RPA (HoReCa Content Automation)

> **Phiên bản MVP 1.0 (28/11/2026).** Chỉ mô tả những gì cần xây ở **giai đoạn 1: thay Excel bằng SQLite và có giao diện**. Bản đầy đủ: `docs/SYSTEM_ARCHITECTURE.md`.
> Tài liệu đi kèm: `docs/mvp/FRD_MVP.md`, `docs/mvp/UI_SPEC_MVP.md`, `docs/mvp/DATABASE_SCHEMA_MVP.md`.

---

## 1. Mục tiêu và điều kiện hoàn thành

| | |
| :--- | :--- |
| **Mục tiêu** | Thay `main.py` (CLI) và file Excel bằng ứng dụng NiceGUI có database SQLite, giữ nguyên phần lõi đang chạy được (cắt PDF, cào web, Gemini, bot CMS) nhưng tách thành service nhận `product_id`. |
| **Hoàn thành khi** | Đăng được **10 sản phẩm thật** bản tiếng Việt từ đầu đến cuối qua giao diện, không cần mở Excel; unit test ở NFR-10 chạy xanh; dữ liệu cũ đã chuyển sang SQLite. |
| **Thời lượng ước tính** | 3-4 tuần cho một người có AI hỗ trợ (**chưa kiểm chứng**, phụ thuộc độ ổn định CMS). |
| **Không làm** | Bản English, gán danh mục hàng loạt, AI gợi ý danh mục, thuộc tính, Find & Replace, biến thể prompt, `.rar`, nhiều nhà cung cấp LLM (chi tiết `docs/mvp/FRD_MVP.md` mục 0.3). |

### 1.1. Việc phải xong ở Giai đoạn 0 (trước khi code)
1. Đổi mật khẩu CMS.
2. Codegen luồng đăng bản VI trên một sản phẩm thử, có bước **tìm sản phẩm theo tên và mở để cập nhật** và bước **chọn "Thể Loại"**; ghi lại selector. Chép danh sách nhãn "Thể Loại" hiện có trên CMS.
3. Hỏi quản trị m2mstore CMS có API hoặc import CSV/Excel không.
4. Đo thời gian làm tay 5 sản phẩm để làm mốc.
5. Đổi tên cột các file Excel cũ sang Link, Page, Model, Image, Product, Danh mục; xác nhận thư mục ảnh cũ để viết script chuyển dữ liệu.

---

## 2. Tính năng trong MVP

| Mã | Tính năng | Phạm vi MVP | FRD |
| :--- | :--- | :--- | :--- |
| F-1.1 | Cào dữ liệu từ web hãng | Giữ hành vi `module1_scraper.py` | LIST-05 |
| F-1.2 | Cắt trang từ catalog PDF | Từ catalog mặc định của brand | LIST-05 |
| F-1.3 | Nhập hàng loạt | Import Excel (chỉ tên cột mới), thêm dòng trên bảng | LIST-02 |
| F-1.4 | Thư viện catalog PDF | Nạp, chặn trùng, đặt mặc định, xóa có chặn, mở PDF (không ảnh thu nhỏ trang) | LIB-01..03 |
| F-2.1 | Đề xuất tên | Prompt 1.1, Gemini | LIST-05, REV-02 |
| F-2.2..2.4 | Từ khóa, mô tả ngắn, bảng HTML | Prompt 2.1, đầu ra JSON, kiểm tra tự động, gọi lại 1 lần | LIST-05, REV-03 |
| F-3.1 | Nạp gói ảnh | **Chỉ `.zip`**, có xem trước | LIB-04..06 |
| F-3.2..3.4 | Dải ảnh, thiếu ảnh, Thumbnail/Gallery | Đủ | LIST-06, 07 |
| F-4.1, 4.2, 4.4..4.6 | Đăng bản VI | 6 bước, tìm theo tên (hoặc mở theo cms_url) trước khi tạo | PUB-02 |
| F-4.3 | Danh mục trên CMS | Chỉ nhãn VI, chọn khi khớp đúng một kết quả; chưa thuộc tính | CAT-02 |
| F-5.7 | Quản lý danh mục | Tạo, đổi tên, xóa (tên = nhãn CMS); gán từng dòng ở List | CAT-01, LIST-01 |
| F-4.8 | Quản lý trạng thái đăng | Chỉ VI | PUB-01, 04, 05 |
| F-5.1, 5.2 | Máy trạng thái, thử lại | Đủ | GEN-01, 02 |
| F-5.3 | Bảng AG Grid | Lọc, sửa trực tiếp, chip, nút hành động (không chọn nhiều dòng) | LIST-01 |
| F-5.4, 5.5 | Cấu hình, bảo mật | Gemini + CMS; Cấu hình Review không có dịch | SET-01, 02 |
| F-5.6 | Duyệt có đồng hồ | Chỉ bản VI, không ngăn kéo Prompt | REV-01, 02, 03, 08 |
| F-5.8 | Trợ giúp | Trang tĩnh từ Markdown | HELP-01 |

---

## 3. Công nghệ

| Tầng | Công nghệ | Ghi chú MVP |
| :--- | :--- | :--- |
| Giao diện | **NiceGUI** (bản ổn định mới nhất) + **AG Grid** (`ui.aggrid`) | `ui.dialog`, `ui.timer`, `ui.upload`; ảnh và PDF phục vụ qua `app.add_static_files('/media', 'storage')` |
| Ngôn ngữ | **Python 3.10+** | |
| Dữ liệu | **SQLite 3** (WAL) + **SQLModel** | Toàn bộ schema ở `docs/DATABASE_SCHEMA.md` |
| Đọc Excel | **openpyxl** | Import Excel và script chuyển dữ liệu |
| PDF | **pypdf** | Đọc số trang, cắt trang. (`pypdfium2` để giai đoạn 3) |
| Cào web | **requests**, **beautifulsoup4** | Như code hiện tại |
| AI | **google-genai** | Chỉ Gemini; bọc trong `LLMClient` để giai đoạn 3 thêm nhà cung cấp mà không sửa nơi gọi |
| Giải nén | **zipfile** (có sẵn) | `rarfile` để giai đoạn 3 |
| Bot CMS | **Playwright for Python** (kênh Chrome) | Page Object, chờ có điều kiện, trace khi lỗi |
| Cấu hình | **python-dotenv** | `.env`: `LLM_API_KEY`, `CMS_EMAIL`, `CMS_PASSWORD` |
| Kiểm thử | **pytest** | Unit test NFR-10 |

---

## 4. Kiến trúc

### 4.1. Sơ đồ phân tầng

```mermaid
graph TD
    subgraph UI [Giao diện - NiceGUI]
        List[List + AG Grid]
        Lib[Hộp thoại Thư viện]
        Review[Review bản VI]
        Publish[Publish bản VI]
        Settings[Settings: CMS/API Key, Cấu hình Review]
        Help[Help tĩnh]
    end

    subgraph SVC [Service]
        Queue[task_queue: hàng đợi nền]
        State[state: transition + log]
        Source[source_service: cào web, cắt PDF]
        AI[ai_service: prompt 1.1, 2.1, kiểm tra đầu ra]
        Library[library_service: catalog, gói ảnh]
        Media[media_service: zip an toàn, dải ảnh, gắn ảnh]
        ReviewSvc[review_service: hàng đợi, lưu, hết giờ]
        Publisher[cms_publisher_service]
        Importer[import_service: Excel]
        Category[category_service: danh mục (tên = nhãn CMS)]
    end

    subgraph ENG [Thành phần bên ngoài]
        LLM[LLMClient → Gemini]
        Pages[cms_pages: Page Object]
        Browser[Playwright Chrome]
    end

    subgraph DATA [Dữ liệu]
        DB[(rpa_store.db, WAL)]
        Files[storage/]
        Env[.env]
    end

    List --> Queue
    List --> Importer
    List --> Category
    Importer --> Category
    Publish --> Category
    Category --> DB
    Lib --> Library
    Lib --> Media
    List --> Media
    Review --> ReviewSvc
    Publish --> Queue
    Settings --> Env
    Settings --> DB

    Queue --> Source
    Queue --> AI
    Queue --> Publisher
    Source --> State
    AI --> State
    ReviewSvc --> State
    Media --> State
    Publisher --> State
    ReviewSvc --> AI

    AI --> LLM
    Publisher --> Pages --> Browser
    LLM --> Env
    Publisher --> Env

    State --> DB
    Library --> DB
    Library --> Files
    Media --> Files
    Source --> Files
    Publisher --> Files
```

### 4.2. Luồng một sản phẩm

```mermaid
sequenceDiagram
    autonumber
    actor U as Người dùng
    participant UI as NiceGUI
    participant Q as task_queue
    participant DB as SQLite
    participant G as Gemini
    participant PW as Playwright
    participant CMS as m2mstore.vn

    U->>UI: Thư viện: nạp catalog, nạp gói .zip (xem trước → xác nhận)
    UI->>DB: catalogs, image_packs, pack_images
    U->>UI: Danh mục: tạo danh mục, gõ đúng chữ như ô Thể Loại trên CMS
    UI->>DB: categories
    U->>UI: List: thêm dòng hoặc Import Excel, chọn danh mục
    UI->>DB: products, product_sources (PENDING), category_id
    U->>UI: Chạy GĐ1
    UI->>Q: job SOURCE(product_id)
    Q->>DB: RAW_EXTRACTED (raw_pdf_path / raw_text_path)
    U->>UI: Chạy AI
    UI->>Q: job AI(product_id)
    Q->>G: Prompt 1.1 (tên)
    Q->>G: Prompt 2.1 (JSON nội dung)
    Q->>Q: Kiểm tra đầu ra, gọi lại 1 lần nếu trượt
    Q->>DB: product_contents(vi), AI_GENERATED
    U->>UI: Review: xác nhận tên → sửa → Save / Next
    UI->>DB: REVIEWED
    U->>UI: Gắn ảnh
    UI->>DB: product_images, IMAGE_SYNCED (hoặc báo thiếu ảnh)
    U->>UI: Publish: Đăng
    UI->>Q: job PUBLISH(product_id) (hàng đợi riêng, 1 trình duyệt)
    Q->>PW: LOGIN_FIND
    PW->>CMS: Đăng nhập, mở theo cms_url hoặc tìm theo tên
    alt Đã có trên CMS
        Q->>DB: cms_product_id
    end
    PW->>CMS: FILL_BASIC
    alt Có danh mục
        PW->>CMS: CATEGORY: gõ nhãn vào "Thể Loại", chọn khi khớp đúng một
    else Chưa phân loại
        Q->>DB: log WARNING, bỏ qua bước
    end
    PW->>CMS: FILL_CONTENT, UPLOAD_IMAGES, SAVE_VI
    Q->>DB: cms_url, PUBLISHED
```

### 4.3. Hàng đợi tác vụ nền (`services/task_queue.py`)
* Hai làn:
  * **Làn chung** cho `SOURCE` và `AI`: tối đa 2 tác vụ song song.
  * **Làn CMS** cho `PUBLISH`: **đúng 1 tác vụ tại một thời điểm**, một trình duyệt Chrome dùng lại cho cả hàng đợi, đóng khi hàng đợi rỗng.
* Mỗi job là `(kind, product_id)`; không nhận job trùng cho cùng sản phẩm đang chờ hoặc đang chạy.
* Job chạy trong luồng nền (`nicegui.run.io_bound` hoặc `asyncio.to_thread`); kết quả đẩy về UI qua sự kiện để cập nhật chip, nút, toast, panel chạy.
* "Dừng" ở Publish đặt cờ; bot kiểm tra cờ **giữa các bước**, không cắt ngang một bước.
* Hàng đợi chỉ nằm trong bộ nhớ: tắt ứng dụng thì mất; trạng thái sản phẩm trong database vẫn đúng nên người dùng bấm lại.

### 4.4. Bot CMS (`services/cms_pages.py`, `services/cms_publisher_service.py`)
* **Page Object `cms_pages.py`:** mọi selector và thao tác mức thấp (ô `title`, `meta_keyword`, `slug`, ô chọn "Thể Loại" và ô tìm kiếm của nó, iFrame CKEditor, nút "Mã HTML", `#lfm_thumbnail`, `#lfm_gallery`, nút lưu, ô tìm kiếm sản phẩm).
* **Chọn danh mục:** `select_category(label)` gõ nhãn, đọc danh sách kết quả, so khớp nguyên văn (bỏ khoảng trắng thừa, không phân biệt hoa thường); đúng một kết quả thì chọn, ngược lại ném lỗi kèm số kết quả. Hàm so khớp tách riêng để unit test không cần trình duyệt. CMS đổi giao diện thì chỉ sửa file này. Selector lấy từ `module4_cms.py` và codegen Giai đoạn 0.
* **Chờ có điều kiện:** thay toàn bộ `wait_for_timeout(...)` của `module4_cms.py` bằng `expect(locator).to_be_visible()`, `page.wait_for_response(...)` cho upload và lưu; tối đa 30 giây mỗi bước.
* **`cms_publisher_service.py`:** chạy 6 bước (`LOGIN_FIND`, `FILL_BASIC`, `CATEGORY`, `FILL_CONTENT`, `UPLOAD_IMAGES`, `SAVE_VI`), ghi log từng bước, ghi `cms_product_id`/`cms_url` ngay khi có. Khóa bước dạng chữ (đã chốt).
* **Khi lỗi:** bắt ngoại lệ ở từng bước, chụp màn hình và lưu Playwright trace (`context.tracing` bật cho mỗi sản phẩm, chỉ giữ file khi lỗi) vào `storage/errors/{product_id}/{thời điểm}/`; đặt `CMS_FAIL`.
* **Phiên đăng nhập:** dùng lại trong cùng một lần chạy hàng đợi; không lưu cookie ra đĩa ở MVP.
* **Không né** captcha hay kiểm tra người dùng; gặp thì báo lỗi bước.

### 4.5. AI (`services/llm_client.py`, `services/ai_service.py`)
* `LLMClient.generate(prompt, file_path=None, text=None, json_schema=None)`; MVP chỉ có lớp Gemini. Upload PDF lên Gemini như `_upload_and_retry_gemini` hiện có.
* Thử lại khi 429/503/hết thời gian: tối đa 3 lần, chờ 2, 4, 8 giây; mỗi lần chờ tối đa 60 giây.
* `ai_service.run(product_id)`: đọc prompt 1.1 và 2.1 từ `prompt_templates`, điền biến, gọi, kiểm tra (số từ khóa, độ dài, tên brand, JSON đủ khóa), gọi lại một lần kèm lý do nếu trượt, ghi kết quả và log có `prompt_template_id`.
* Review gọi lại `ai_service.regenerate_content(product_id, name)` khi người dùng đổi tên và chọn "Sinh lại".

---

## 5. Chuyển từ code cũ

| File hiện tại | Đi đâu | Việc cần làm |
| :--- | :--- | :--- |
| `module1_catalog_pdf.py`: `parse_page_ranges`, `extract_pdf_pages` | `services/source_service.py` | Giữ logic; nhận `product_id`, đọc catalog mặc định từ database, ghi `raw_pdf_path` |
| `module1_catalog_pdf.py`: hai prompt catalog | Seed `prompt_templates` 1.1, 2.1 | Gộp với prompt web, thay giá trị cứng bằng biến |
| `module1_scraper.py` | `services/source_service.py` | Giữ logic; ghi vào `storage/raw_extracts/{product_id}/` |
| `module2_gemini.py`: `_upload_and_retry_gemini` | `services/llm_client.py` | Thêm backoff, thời gian chờ, JSON schema |
| `module2_gemini.py`: hai prompt web | Seed `prompt_templates` 1.1, 2.1 | Như trên. Bỏ kiểm tra chuỗi giá trị mẫu cũ của `GEMINI_API_KEY` |
| `module3_image.py`: `clean_filename`, `extract_number` | `services/media_service.py` | Dùng lại; **bỏ đổi tên file trên đĩa**: chỉ tạo `published_filename` |
| `module4_cms.py` | `services/cms_pages.py` + `services/cms_publisher_service.py` | Tách selector ra Page Object; chờ có điều kiện; thêm tìm theo tên và bước chọn danh mục (mới, theo codegen Giai đoạn 0); trace khi lỗi |
| `main.py` (CLI, đọc/ghi Excel) | `ui/app.py` + `scripts/migrate_from_excel.py` | Giữ `main.py` tới khi MVP đạt điều kiện hoàn thành rồi xóa |

---

## 6. Cấu trúc thư mục MVP

```text
d:\lab\rpa\
├── .env / .env.example
├── requirements.txt
├── docs/
│   ├── FRD.md, UI_SPEC.md, DATABASE_SCHEMA.md, SYSTEM_ARCHITECTURE.md   # bản đầy đủ
│   └── mvp/                                                             # bản giai đoạn 1
├── core/
│   ├── config.py              # đọc .env (LLM_API_KEY, fallback GEMINI_API_KEY) và app_settings
│   ├── database.py            # engine, PRAGMA mỗi kết nối, create_all, seed prompt, sao lưu hằng ngày
│   ├── models.py              # toàn bộ SQLModel (docs/DATABASE_SCHEMA.md mục 6)
│   ├── state.py               # transition() + log
│   └── utils.py               # parse_ranges, extract_number, slugify, clean_filename
├── services/
│   ├── task_queue.py
│   ├── source_service.py      # cào web, cắt PDF
│   ├── llm_client.py
│   ├── ai_service.py
│   ├── library_service.py     # catalog, gói ảnh
│   ├── media_service.py       # zip an toàn, xem trước, gắn ảnh, thiếu ảnh
│   ├── import_service.py      # Import Excel (chỉ tên cột mới)
│   ├── category_service.py    # danh mục (tên = nhãn CMS)
│   ├── review_service.py
│   ├── cms_pages.py
│   └── cms_publisher_service.py
├── ui/
│   ├── app.py                 # điểm chạy, thanh menu, /media
│   ├── components/
│   │   ├── product_grid.py
│   │   ├── library_dialog.py
│   │   ├── category_dialog.py # Quản lý danh mục
│   │   └── run_panel.py       # panel 6 bước + Nhật ký
│   ├── pages/
│   │   ├── list_page.py
│   │   ├── review_page.py
│   │   ├── publish_page.py
│   │   ├── settings_page.py   # 2 tab
│   │   └── help_page.py
│   └── help/*.md
├── scripts/
│   └── migrate_from_excel.py
├── tests/
│   ├── test_utils.py          # dải, số ảnh, slug, tên file
│   ├── test_state.py
│   ├── test_ai_checks.py
│   ├── test_import.py
│   ├── test_category.py       # trùng tên, xóa, so khớp nhãn đúng một kết quả
│   └── test_media_zip.py      # zip-slip, giới hạn, rollback
├── storage/                   # catalogs, raw_extracts, pictures, tmp, errors, backups
├── logs/                      # app.log xoay vòng
└── rpa_store.db
```
`storage/`, `logs/`, `rpa_store.db*`, `.env` đã nằm trong `.gitignore`.

---

## 7. Nguyên tắc thiết kế áp dụng ở MVP

1. **Giao diện không treo.** Mọi tác vụ chậm qua `task_queue`.
2. **Thử lại không lặp công.** Thử lại AI dùng dữ liệu thô có sẵn; thử lại CMS mở lại theo cms_url hoặc tìm theo tên trước khi tạo.
3. **Một nơi đổi trạng thái.** Chỉ `core/state.transition()` được đổi `products.status`.
4. **Bí mật chỉ ở `.env`.** Không vào database, không vào log; giao diện che bằng `*`.
5. **Xem trước trước khi ghi.** Gói ảnh luôn qua thư mục tạm và bước xác nhận; ghi trong một transaction.
6. **Giải nén an toàn.** Chặn `..` và đường dẫn tuyệt đối, giới hạn dung lượng và số file, chỉ nhận ảnh hợp lệ.
7. **Prompt là dữ liệu.** Không còn tên thương hiệu, số từ khóa, số ký tự viết cứng trong code.
8. **SQLite WAL, session ngắn.** Không giữ session khi gọi AI hay Playwright.
9. **Bot CMS bền vững.** Page Object, chờ có điều kiện, trace khi lỗi, một trình duyệt tại một thời điểm.
10. **Mở rộng không phá vỡ.** Schema đầy đủ có sẵn; `LLMClient` là giao diện; khóa bước đăng dạng chữ để giai đoạn 2 chèn bước.

---

## 8. Kế hoạch triển khai trong MVP

Thứ tự theo rủi ro: database trước, bot CMS sớm (rủi ro lớn nhất), rồi giao diện.

| Tuần | Việc | Kết quả kiểm tra được |
| :--- | :--- | :--- |
| 1 | `core/` (models, database WAL, seed, state, utils) + unit test; `scripts/migrate_from_excel.py` chạy trên bản sao dữ liệu | `pytest` xanh; dữ liệu cũ đọc được bằng SQLite |
| 1-2 | `cms_pages.py`, `cms_publisher_service.py` theo codegen Giai đoạn 0 (cả bước `CATEGORY`); chạy bằng lệnh trên một sản phẩm thử | Đăng được, chọn đúng danh mục, thử lại không tạo trùng, lỗi có ảnh và trace |
| 2 | `source_service`, `llm_client`, `ai_service` (JSON, kiểm tra), `task_queue` | Chạy GĐ1 + AI cho 5 sản phẩm bằng lệnh |
| 2-3 | UI List (grid, ô Danh mục, nút hành động, Import Excel), hộp Quản lý danh mục, Publish (panel 6 bước), Settings | Đi hết luồng không qua Review (duyệt tạm bằng database) |
| 3 | UI Review (tên, sinh lại khi đổi tên, đồng hồ, lưu ngay khi sửa, Save / Next) | Duyệt được hàng đợi 10 sản phẩm |
| 3-4 | Thư viện (catalog, zip, xem trước), gắn ảnh, thiếu ảnh; Help tĩnh; sao lưu; log | Nạp gói zip thật từ Canva |
| 4 | Chạy thật 10 sản phẩm, sửa lỗi, so thời gian với mốc Giai đoạn 0 | Đạt điều kiện hoàn thành |

---

## 9. Rủi ro còn lại ở MVP

| Rủi ro | Ảnh hưởng | Cách giảm |
| :--- | :--- | :--- |
| CMS đổi giao diện hoặc chậm | Bot lỗi | Page Object, chờ có điều kiện, trace; thử tay trên sản phẩm nháp sau mỗi lần đổi selector |
| CMS chỉ tìm được theo tên (đã xác nhận) | Đổi tên khi chưa có cms_url có thể tạo trùng | Ghi cms_url ngay sau lần lưu đầu; tìm theo tên khớp hoàn toàn, nhiều kết quả thì báo lỗi |
| Ô "Thể Loại" khác dự kiến (chọn nhiều, tải kết quả chậm, nhãn trùng tên ở nhánh khác nhau) | Chọn sai hoặc lỗi bước `CATEGORY` | Codegen ở Giai đoạn 0; bot chỉ chọn khi khớp đúng một, không đoán; người dùng sửa nhãn ghép cho khác biệt |
| Tên danh mục gõ tay sai chữ so với CMS | Lỗi bước `CATEGORY` | Thông báo lỗi nêu số kết quả tìm thấy; đồng bộ nhãn từ CMS ở giai đoạn 2; sau lỗi, sửa tên danh mục rồi "Thử lại CMS" |
| AI trả nội dung sai số liệu | Đăng thông tin sai | Review bắt buộc có người xác nhận tên; đồng hồ chỉ tự duyệt khi tên đã xác nhận; log `WARNING` để tra lại |
| Dữ liệu Excel cũ không đồng nhất | Chuyển dữ liệu thiếu | Script chạy lại được, có báo cáo dòng bỏ qua; chạy trên bản sao trước |
