# TÀI LIỆU MÔ TẢ TÍNH NĂNG VÀ THIẾT KẾ KIẾN TRÚC HỆ THỐNG
## Dự án: SmartPost Robotic Process Automation (HoReCa Content Automation)

> **Phiên bản 2.0.** Cập nhật theo mockup và prototype đã chốt. Chi tiết nghiệp vụ ở `docs/FRD.md`, giao diện ở `docs/UI_SPEC.md`, dữ liệu ở `docs/DATABASE_SCHEMA.md`.

---

# PHẦN 1: BẢNG MÔ TẢ TÍNH NĂNG HỆ THỐNG (FEATURE SPECIFICATION)

Hệ thống có 6 nhóm tính năng, bao phủ từ thu thập dữ liệu thô, biên tập bằng AI, quản lý thư viện catalog và ảnh, duyệt nội dung, đến đăng tự động lên CMS m2mstore.vn (bản tiếng Việt và bản `/en/`). Cột "Màn hình" chỉ nơi tính năng xuất hiện trên giao diện (menu: **List, Review, Publish, Settings, Help**). Cột "FRD" chỉ mục tương ứng trong `docs/FRD.md`.

| Nhóm | Mã | Tên tính năng | Mô tả chi tiết và tiêu chuẩn nghiệp vụ | Đầu vào | Đầu ra | Màn hình | FRD |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Nguồn dữ liệu** | **F-1.1** | Cào dữ liệu từ web hãng | Tải HTML từ URL nhà sản xuất, bóc văn bản (`raw_text_path`), tự phát hiện và tải catalog PDF đính kèm. | URL | Text thô, PDF tài liệu | List | FRD-LIST-05 |
| | **F-1.2** | Trích xuất trang từ catalog PDF | Phân tích chuỗi trang (`"16-17"`, `"16, 18-20"`), dùng `pypdf` cắt lát đúng các trang của sản phẩm từ **catalog đã chọn**. | Catalog, dải trang, Model | PDF trang đã cắt | List | FRD-LIST-05 |
| | **F-1.3** | Nhập hàng loạt | Nhập danh sách sản phẩm bằng file Excel hoặc nhập thẳng trên bảng. | Excel / dòng trên AG Grid | Bản ghi `PENDING` | List | FRD-LIST-02 |
| | **F-1.4** | Thư viện catalog PDF | Mỗi brand có nhiều catalog: nạp PDF, xem trước trang, đặt mặc định, chặn nạp trùng (`sha256`), chặn xóa khi còn sản phẩm dùng. | File PDF | Bản ghi `catalogs` | List › Thư viện | FRD-LIB-01..03 |
| **2. AI** | **F-2.1** | Đề xuất tên sản phẩm | AI đọc tài liệu và Model, đề xuất tên tiếng Việt chuẩn ngành HoReCa, **không chứa tên thương hiệu** (`{brand_name}`). Prompt nhóm 1. | PDF/text thô | Tên gợi ý | Review | FRD-REV-02 |
| | **F-2.2** | Từ khóa SEO | Sinh đúng `keyword_count` từ khóa chữ thường (mặc định 10). Prompt nhóm 2. | Tài liệu, tên | `seo_keywords` | Review | FRD-REV-03 |
| | **F-2.3** | Mô tả ngắn và xuất xứ | Mô tả không quá `short_desc_limit` ký tự (mặc định 480), mỗi ý một dòng, dòng cuối "Xuất xứ [Quốc gia]". Prompt nhóm 2. | Tài liệu, tên | `short_desc` | Review | FRD-REV-03 |
| | **F-2.4** | Dịch bảng thông số (HTML) | Dịch tiêu đề cột và tên thông số sang tiếng Việt, giữ nguyên số liệu, mã hiệu, đơn vị. Xuất `<table>`. Prompt nhóm 2. | Tài liệu, tên | `full_content_html` | Review | FRD-REV-03 |
| | **F-2.5** | Thuộc tính và danh mục | AI trích thuộc tính (màu sắc, kích thước, công suất...) và **chỉ chọn danh mục trong danh sách người dùng đã tạo**. Prompt nhóm 3. | Tài liệu, `{category_list}` | `product_attributes`, gợi ý danh mục | Review | FRD-REV-04 |
| | **F-2.6** | Bản tiếng Anh bằng dịch máy | Dịch **phần chữ** của nội dung và thuộc tính sang tiếng Anh bằng **Google Cloud Translation API** (`format=html`), giữ thẻ HTML, số liệu, đơn vị. Không dùng LLM, không tốn token AI. Bật tắt ở Settings. | Nội dung `vi` | `product_contents(en)` | Review | FRD-REV-05 |
| | **F-2.7** | Nội dung khác | Các loại nội dung tùy thêm (FAQ, bài viết...), mỗi loại là một prompt nhóm 4 có bật/tắt, nơi lưu kết quả, chế độ chạy. | Prompt nhóm 4 | `product_extra_contents` | Review (tab "Nội dung khác") | FRD-REV-06 |
| | **F-2.8** | Quản lý prompt và biến thể | Nhóm 1-3 có nhiều biến thể (1.1, 1.2...) với đúng một biến thể "Đang dùng". Sửa, nhân bản, xóa, thêm ở Settings; **chọn biến thể và chạy lại** ở ngăn kéo Prompt trong Review. | Prompt | `prompt_templates` | Settings › Prompt, Review | FRD-SET-05, FRD-REV-07 |
| | **F-2.9** | LLM đa nhà cung cấp | Chọn Gemini, OpenAI, Anthropic hoặc tương thích OpenAI (Base URL). Nhà cung cấp không nhận PDF thì dùng text trích bằng `pypdf`. | Cấu hình | Lớp `LLMClient` | Settings | FRD-SET-01 |
| **3. Media** | **F-3.1** | Nạp gói ảnh Canva | Nạp `.zip` / `.rar`, **luôn qua bước xem trước** (số thứ tự nhận ra, trùng số, không có số, sai định dạng, file hệ thống bỏ qua), rồi thêm vào gói có sẵn hoặc tạo gói mới. | Gói nén | `image_packs`, `pack_images` | List › Thư viện | FRD-LIB-04..06 |
| | **F-3.2** | Phân tích dải ảnh | `"1-3, 5"` → `[1, 2, 3, 5]`. Số lấy từ **số đầu tiên trong tên file**. | `image_pattern` | Danh sách số ảnh | List | FRD-LIST-06 |
| | **F-3.3** | Kiểm tra thiếu ảnh | Đối chiếu dải ảnh với gói đang dùng, báo "thiếu ảnh x" ở List, chặn "Gắn ảnh" khi còn thiếu và mở Thư viện. | Dải ảnh, gói | Chip cảnh báo, trạng thái | List | FRD-LIST-06 |
| | **F-3.4** | Thumbnail và Gallery | Số nhỏ nhất là Thumbnail, còn lại là Gallery. Tên file khi đăng theo tên SEO (`Tên_SP 1.jpg`). | Ảnh được gắp | `product_images` | List | FRD-LIST-07 |
| **4. Đăng CMS** | **F-4.1** | Đăng nhập và xử lý pop-up | Chrome thật qua Playwright, đăng nhập `https://m2mstore.vn/admin/login`, tự đóng pop-up native. | Tài khoản `.env` | Phiên đã xác thực | Publish | FRD-PUB-02 |
| | **F-4.2** | Điền form sản phẩm | Điền tên, từ khóa, slug (bản VI). | `product_contents(vi)` | Form đã điền | Publish | FRD-PUB-02 |
| | **F-4.3** | Danh mục và thuộc tính trên CMS | Ô danh mục là ô chọn "Thể Loại" có tìm kiếm: gõ **nhãn đã ghép** của danh mục (VI hoặc EN) và chỉ chọn khi có đúng một kết quả khớp (không đoán). Danh mục chưa ghép thì sản phẩm chưa đăng được; thiếu nhãn EN thì chỉ đăng bản VI. Điền thuộc tính. | `categories.cms_label_*`, thuộc tính | Danh mục, thuộc tính | Publish | FRD-PUB-02, FRD-CAT-02 |
| | **F-4.4** | Dán nội dung HTML | Nhận diện iFrame CKEditor, điền mô tả ngắn, chuyển sang chế độ mã HTML để dán bảng thông số. | `short_desc`, `full_content_html` | Nội dung hiển thị đúng | Publish | FRD-PUB-02 |
| | **F-4.5** | Tải ảnh lên CMS | File Chooser cho ảnh đại diện và album. | Thumbnail, Gallery | Ảnh trên CMS | Publish | FRD-PUB-02 |
| | **F-4.6** | Lưu bản tiếng Việt | Bấm "Lưu thay đổi", kiểm tra phản hồi, ghi `product_publications(vi)`. | Thao tác form | `PUBLISHED` bản VI | Publish | FRD-PUB-02 |
| | **F-4.7** | Đăng bản tiếng Anh | Tìm sản phẩm, đổi ngôn ngữ ("Tiếng Việt" → "Tiếng Anh"), xác nhận hộp thoại rời trang (**đã lưu VI trước**), điền tên, danh mục, nội dung EN, lưu (nút lưu và phản hồi giống bản VI). | `product_contents(en)` | `PUBLISHED` bản EN | Publish | FRD-PUB-03 |
| | **F-4.8** | Quản lý trạng thái trên web | Danh sách sản phẩm với chip VI/EN, link m2mstore.vn và `/en`, lọc theo trạng thái, thử lại đúng bản lỗi. | `product_publications` | Màn hình Publish | Publish | FRD-PUB-04..05 |
| **5. Giám sát, quản trị, UI** | **F-5.1** | Máy trạng thái | `PENDING` → `RAW_EXTRACTED` → `AI_GENERATED` → **`REVIEWED`** → `IMAGE_SYNCED` → `PUBLISHED`, kèm `AI_FAIL`, `CMS_FAIL`. | Tiến trình | Trạng thái | Toàn bộ | FRD-GEN-01 |
| | **F-5.2** | Thử lại độc lập | `AI_FAIL` thử lại AI không cào lại; `CMS_FAIL` thử lại CMS không tốn token và không đăng trùng bản đã thành công. | Lỗi | Retry từng bước | List, Publish | FRD-GEN-02 |
| | **F-5.3** | Bảng AG Grid | Lọc, tìm, sửa trực tiếp (`image_pattern`, `sku_model`, tên), chip trạng thái, chọn nhiều dòng, **gán danh mục hàng loạt**, tìm và thay thế. | SQLite | Bảng điều khiển | List | FRD-LIST-01..04 |
| | **F-5.4** | Cấu hình và bảo mật | API Key, tài khoản CMS lưu trong `.env`, che bằng `*` sau khi lưu; cấu hình LLM không bí mật ở `app_settings`. | Input người dùng | `.env`, `app_settings` | Settings | FRD-SET-01 |
| | **F-5.5** | Cấu hình Review | Số từ khóa, giới hạn ký tự mô tả ngắn, đồng hồ đếm, hành vi khi hết giờ, bật dịch máy. | Input người dùng | `app_settings` | Settings | FRD-SET-02 |
| | **F-5.6** | Duyệt có đồng hồ | Hàng đợi `AI_GENERATED`, đối chiếu PDF, đồng hồ tạm dừng khi bấm Adjust hoặc mở ngăn kéo Prompt, hết giờ tự lưu và sang sản phẩm kế nếu đã xác nhận tên. | Sản phẩm `AI_GENERATED` | `REVIEWED` | Review | FRD-REV-01..08 |
| | **F-5.7** | Quản lý danh mục | Danh mục do người dùng tạo, đổi tên, xóa, ghép với nhãn CMS (VI và EN), đồng bộ danh sách nhãn từ CMS. | Input người dùng | `categories` | List | FRD-CAT-01..03 |
| | **F-5.8** | Trợ giúp | Quy trình, video hướng dẫn, ghi chú kinh nghiệm, sửa được trong ứng dụng. | Nội dung người dùng | `help_notes`, `help_videos` | Help | FRD-HELP-01 |

---

# PHẦN 2: BẢNG THIẾT KẾ KIẾN TRÚC HỆ THỐNG (SYSTEM ARCHITECTURE DESIGN)

---

## 1. Công Nghệ Sử Dụng (Technology Stack)

Nguyên tắc: **tập trung, gọn nhẹ, dễ cài trên Windows**, không phụ thuộc hạ tầng đám mây phức tạp.

| Phân tầng | Công nghệ / Thư viện | Phiên bản | Vai trò và lý do |
| :--- | :--- | :--- | :--- |
| **Giao diện** | **NiceGUI** | `^1.4.x` / mới nhất | Viết giao diện Web/Desktop bằng Python, cập nhật thời gian thực qua WebSocket. Dùng được `ui.dialog` (Thư viện), `ui.drawer` (ngăn kéo Prompt), `ui.timer` (đồng hồ Review), `ui.upload`. |
| | **AG Grid** | tích hợp sẵn | Bảng List: sửa trực tiếp, lọc, chọn nhiều dòng, chip trạng thái, nút hành động. |
| **Điều phối** | **Python** | `3.10+` | Ngôn ngữ chính. |
| | **Asyncio / `nicegui.run.io_bound`** | built-in | Chạy tác vụ nặng (Playwright, LLM, cào, giải nén) ở luồng nền để UI không đơ. |
| | **zipfile, rarfile** | `zipfile` built-in, `rarfile ^4.2` | Giải nén gói ảnh. `.rar` cần `UnRAR.exe` hoặc WinRAR; Settings kiểm tra và báo nếu thiếu (khi đó chỉ nhận `.zip`). |
| **Thu thập dữ liệu** | **Requests, BeautifulSoup4** | `requests ^2.31`, `bs4 ^4.12` | Cào HTML, lọc script/css. Dùng lại BeautifulSoup để dịch máy **chỉ phần chữ** của HTML. |
| | **pypdf** | `^4.0` | Đọc số trang catalog, cắt lát trang theo dải, trích text cho LLM không nhận PDF. |
| | **pypdfium2** | `^4` | Vẽ ảnh thu nhỏ từng trang catalog cho phần xem trước trong Thư viện và cột PDF của Review. |
| **AI** | **LLM adapter (`LLMClient`)** | tự viết, bọc SDK | Một giao diện chung cho `gemini` (`google-genai`), `openai`, `anthropic`, `openai_compatible` (Base URL). Đọc `llm_provider`, `llm_model`, `llm_base_url` từ `app_settings`, khóa từ `.env`. Nhà cung cấp không nhận PDF thì đưa text trích bằng `pypdf`. |
| | **Google Cloud Translation API** | `google-cloud-translate` (hoặc gọi REST v2/v3) | Dịch sang tiếng Anh bằng dịch máy chính thức, không dùng LLM. Gửi với `format=html` (v3: `mime_type="text/html"`) nên API tự giữ nguyên thẻ HTML; số liệu, đơn vị, mã hiệu được giữ, khi cần bọc `<span translate="no">`. Khóa `GOOGLE_TRANSLATE_API_KEY` ở `.env`. Có hạn mức miễn phí hằng tháng, sau đó tính theo số ký tự. |
| **Tự động hóa CMS** | **Playwright for Python** | `^1.40` (kênh Chrome) | Xử lý iFrame CKEditor, hộp thoại native, ô chọn danh mục có tìm kiếm, đổi ngôn ngữ trên CMS. |
| **Dữ liệu** | **SQLite 3** | built-in | `rpa_store.db`, ACID, không khóa file. Bật `journal_mode=WAL` và `busy_timeout` để giao diện đọc trong lúc tác vụ nền ghi. |
| | **SQLModel** | `^0.0.16` | Class vừa là bảng DB vừa là schema xác thực. |
| **Cấu hình** | **python-dotenv** | `^1.0` | `LLM_API_KEY`, `GOOGLE_TRANSLATE_API_KEY`, `CMS_EMAIL`, `CMS_PASSWORD` trong `.env`. |

---

## 2. Cấu Trúc Hệ Thống

### 2.1. Sơ đồ kiến trúc phân tầng

```mermaid
graph TD
    subgraph UI_Layer [1. PRESENTATION LAYER - NiceGUI & AG Grid]
        UI_List[List: AG Grid, gán danh mục hàng loạt, Find & Replace]
        UI_Library[Thư viện: Catalog PDF và Kho ảnh .zip/.rar]
        UI_Review[Review: hàng đợi, đồng hồ, ngăn kéo Prompt, tab VI / Thuộc tính / English / Nội dung khác]
        UI_Publish[Publish: đăng và quản lý trạng thái VI / EN]
        UI_Settings[Settings: CMS và API Key, Cấu hình Review, Prompt]
        UI_Help[Help]
    end

    subgraph Service_Layer [2. APPLICATION & ORCHESTRATION LAYER]
        Runner[Task Runner - Asyncio Non-blocking Pool]
        StateEngine[State Machine Controller]
        LibraryService[Library Service: catalog và gói ảnh]
        MediaService[Media Service: giải nén, xem trước, dải ảnh]
        PromptService[Prompt Service: biến thể, biến, chạy lại]
        CategoryService[Category Service: danh mục và nhãn CMS]
        ReviewService[Review Service: hàng đợi, timer, lưu]
        TranslateService[Translate Service: dịch máy chỉ phần chữ]
    end

    subgraph Worker_Layer [3. EXECUTION ENGINES]
        ScraperEngine[Web Scraper & PDF Slicer]
        AIEngine[LLM Adapter: Gemini / OpenAI / Anthropic / OpenAI-compatible]
        RPAEngine[Playwright CMS Automator: bản VI rồi bản EN]
    end

    subgraph Data_Layer [4. PERSISTENCE & STORAGE LAYER]
        SQLM[Data Access Layer - SQLModel]
        SQLiteDB[(rpa_store.db)]
        FileStore[storage/: catalogs, raw_extracts, pictures]
        DotEnv[.env: API Key, CMS credentials]
    end

    UI_List -->|Sự kiện, đột biến| Runner
    UI_List --> CategoryService
    UI_Library --> LibraryService
    UI_Library --> MediaService
    UI_Review --> ReviewService
    UI_Review --> PromptService
    UI_Publish --> Runner
    UI_Settings -->|Bí mật| DotEnv
    UI_Settings -->|Cấu hình, prompt| SQLM
    UI_Help --> SQLM

    Runner --> StateEngine
    StateEngine --> ScraperEngine
    StateEngine --> AIEngine
    StateEngine --> RPAEngine
    ReviewService --> TranslateService
    ReviewService --> AIEngine
    PromptService --> AIEngine
    LibraryService --> FileStore
    MediaService --> FileStore

    ScraperEngine -->|Ghi file thô| FileStore
    ScraperEngine -->|RAW_EXTRACTED| SQLM
    AIEngine -->|AI_GENERATED, log prompt đã dùng| SQLM
    ReviewService -->|REVIEWED| SQLM
    MediaService -->|IMAGE_SYNCED| SQLM
    RPAEngine -->|PUBLISHED / CMS_FAIL, product_publications| SQLM
    RPAEngine -->|Đọc tài khoản| DotEnv
    AIEngine -->|Đọc API Key| DotEnv

    SQLM --> SQLiteDB

    style UI_Layer fill:#e1f5fe,stroke:#0288d1,stroke-width:2px
    style Service_Layer fill:#fff3e0,stroke:#f57c00,stroke-width:2px
    style Worker_Layer fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    style Data_Layer fill:#e8f5e9,stroke:#388e3c,stroke-width:2px
```

---

### 2.2. Sơ đồ luồng dữ liệu toàn trình

```mermaid
sequenceDiagram
    autonumber
    actor User as Nhân sự vận hành
    participant UI as NiceGUI
    participant Runner as Async Task Runner
    participant DB as SQLite
    participant AI as LLM (nhà cung cấp tùy chọn)
    participant MT as Dịch máy
    participant PW as Playwright
    participant CMS as CMS m2mstore.vn

    User->>UI: Thư viện: nạp catalog PDF, nạp gói ảnh (xem trước rồi xác nhận)
    UI->>DB: Ghi catalogs, image_packs, pack_images
    User->>UI: List: nhập URL hoặc Model, chọn catalog và dải trang, dải ảnh, danh mục
    UI->>DB: Tạo products (PENDING)
    User->>UI: Bấm Chạy GĐ1
    UI->>Runner: Chạy nền

    rect rgb(240, 248, 255)
        note over Runner, AI: GIAI ĐOẠN 1: THU THẬP VÀ LÀM GIÀU BẰNG AI
        Runner->>Runner: Cào HTML hoặc cắt trang PDF từ catalog đã chọn
        Runner->>DB: RAW_EXTRACTED
        Runner->>AI: Prompt nhóm 1 (tên), 2 (nội dung), 3 (thuộc tính, danh mục)
        alt Thành công
            AI-->>Runner: Tên, từ khóa, mô tả, HTML, thuộc tính, gợi ý danh mục
            Runner->>DB: product_contents(vi), product_attributes, status = AI_GENERATED
        else Lỗi
            Runner->>DB: Log lỗi, status = AI_FAIL
        end
    end

    rect rgb(255, 250, 235)
        note over User, MT: REVIEW: DUYỆT CÓ ĐỒNG HỒ
        User->>UI: Mở Review (hàng đợi AI_GENERATED)
        User->>UI: Xác nhận tên (có thể chọn biến thể prompt 1.x rồi chạy lại)
        UI->>UI: Bắt đầu đồng hồ, đối chiếu PDF
        User->>UI: Chỉnh nội dung, thuộc tính, danh mục, hoặc chạy lại bằng biến thể khác
        UI->>MT: Dịch phần chữ sang tiếng Anh (nếu bật)
        MT-->>UI: Bản English (giữ thẻ HTML, số, đơn vị)
        User->>UI: Save / Next, hoặc hết giờ (đã xác nhận tên)
        UI->>DB: product_contents(vi, en), status = REVIEWED
    end

    rect rgb(255, 245, 255)
        note over User, DB: GẮN ẢNH
        User->>UI: Bấm Gắn ảnh
        UI->>DB: Đối chiếu image_pattern với pack_images của gói đang dùng
        alt Đủ ảnh
            UI->>DB: product_images, status = IMAGE_SYNCED
        else Thiếu ảnh
            UI-->>User: Báo thiếu ảnh x và mở Thư viện
        end
    end

    rect rgb(245, 255, 245)
        note over Runner, CMS: GIAI ĐOẠN 2: ĐĂNG CMS (VI TRƯỚC, EN SAU)
        User->>UI: Publish: Đăng sản phẩm sẵn sàng
        Runner->>PW: Mở Chrome, đăng nhập (tài khoản từ .env)
        PW->>CMS: Điền tên, từ khóa, slug, danh mục (nhãn đã ghép), thuộc tính
        PW->>CMS: Dán mô tả và HTML, tải ảnh
        PW->>CMS: Lưu bản tiếng Việt
        Runner->>DB: product_publications(vi) = PUBLISHED
        PW->>CMS: Tìm sản phẩm, đổi sang Tiếng Anh, xác nhận rời trang
        PW->>CMS: Điền tên, danh mục, nội dung EN, Lưu
        alt Cả hai bản thành công
            Runner->>DB: product_publications(en) = PUBLISHED, status = PUBLISHED
        else Lỗi ở một bản
            Runner->>DB: Ghi failed_step, last_error, status = CMS_FAIL
            Runner-->>UI: Thẻ lỗi, nút Thử lại (chỉ bản còn lỗi)
        end
    end
```

---

### 2.3. Phạm vi từng màn hình theo dịch vụ

| Màn hình | Dịch vụ chính | Bảng chính |
| :--- | :--- | :--- |
| List | `CategoryService`, `MediaService` (kiểm tra thiếu ảnh), `Runner` | `products`, `categories`, `product_sources` |
| Thư viện (hộp thoại từ List) | `LibraryService`, `MediaService` | `catalogs`, `image_packs`, `pack_images` |
| Review | `ReviewService`, `PromptService`, `TranslateService` | `product_contents`, `product_attributes`, `product_extra_contents`, `prompt_templates` |
| Publish | `Runner`, `RPAEngine` | `product_publications`, `product_images` |
| Settings | cấu hình, `PromptService` | `app_settings`, `prompt_templates`, `.env` |
| Help | nội dung | `help_notes`, `help_videos` |

---

## 3. Cấu Trúc Thư Mục Dự Án Chuẩn Hóa

```text
d:\lab\rpa\
├── .env                              # API Key, tài khoản CMS
├── .env.example
├── requirements.txt
├── docs/
│   ├── FRD.md                        # Yêu cầu chức năng chi tiết
│   ├── UI_SPEC.md                    # Đặc tả giao diện
│   ├── DATABASE_SCHEMA.md            # Thiết kế dữ liệu
│   ├── SYSTEM_ARCHITECTURE.md        # Tài liệu này
│   └── mvp/                          # Bộ tài liệu riêng cho giai đoạn 1 (MVP)
│
├── core/
│   ├── config.py                     # Đọc .env và app_settings
│   ├── database.py                   # Engine, session, khởi tạo và seed prompt
│   └── models.py                     # SQLModel
│
├── services/
│   ├── scraper_service.py            # Cào web, tải tài liệu
│   ├── catalog_pdf_service.py        # Cắt lát trang, đọc page_count, vẽ trang xem trước
│   ├── library_service.py            # Catalog và gói ảnh: nạp, trùng, mặc định, xóa có chặn
│   ├── media_service.py              # Giải nén zip/rar an toàn, phân tích số thứ tự, dải "1-3, 5", kiểm tra thiếu ảnh
│   ├── llm_client.py                 # Adapter nhiều nhà cung cấp, backoff
│   ├── prompt_service.py             # Biến thể, điền biến, chạy lại, ghi prompt đã dùng
│   ├── ai_service.py                 # Quy trình AI nhóm 1, 2, 3, 4
│   ├── translate_service.py          # Google Cloud Translation API (format=html), tính source_hash
│   ├── category_service.py           # Danh mục, ghép nhãn CMS VI/EN
│   ├── review_service.py             # Hàng đợi, lưu, hết giờ
│   ├── task_queue.py                 # Hàng đợi tác vụ nền; một trình duyệt CMS tại một thời điểm
│   ├── cms_pages.py                  # Page Object: gom mọi selector và thao tác trên CMS
│   └── cms_publisher_service.py      # Playwright: tìm theo slug, bản VI rồi bản EN, trace khi lỗi
│
├── ui/
│   ├── app.py                        # Điểm chạy NiceGUI, thanh menu
│   ├── components/
│   │   ├── product_grid.py           # AG Grid
│   │   ├── library_dialog.py         # Hộp thoại Thư viện (2 tab, xem trước gói ảnh)
│   │   ├── category_menu.py          # Menu danh mục và Quản lý danh mục
│   │   ├── prompt_drawer.py          # Ngăn kéo Prompt (chỉ chọn biến thể)
│   │   └── log_viewer.py             # Xem nhật ký sản phẩm
│   └── pages/
│       ├── list_page.py
│       ├── review_page.py
│       ├── publish_page.py
│       ├── settings_page.py          # 3 tab: CMS và API Key, Cấu hình Review, Prompt
│       └── help_page.py
│
├── storage/
│   ├── catalogs/{brand_code}/        # {sha256}.pdf
│   ├── raw_extracts/                 # Tài liệu đã cắt, text cào
│   ├── pictures/{brand_code}/{pack_id}/   # {original_index}.{ext}
│   ├── tmp/                          # Giải nén tạm cho bước xem trước, xóa khi hủy
│   ├── errors/{product_id}/{time}/   # Ảnh chụp và Playwright trace khi lỗi (giữ 30 ngày)
│   └── backups/                      # Bản sao lưu rpa_store.db hằng ngày (giữ 14 bản)
├── logs/                             # app.log xoay vòng
│
└── rpa_store.db
```

---

## 4. Các Nguyên Tắc Thiết Kế Trọng Yếu

1. **Giao diện không treo.** Cào web, gọi LLM, giải nén, Playwright chạy ở luồng nền. Người dùng vẫn thao tác trên List.
2. **Thử lại không lặp công.** Mỗi bước lưu ngay vào SQLite. Thử lại CMS chỉ chạy lại Playwright, không tốn token; nếu bản VI đã đăng thì chỉ chạy bản EN.
3. **Không xung đột tệp.** Toàn bộ trạng thái ở SQLite, hết lỗi `PermissionError` của Excel.
4. **Cách ly thông tin đăng nhập.** API Key và tài khoản CMS chỉ ở `.env`; file `.db` chia sẻ hay sao lưu được. Giao diện che giá trị bằng `*` sau khi lưu.
5. **Xem trước trước khi ghi.** Nạp gói ảnh luôn qua thư mục tạm và bước xác nhận; hủy thì xóa tạm, không để lại dữ liệu nửa chừng.
6. **Giải nén an toàn.** Chặn zip-slip (`..`, đường dẫn tuyệt đối), giới hạn tổng dung lượng và số file, bỏ `__MACOSX` và `Thumbs.db`, chỉ nhận `jpg`, `jpeg`, `png`, `webp`.
7. **Prompt là dữ liệu, không phải mã.** Không còn tên thương hiệu hay số ký tự cố định trong code: dùng biến `{brand_name}`, `{keyword_count}`, `{short_desc_limit}`, `{category_list}`. Mọi lần gọi AI ghi lại prompt đã dùng.
8. **Danh mục là của người dùng.** AI chỉ được chọn trong danh mục người dùng tạo. Ánh xạ sang nhãn CMS (VI và EN) lưu cùng danh mục vì ô danh mục CMS là ô chọn có tìm kiếm.
9. **Nội dung theo ngôn ngữ là bộ riêng.** Bản EN là dịch máy chỉ phần chữ, có `source_hash` để biết khi nào bản dịch cũ hơn bản Việt.
10. **Bảo vệ lỗi nền tảng.** Cào web và Playwright ghi lại bước lỗi (`failed_step`) để người dùng biết thử lại ở đâu; không tự vượt các cơ chế xác minh người dùng của website.
11. **SQLite chế độ WAL.** Mỗi kết nối chạy `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`, `PRAGMA foreign_keys=ON`. Mỗi tác vụ nền dùng một session riêng và commit ngắn; giao diện đọc không bị chặn khi tác vụ nền ghi.
12. **Hàng đợi Playwright.** Mọi tác vụ đăng CMS đi qua `task_queue.py` và chạy **lần lượt, một trình duyệt CMS tại một thời điểm**, tránh hai phiên cùng sửa một sản phẩm. Cào web và gọi AI có thể chạy song song có giới hạn (ví dụ 2 luồng).
13. **Bot CMS bền vững.**
    * **Chờ có điều kiện, không ngủ cố định:** thay các `wait_for_timeout(...)` trong `module4_cms.py` hiện tại bằng `expect(locator).to_be_visible()`, `page.wait_for_response(...)` khi upload, và thời gian chờ tối đa 30 giây mỗi bước.
    * **Page Object:** mọi selector (ô `title`, `meta_keyword`, `slug`, iFrame CKEditor, nút "Mã HTML", bộ chọn ảnh `#lfm_thumbnail`/`#lfm_gallery`, ô "Thể Loại", nút đổi ngôn ngữ) nằm trong `cms_pages.py`. CMS đổi giao diện thì chỉ sửa một file.
    * **Không tạo trùng:** tìm sản phẩm theo slug trước khi tạo; ghi `cms_product_id` ngay khi lưu thành công.
    * **Chứng cứ khi lỗi:** ảnh chụp và Playwright trace lưu vào `storage/errors/`.

---

## 5. Lộ Trình Theo Giai Đoạn

Mỗi giai đoạn tự dùng được trong công việc thật. Ước lượng cho một người làm có AI hỗ trợ, **chưa kiểm chứng**, phụ thuộc nhiều vào độ ổn định của CMS. Mục FRD theo giai đoạn: `docs/FRD.md` mục 0.6.

| Giai đoạn | Thời lượng ước tính | Nội dung | Điều kiện hoàn thành |
| :--- | :--- | :--- | :--- |
| **0. Chuẩn bị** | 2-3 ngày | Đổi mật khẩu CMS (đã xóa khỏi lịch sử git ngày 28/11/2026); codegen đủ 9 bước đăng CMS trên sản phẩm thử; hỏi quản trị m2mstore xem CMS có API hoặc import CSV/Excel không; đo thời gian làm tay 5 sản phẩm để làm mốc | Có codegen 9 bước chạy được; có số đo mốc |
| **1. MVP** | 3-4 tuần | `core/` (models, database WAL, seed prompt), script chuyển dữ liệu từ Excel; service tách từ code cũ nhận `product_id` (cắt PDF, cào web, AI có JSON schema và kiểm tra tự động, ảnh, CMS theo nguyên tắc 13); UI: List, Thư viện (catalog, `.zip`), Review bản VI, Publish bản VI, Settings (CMS/API Key, Cấu hình Review); unit test (NFR-10) | Đăng được 10 sản phẩm thật từ đầu đến cuối qua giao diện, không cần sửa Excel |
| **2. English và danh mục** | 2-3 tuần | Google Cloud Translation API, tab English, đăng bước 7-9, `product_publications(en)`; danh mục, ghép nhãn CMS, thuộc tính; Find & Replace; nút "Sao lưu ngay" | Sản phẩm có cả `m2mstore.vn` và `m2mstore.vn/en/` đúng danh mục |
| **3. Tiện ích** | 2-3 tuần | Biến thể prompt, ngăn kéo Prompt, Settings → Prompt, nhóm 4; `.rar`; ảnh xem trước trang PDF; nhiều nhà cung cấp LLM; Help sửa được; Find & Replace mọi brand | Theo nhu cầu sau khi dùng MVP |

Thứ tự ưu tiên trong MVP: (1) database và chuyển dữ liệu, (2) bot CMS bền vững, vì đây là rủi ro lớn nhất, (3) List và Publish, (4) Review, (5) Thư viện.

Bộ tài liệu riêng cho giai đoạn 1: `docs/mvp/FRD_MVP.md`, `docs/mvp/UI_SPEC_MVP.md`, `docs/mvp/DATABASE_SCHEMA_MVP.md`, `docs/mvp/SYSTEM_ARCHITECTURE_MVP.md`.
