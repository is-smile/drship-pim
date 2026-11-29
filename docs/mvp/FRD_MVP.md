# FRD GIAI ĐOẠN 1 (MVP): THAY EXCEL BẰNG SQLITE VÀ CÓ GIAO DIỆN
## Dự án: SmartPost RPA (HoReCa Content Automation)

> **Phiên bản MVP 1.0 (28/11/2026).** Tài liệu này chỉ gồm những gì **giai đoạn 1** phải làm. Bản đầy đủ mọi giai đoạn: `docs/FRD.md`. Mã mục (FRD-xxx-nn) giữ nguyên như bản đầy đủ để truy vết; nội dung ở đây đã **cắt theo phạm vi MVP** và ưu tiên hơn bản đầy đủ khi làm giai đoạn 1.
> Tài liệu đi kèm: `docs/mvp/UI_SPEC_MVP.md`, `docs/mvp/DATABASE_SCHEMA_MVP.md`, `docs/mvp/SYSTEM_ARCHITECTURE_MVP.md`.

---

## 0. Phạm vi

### 0.1. Mục tiêu giai đoạn 1
Thay quy trình hiện tại (file Excel + script CLI `main.py`) bằng **một ứng dụng có giao diện**, lưu mọi thứ trong **SQLite**, đủ để đăng **bản tiếng Việt** của sản phẩm lên m2mstore.vn từ đầu đến cuối mà không phải mở Excel.

**Điều kiện hoàn thành:** đăng được **10 sản phẩm thật** từ đầu đến cuối qua giao diện (nhập, cắt PDF hoặc cào web, AI, duyệt, gắn ảnh, đăng), không cần sửa Excel.

### 0.2. Có trong MVP
| Khu vực | Có |
| :--- | :--- |
| Dữ liệu | SQLite (WAL), script chuyển dữ liệu từ Excel cũ, sao lưu tự động hằng ngày |
| List | Bảng sản phẩm theo brand, thêm brand, thêm sản phẩm, Import Excel, nút hành động theo trạng thái, dải ảnh, cảnh báo thiếu ảnh, gán danh mục từng dòng |
| Danh mục | Tạo, đổi tên, xóa danh mục (**tên danh mục = đúng chữ trong ô "Thể Loại" của CMS**); bot chọn danh mục trên CMS khi đăng |
| Thư viện | Catalog PDF (nạp, đặt mặc định, xóa có chặn, mở file), gói ảnh **chỉ `.zip`** (xem trước, xác nhận, quản lý gói) |
| AI | Chỉ **Google Gemini**; prompt nhóm 1 (tên) và nhóm 2 (nội dung) ở biến thể mặc định; đầu ra JSON có kiểm tra tự động |
| Review | Hàng đợi, xác nhận tên, đồng hồ, Adjust, Save / Next, chỉ **bản tiếng Việt** |
| Publish | Đăng **bản tiếng Việt** (6 bước, có chọn danh mục), tìm theo tên (CMS không tìm được theo slug) trước khi tạo, thử lại, xem trên web |
| Settings | Tab "Thông tin tài khoản CMS và API Key" (Gemini + CMS), tab "Cấu hình Review" |
| Help | Trang nội dung tĩnh |

### 0.3. Chưa có trong MVP
| Tính năng | Giai đoạn |
| :--- | :--- |
| Bản English (dịch máy Google Cloud Translation), đăng bước English | 2 |
| Danh mục: gán hàng loạt, nhãn CMS English, đồng bộ danh sách nhãn từ CMS, AI gợi ý danh mục | 2 |
| Thuộc tính sản phẩm (prompt nhóm 3, tab Thuộc tính) | 2 |
| Tìm và thay thế; chọn nhiều dòng | 2 |
| Nút "Sao lưu ngay" | 2 |
| Biến thể prompt, ngăn kéo Prompt, Settings → Prompt, nội dung khác (nhóm 4) | 3 |
| Nạp `.rar` và trạng thái UnRAR | 3 |
| Ảnh thu nhỏ trang PDF trong Thư viện | 3 |
| Nhà cung cấp LLM khác Gemini | 3 |
| Help sửa được (video, ghi chú) | 3 |

### 0.4. Vai trò
| Vai trò | Mô tả |
| :--- | :--- |
| **Nhân viên marketing** | Chạy AI, duyệt nội dung, đăng CMS |
| **Cộng tác viên nhập liệu** | Nhập danh sách sản phẩm, nạp catalog và ảnh |
| **Quản trị** | Cấu hình tài khoản CMS, API Key, tham số Review (thường cùng người với nhân viên marketing) |

### 0.5. Thuật ngữ
| Thuật ngữ | Nghĩa |
| :--- | :--- |
| **Brand** | Thương hiệu, mỗi brand một "bảng tính" trong List |
| **Catalog** | File PDF tổng của hãng. Một brand có nhiều catalog, một catalog mặc định |
| **Gói ảnh** | Tập ảnh nạp từ một file `.zip`. Một brand có nhiều gói, một gói "Đang dùng" |
| **Dải ảnh** | Chuỗi như `1-3, 5`, tham chiếu **số thứ tự** của ảnh trong gói |
| **Số thứ tự ảnh** | Số đầu tiên trong tên file (`Design 5.png` → 5) |
| **Prompt 1.1 / 2.1** | Prompt mặc định nhóm 1 (đề xuất tên) và nhóm 2 (từ khóa, mô tả ngắn, nội dung HTML) |

### 0.6. Trạng thái sản phẩm
`PENDING` → `RAW_EXTRACTED` → `AI_GENERATED` → `REVIEWED` → `IMAGE_SYNCED` → `PUBLISHED`; nhánh lỗi `AI_FAIL` và `CMS_FAIL`.
Chip hiển thị: Chờ xử lý, Đã lấy dữ liệu, AI lỗi, AI đã sinh, Đã duyệt, Đã gắn ảnh, CMS lỗi, Đã đăng.
Ở MVP, `PUBLISHED` nghĩa là **bản tiếng Việt** đã đăng.

### 0.7. Quy tắc chung
* **GR-1.** Mọi tác vụ chậm (cào, gọi AI, giải nén, Playwright) chạy nền; giao diện không bị khóa.
* **GR-2.** Toast hiện khoảng 2,6 giây ở giữa dưới màn hình; thông báo lỗi nêu nguyên nhân và việc cần làm.
* **GR-3.** API Key, user và mật khẩu CMS chỉ lưu trong `.env`; không ghi vào database, không hiện rõ sau khi lưu.
* **GR-4.** AI không được đưa **tên thương hiệu gốc** vào tên sản phẩm, từ khóa hay mô tả (biến `{brand_name}` trong prompt, kiểm tra tự động ở FRD-LIST-05).
* **GR-7.** Mọi bước ghi ngay vào SQLite; tải lại trang không mất dữ liệu.

### 0.8. Bảng truy vết
| Màn hình | Mục FRD | Mã tính năng (`docs/SYSTEM_ARCHITECTURE.md`) |
| :--- | :--- | :--- |
| Toàn hệ thống | FRD-GEN-01, 02 | F-5.1, F-5.2 |
| List | FRD-LIST-01, 02, 05, 06, 07 | F-1.1..1.3, F-2.1..2.4, F-3.2..3.4, F-5.3 |
| Danh mục | FRD-CAT-01, 02 (bản MVP) | F-5.7, F-4.3 (chỉ VI) |
| Thư viện | FRD-LIB-01..06 | F-1.4, F-3.1 |
| Settings | FRD-SET-01, 02 | F-5.4, F-5.5 |
| Review | FRD-REV-01, 02, 03, 08 | F-5.6 |
| Publish | FRD-PUB-01, 02, 04, 05 | F-4.1, F-4.2, F-4.4..4.6, F-4.8 |
| Help | FRD-HELP-01 (tĩnh) | F-5.8 (một phần) |

---

# PHẦN A: TOÀN HỆ THỐNG

## FRD-GEN-01. Máy trạng thái sản phẩm
**Overview:** Mỗi sản phẩm đi qua các trạng thái cố định; chỉ chuyển tiếp hợp lệ mới được phép.
**Vai trò:** Hệ thống.

**Pre-conditions:** Sản phẩm tồn tại.
**Post-conditions:** `products.status` đúng bước đã xong, `updated_at` cập nhật, một dòng `onboarding_logs` được ghi.

**Kịch bản chính:**
1. Sản phẩm mới tạo ở `PENDING`.
2. Chạy Giai đoạn 1 (cào web hoặc cắt PDF) thành công → `RAW_EXTRACTED`.
3. Chạy AI (prompt 1.1 rồi 2.1) thành công → `AI_GENERATED`; sản phẩm vào hàng đợi Review.
4. Người dùng duyệt (Save / Next, hoặc hết giờ khi đã xác nhận tên) → `REVIEWED`.
5. Gắn ảnh thành công (dải ảnh đủ trong gói đang dùng) → `IMAGE_SYNCED`.
6. Đăng bản tiếng Việt thành công → `PUBLISHED`.

**Bảng chuyển tiếp hợp lệ:**
| Từ | Sang |
| :--- | :--- |
| `PENDING` | `RAW_EXTRACTED` |
| `RAW_EXTRACTED` | `AI_GENERATED`, `AI_FAIL` |
| `AI_FAIL` | `AI_GENERATED`, `AI_FAIL` (thử lại) |
| `AI_GENERATED` | `REVIEWED` |
| `REVIEWED` | `IMAGE_SYNCED` |
| `IMAGE_SYNCED` | `PUBLISHED`, `CMS_FAIL` |
| `CMS_FAIL` | `PUBLISHED`, `CMS_FAIL` (thử lại) |

**Kịch bản ngoại lệ:**
* **AF1 (Lỗi AI):** tại bước 3 → `AI_FAIL`.
* **AF2 (Lỗi CMS):** tại bước 6 → `CMS_FAIL`.
* **AF3 (Thiếu ảnh):** tại bước 5, trạng thái giữ `REVIEWED` (FRD-LIST-06).
* **AF4 (Ứng dụng tắt giữa chừng):** khi mở lại, sản phẩm đang chạy dở giữ trạng thái trước bước đó và chạy lại được (NFR-09).

**Acceptance criteria:**
```gherkin
Scenario: Không cho nhảy cóc trạng thái
  Given sản phẩm đang ở trạng thái "PENDING"
  When hệ thống nhận lệnh đăng CMS
  Then lệnh bị từ chối
  And trạng thái vẫn là "PENDING"
```

## FRD-GEN-02. Thử lại độc lập từng bước
**Overview:** Lỗi ở bước nào thì chỉ chạy lại bước đó, không lặp công, không tốn token vô ích.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Sản phẩm ở `AI_FAIL` hoặc `CMS_FAIL`.
**Post-conditions:** Sản phẩm chạy lại đúng bước lỗi.

**Kịch bản chính:**
1. Người dùng nhấn "Thử lại AI" (List) hoặc "Thử lại CMS" (List hoặc Publish).
2. `AI_FAIL`: chạy lại AI từ dữ liệu thô đã có, **không cào lại, không cắt lại PDF**.
3. `CMS_FAIL`: chạy lại luồng đăng; bước 1 mở lại sản phẩm đã lưu (theo `cms_product_id`/`cms_url`) hoặc tìm theo tên nên không tạo trùng (FRD-PUB-02).

**Acceptance criteria:**
```gherkin
Scenario: Thử lại AI không cào lại
  Given sản phẩm "SK-2030" ở "AI lỗi" và đã có file PDF đã cắt
  When người dùng nhấn "Thử lại AI"
  Then hệ thống gọi AI bằng file PDF đã có
  And không có lần cào web hay cắt PDF mới trong nhật ký
```

---

# PHẦN B: MÀN HÌNH LIST

## FRD-LIST-01. Bảng sản phẩm của brand
**Overview:** Hiển thị và sửa trực tiếp danh sách sản phẩm của brand đang chọn.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Có ít nhất một brand.
**Post-conditions:** Người dùng xem và sửa được các ô cho phép; thay đổi lưu ngay.

**Kịch bản chính:**
1. Người dùng mở tab List.
2. Cột trái là danh sách brand; brand đang chọn mở rộng, hiện: Tổng sản phẩm, Chờ duyệt, Đã đăng, Lỗi (AI / CMS), Catalog PDF, Ảnh Canva đã nạp.
3. Bảng bên phải có các cột: Ảnh, Link, Page, Model, Image, Danh mục, Product, Status, Hành động.
4. Người dùng gõ vào ô lọc "Lọc theo model, tên sản phẩm, trạng thái, danh mục…" để lọc dòng.
5. Người dùng bấm vào ô Link, Page, Model, Image hoặc Product để sửa trực tiếp; Enter hoặc bấm ra ngoài thì lưu.
5a. Người dùng bấm ô Danh mục để chọn từ danh sách: "Chưa phân loại", các danh mục đã tạo, và cuối danh sách "Quản lý danh mục…" (mở FRD-CAT-01). Chọn xong lưu ngay.
6. Thanh dưới bảng hiện "Tổng n dòng" và tiến trình nền nếu có.

**Quy tắc sửa:**
* Link, Page chỉ sửa được khi sản phẩm ở `PENDING` (sau đó dữ liệu thô đã lấy theo giá trị cũ).
* Image sửa được đến hết `REVIEWED`.
* Product sửa được mọi lúc trước `PUBLISHED`; sửa ở List cũng là sửa tên chính thức.
* Danh mục sửa được mọi lúc trước `PUBLISHED`.

**Kịch bản ngoại lệ:**
* **AF1 (Brand chưa có sản phẩm):** bảng trống, hiện gợi ý "Thêm sản phẩm hoặc Import Excel".
* **AF2 (Giá trị không hợp lệ):** ô Page hoặc Image sai cú pháp (chỉ nhận số, dấu `-`, dấu `,`, khoảng trắng; mỗi khoảng `a-b` có `a ≤ b`) thì viền đỏ và không lưu.
* **AF3 (Sửa ô bị khóa theo trạng thái):** ô không vào chế độ sửa; chú giải khi rê chuột "Đã lấy dữ liệu, không sửa được Link/Page".

**Acceptance criteria:**
```gherkin
Scenario: Sửa dải ảnh trực tiếp
  Given dòng "SK-2030" có Image là "1"
  When người dùng sửa ô Image thành "1-3, 5" và nhấn Enter
  Then ô Image hiển thị "1-3, 5"
  And giá trị được lưu vào "products.image_pattern"

Scenario: Từ chối dải ảnh sai cú pháp
  When người dùng nhập "1-" vào ô Image
  Then ô Image có viền đỏ
  And giá trị không được lưu
```

## FRD-LIST-02. Thêm brand, thêm sản phẩm, import Excel
**Overview:** Tạo bảng tính mới cho một brand và nhập sản phẩm vào bảng.
**Vai trò:** Nhân viên marketing, Cộng tác viên nhập liệu.

**Post-conditions:** Brand trống được tạo; sản phẩm mới ở `PENDING`.

**Kịch bản chính (thêm brand):**
1. Người dùng nhấn nút "+" cạnh tiêu đề "Brand".
2. Một thanh nhập hiện ra với tên mặc định "Name" và con trỏ nhấp nháy.
3. Người dùng gõ tên brand rồi Enter hoặc bấm ra ngoài. Không gõ gì thì giữ "Name".
4. Brand mới được tạo, `code` là tên bỏ dấu, chữ thường, nối bằng `_` (dùng làm tên thư mục); các số đếm bằng 0.

**Kịch bản chính (thêm sản phẩm):**
1. Người dùng nhấn "+ Thêm sản phẩm". Một dòng trống thêm vào bảng ở `PENDING`.
2. Người dùng điền Link, **hoặc** Model và Page; và Image.
3. `source_type` tự xác định: có Link → `WEB_SCRAPE`; không có Link → `CATALOG_PDF`.

**Kịch bản chính (Import Excel):**
1. Người dùng nhấn "Import Excel" và chọn file `.xlsx`.
2. Hệ thống đọc dòng tiêu đề, **chỉ nhận tên cột mới**: Link, Page, Model, Image, Product, Danh mục (Product và Danh mục không bắt buộc). Người dùng tự đổi tên cột trong file Excel cũ trước khi import.
3. Cột Danh mục khớp theo tên danh mục đã tạo (không phân biệt hoa thường); tên chưa có thì để "Chưa phân loại" và đưa vào báo cáo cuối.
4. Hệ thống tạo các dòng `PENDING` và báo "Đã nhập n sản phẩm".

**Kịch bản ngoại lệ:**
* **AF1 (Đã có brand "Name"):** brand mới tên "Name1", "Name2", ...
* **AF2 (Trùng tên brand):** báo "Brand đã tồn tại", không tạo.
* **AF3 (Excel thiếu cột bắt buộc hoặc dùng tên cột cũ):** báo "Thiếu cột: ..." kèm danh sách tên cột hợp lệ, không nhập dòng nào. Bắt buộc có cột Link, Page, Model, Image (ô có thể trống); mỗi dòng phải có Link, hoặc cả Model và Page.
* **AF4 (Dòng Excel trùng Model đã có trong brand):** bỏ qua dòng đó, cuối cùng báo "Bỏ qua n dòng trùng Model".
* **AF5 (Dòng có giá trị Page/Image sai cú pháp):** vẫn nhập, để trống ô sai và báo số dòng cần sửa.

**Acceptance criteria:**
```gherkin
Scenario: Đặt tên mặc định khi đã có brand "Name"
  Given đã tồn tại brand tên "Name"
  When người dùng nhấn dấu cộng rồi nhấn Enter mà không gõ tên
  Then brand mới có tên "Name1"

Scenario: Import Excel đúng tên cột
  Given file Excel có cột "Link", "Page", "Model", "Image"
  When người dùng import file
  Then các dòng được tạo ở "Chờ xử lý" với Link, Page, Model, Image tương ứng

Scenario: Từ chối tên cột cũ
  Given file Excel có cột "Đường dẫn", "Model", "Số trang", "Hình ảnh"
  When người dùng import file
  Then hiện thông báo thiếu cột "Link", "Page", "Image"
  And không có dòng nào được tạo
```

## FRD-LIST-05. Nút hành động theo trạng thái
**Overview:** Mỗi dòng có một nút hành động đẩy sản phẩm sang bước kế.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Dòng có dữ liệu đầu vào (Link, hoặc Model và Page).
**Post-conditions:** Trạng thái chuyển theo FRD-GEN-01.

**Bảng hành động:**
| Trạng thái | Nút | Hiệu ứng |
| :--- | :--- | :--- |
| `PENDING` | Chạy GĐ1 | Cào web (nguồn web) hoặc cắt trang từ catalog mặc định (nguồn catalog); → `RAW_EXTRACTED` |
| `RAW_EXTRACTED` | Chạy AI | Gọi prompt 1.1 rồi 2.1; → `AI_GENERATED` hoặc `AI_FAIL` |
| `AI_FAIL` | Thử lại AI | Như "Chạy AI", không cào lại |
| `AI_GENERATED` | Mở Review | Chuyển sang Review với sản phẩm này |
| `REVIEWED` | Gắn ảnh | FRD-LIST-06, 07; → `IMAGE_SYNCED` |
| `IMAGE_SYNCED` | Đăng CMS | Chuyển sang Publish và đưa sản phẩm vào hàng đợi đăng (FRD-PUB-02) |
| `CMS_FAIL` | Thử lại CMS | FRD-GEN-02 |
| `PUBLISHED` | Xem trên web | Mở `cms_url` |

**Kịch bản chính:**
1. Người dùng bấm nút hành động của một dòng.
2. Hệ thống chạy nền; nút của dòng đổi thành vòng quay và khóa; chip trạng thái cập nhật khi xong; toast kết quả.
3. Nguồn catalog: hệ thống dùng **catalog mặc định của brand**, cắt các trang trong dải Page, lưu vào `storage/raw_extracts/`, ghi `product_sources.catalog_id` của catalog đã dùng.
4. Nguồn web: hệ thống tải HTML, bóc văn bản, tải PDF tài liệu đính kèm nếu có (giữ hành vi của `module1_scraper.py`).

**Quy tắc chạy AI:**
1. **Prompt 1.1 (tên):** gửi tài liệu (PDF đã cắt, hoặc PDF/text cào được) cùng Model và Link; nhận về tên tiếng Việt đề xuất.
2. **Prompt 2.1 (nội dung):** gửi tài liệu cùng tên đề xuất; yêu cầu **đầu ra JSON** đúng schema: `seo_title`, `seo_keywords` (mảng), `short_desc`, `full_content_html`, `origin_country`.
3. **Kiểm tra tự động** sau mỗi lần gọi:
   * Đúng `keyword_count` từ khóa, chữ thường.
   * `short_desc` không vượt `short_desc_limit` ký tự.
   * Không chứa tên brand (không phân biệt hoa thường, bỏ dấu).
   * `full_content_html` không rỗng và có thẻ `<table>` nếu tài liệu có bảng thông số.
4. Sai schema hoặc trượt kiểm tra: **tự gọi lại một lần** kèm lý do trượt. Vẫn trượt về độ dài hay số từ khóa: lưu kết quả, ghi `WARNING` và để Review báo đỏ. Vẫn sai schema hoặc rỗng: `AI_FAIL`.
5. Lỗi 429/503 hoặc hết thời gian: thử lại tối đa 3 lần, chờ tăng dần (NFR-03); vẫn lỗi thì `AI_FAIL` với thông báo lỗi.
6. Mỗi lần gọi ghi `onboarding_logs` có `prompt_template_id`.

**Kịch bản ngoại lệ:**
* **AF1 (Thiếu dữ liệu đầu vào):** báo "Dòng này chưa có Link hoặc Page", không chạy.
* **AF2 (Trang vượt số trang catalog):** báo "Catalog chỉ có N trang", không chạy.
* **AF3 (Brand chưa có catalog mà dòng cần catalog):** báo "Brand chưa có catalog PDF" và mở Thư viện ở tab Catalog PDF.
* **AF4 (Chưa cấu hình API Key Gemini):** báo "Chưa có API Key, kiểm tra Settings", không đổi trạng thái.
* **AF5 (Đang chạy nền cho dòng này):** nút khóa, không nhận bấm lần hai.

**Acceptance criteria:**
```gherkin
Scenario: Chạy Giai đoạn 1 rồi AI
  Given dòng "SK-2030" ở "Chờ xử lý"
  When người dùng bấm "Chạy GĐ1"
  Then trạng thái đổi thành "Đã lấy dữ liệu" và nút đổi thành "Chạy AI"
  When người dùng bấm "Chạy AI"
  Then trạng thái đổi thành "AI đã sinh" và nút đổi thành "Mở Review"

Scenario: AI trả sai số từ khóa lần đầu
  Given cấu hình số từ khóa là 10
  And lần gọi đầu trả về 8 từ khóa
  Then hệ thống tự gọi lại một lần kèm lý do "cần đúng 10 từ khóa"

Scenario: Tên brand lọt vào nội dung
  Given brand là "Sunkyung"
  When AI trả mô tả ngắn chứa "sunkyung"
  Then kết quả bị coi là trượt kiểm tra và được gọi lại một lần
```

## FRD-LIST-06. Dải ảnh và cảnh báo thiếu ảnh
**Overview:** Dải ảnh tham chiếu số thứ tự ảnh trong gói đang dùng; hệ thống báo khi còn thiếu.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Brand có ít nhất một gói ảnh "Đang dùng".
**Post-conditions:** Sản phẩm chỉ gắn ảnh khi dải ảnh khớp đủ.

**Kịch bản chính:**
1. Hệ thống tách dải ảnh: `"1-3, 5"` → `[1, 2, 3, 5]` (bỏ trùng, giữ thứ tự tăng dần).
2. Hệ thống đối chiếu với `pack_images.original_index` của gói đang dùng.
3. Thiếu số nào thì dưới giá trị Image hiện chữ đỏ "thiếu ảnh 5" (các số thiếu cách nhau dấu phẩy).
4. Người dùng bấm "Gắn ảnh" ở dòng `REVIEWED`.
5. Đủ ảnh: → `IMAGE_SYNCED`, toast "Đã gắn ảnh theo dải 1-3, 5".

**Kịch bản ngoại lệ:**
* **AF1 (Thiếu ảnh):** tại bước 4, **không đổi trạng thái**, toast "<Model>: thiếu ảnh số x, hãy nạp thêm trong Thư viện" và mở Thư viện ở tab Kho ảnh.
* **AF2 (Brand chưa có gói ảnh nào):** mọi số trong dải đều báo thiếu.
* **AF3 (Dải rỗng):** không báo thiếu; "Gắn ảnh" báo "Chưa có dải ảnh".

**Acceptance criteria:**
```gherkin
Scenario: Báo thiếu ảnh
  Given gói đang dùng có ảnh số 1, 2, 3, 4
  And dòng "SK-2030" có Image là "1-3, 5"
  Then dưới ô Image hiện "thiếu ảnh 5"

Scenario: Chặn gắn ảnh khi thiếu
  Given dòng "SK-2080" ở "Đã duyệt" và thiếu ảnh 5
  When người dùng bấm "Gắn ảnh"
  Then trạng thái vẫn là "Đã duyệt"
  And Thư viện mở ở tab "Kho ảnh"

Scenario: Hết cảnh báo sau khi nạp đủ
  Given sau khi nạp thêm ảnh số 5, 6, 7 vào gói đang dùng
  Then chữ "thiếu ảnh 5" biến mất khỏi mọi dòng
```

## FRD-LIST-07. Thumbnail và Gallery
**Overview:** Khi gắn ảnh, số nhỏ nhất là Thumbnail, các số còn lại là Gallery.
**Vai trò:** Hệ thống.

**Pre-conditions:** Dải ảnh đủ trong gói.
**Post-conditions:** `product_images` có một `THUMBNAIL` và các `GALLERY` với `sort_order` tăng dần.

**Kịch bản chính:**
1. Số nhỏ nhất làm `THUMBNAIL`.
2. Các số còn lại làm `GALLERY`, xếp tăng dần.
3. `published_filename` theo tên SEO: `Tên SP 1.jpg`, `Tên SP 2.jpg`, ... (dùng lại `clean_filename` trong `module3_image.py`; bỏ ký tự cấm trong tên file Windows).
4. Cột Ảnh đầu dòng hiện thumbnail.
5. Gắn lại (khi sửa dải ảnh rồi bấm lại) thì xóa các `product_images` cũ của sản phẩm rồi tạo mới.

**Kịch bản ngoại lệ:**
* **AF1 (Dải chỉ có một số):** ảnh đó là Thumbnail, không có Gallery.

**Acceptance criteria:**
```gherkin
Scenario: Phân vai ảnh
  Given dải ảnh "1-3, 5" và gói đủ ảnh
  When hệ thống gắn ảnh
  Then ảnh số 1 là "THUMBNAIL"
  And ảnh số 2, 3, 5 là "GALLERY" theo thứ tự đó
```

---

# PHẦN B2: DANH MỤC

## FRD-CAT-01. Quản lý danh mục (tên = nhãn CMS)
**Overview:** Danh mục do người dùng tự tạo, **dùng chung cho mọi brand**. **Tên danh mục chính là nhãn trong ô "Thể Loại" của CMS** (quyết định 29/11/2026): không có ô ghép riêng, nên người dùng phải gõ tên **đúng chữ** như CMS. Nhãn English, đồng bộ nhãn từ CMS và gán hàng loạt để giai đoạn 2.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Mở từ nút "Danh mục" ở thanh công cụ List, hoặc mục "Quản lý danh mục…" trong ô Danh mục.
**Post-conditions:** `categories` (`name`) được lưu. Cột `cms_label_vi` không dùng trong MVP.

**Kịch bản chính:**
1. Hộp thoại "Quản lý danh mục" liệt kê mỗi danh mục: "Danh mục (đúng chữ trên CMS)", số sản phẩm (SP), nút "Sửa tên" và "Xóa". Đầu hộp có ô "Tên danh mục mới" và nút "+ Tạo".
2. Người dùng tạo danh mục: gõ tên **đúng chữ hiển thị** trong ô "Thể Loại" của CMS (bỏ khoảng trắng đầu cuối), bấm "+ Tạo"; toast "Đã tạo danh mục “x”".
3. "Sửa tên" đổi tên danh mục (đồng thời đổi chữ bot sẽ gõ trên CMS); "Xóa" xóa danh mục.

**Kịch bản ngoại lệ:**
* **AF1 (Tên trùng, không phân biệt hoa thường):** "Danh mục đã tồn tại", không tạo.
* **AF2 (Tên rỗng):** nút "+ Tạo" khóa.
* **AF3 (Xóa danh mục còn sản phẩm):** hỏi "Danh mục “x” đang gán cho n sản phẩm. Xóa và đưa các sản phẩm về Chưa phân loại?"; đồng ý thì `category_id` của các sản phẩm đó về NULL.
* **AF4 (Danh mục có sản phẩm đã đăng):** vẫn cho xóa; sản phẩm trên CMS không bị đổi.

**Acceptance criteria:**
```gherkin
Scenario: Tạo danh mục theo nhãn CMS
  When người dùng tạo danh mục "Máy rửa chén công nghiệp"
  Then danh mục xuất hiện trong danh sách và trong ô Danh mục của List

Scenario: Xóa danh mục đang dùng
  Given danh mục "Xe đẩy" đang gán cho 1 sản phẩm
  When người dùng xóa danh mục và xác nhận
  Then sản phẩm đó có Danh mục là "Chưa phân loại"
```

## FRD-CAT-02. Chọn danh mục trên CMS khi đăng (bản tiếng Việt)
**Overview:** Ô "Thể Loại" trên CMS là ô chọn có tìm kiếm; bot gõ **tên danh mục** rồi chọn kết quả khớp. Đây là bước `CATEGORY` của luồng đăng (FRD-PUB-02).
**Vai trò:** Hệ thống (Playwright).

**Pre-conditions:** Đang ở form sản phẩm trên CMS, đã xong bước `FILL_BASIC`.
**Post-conditions:** Ô "Thể Loại" trên CMS có đúng danh mục của sản phẩm.

**Kịch bản chính:**
1. Bot mở ô "Thể Loại", gõ `categories.name` vào ô tìm kiếm.
2. Bot **chỉ chọn khi có đúng một kết quả trùng khớp nguyên văn** (bỏ khoảng trắng thừa, không phân biệt hoa thường).
3. Khi mở sản phẩm có sẵn để cập nhật (tìm thấy theo tên hoặc theo `cms_url` đã lưu): nếu ô đã có đúng danh mục thì giữ; có danh mục khác thì bỏ danh mục cũ và chọn danh mục mới.
4. Ghi log "Đã chọn danh mục “<nhãn>”".

**Kịch bản ngoại lệ:**
* **AF1 (Tên danh mục gõ sai so với CMS):** không phát hiện trước khi đăng; xử lý ở AF2.
* **AF2 (Không có kết quả, hoặc nhiều kết quả trùng khớp):** bot **không đoán**; lỗi bước `CATEGORY` "Không tìm thấy đúng một danh mục “<nhãn>” trên CMS (thấy n kết quả)"; sản phẩm `CMS_FAIL`.
* **AF3 (Sản phẩm "Chưa phân loại"):** bot bỏ qua bước này, ghi `WARNING` "Sản phẩm chưa phân loại, bỏ qua chọn danh mục", tiếp tục đăng.

**Acceptance criteria:**
```gherkin
Scenario: Chọn danh mục khớp duy nhất
  Given danh mục "Máy sấy tay" (tên đúng như trên CMS)
  And sản phẩm "SK-2080" thuộc danh mục "Máy sấy tay"
  When bot chạy bước "CATEGORY"
  Then bot gõ "Máy sấy tay" vào ô tìm kiếm của "Thể Loại" và chọn kết quả khớp

Scenario: Không đoán khi không khớp
  Given danh mục tên "Tủ lạnh" và CMS trả về "Tủ lạnh đứng", "Tủ lạnh nằm"
  When bot chạy bước "CATEGORY"
  Then bước "CATEGORY" báo lỗi
  And sản phẩm chuyển sang "CMS lỗi"

Scenario: Chưa phân loại vẫn đăng
  Given sản phẩm "SK-2090" chưa có danh mục
  When bot đăng sản phẩm
  Then bước "CATEGORY" được bỏ qua với cảnh báo
  And bản tiếng Việt vẫn được lưu
```

---

# PHẦN C: THƯ VIỆN (CATALOG PDF VÀ KHO ẢNH)

## FRD-LIB-01. Mở Thư viện
**Overview:** Hộp thoại quản lý catalog PDF và gói ảnh của một brand.
**Vai trò:** Cộng tác viên nhập liệu.

**Kịch bản chính:**
1. Người dùng bấm "Thư viện" ở thanh công cụ, hoặc "Catalog PDF" / "Nạp ảnh .zip" ở thẻ brand.
2. Hộp thoại hiện giữa màn hình, tiêu đề "Thư viện" kèm chip "Brand: <tên>", hai tab: "Catalog PDF (n)" và "Kho ảnh (n gói)".
3. "Catalog PDF" và "Thư viện" mở tab Catalog; "Nạp ảnh .zip" mở tab Kho ảnh.
4. "×" hoặc Esc để đóng.

**Kịch bản ngoại lệ:**
* **AF1 (Đóng khi đang xem trước gói ảnh):** hỏi "Bỏ gói ảnh đang xem trước?"; đồng ý thì xóa thư mục tạm, không ghi gì.

**Acceptance criteria:**
```gherkin
Scenario: Mở đúng tab
  When người dùng bấm "Nạp ảnh .zip" ở thẻ brand
  Then Thư viện mở ở tab "Kho ảnh"
```

## FRD-LIB-02. Nạp catalog PDF
**Overview:** Thêm file catalog PDF vào brand.
**Vai trò:** Cộng tác viên nhập liệu.

**Post-conditions:** Catalog mới có trong danh sách.

**Kịch bản chính:**
1. Người dùng kéo thả file `.pdf` vào vùng nạp (hoặc bấm để chọn file).
2. Hệ thống tính `sha256`, đọc số trang bằng `pypdf`, lưu vào `storage/catalogs/{brand_code}/{sha256}.pdf`.
3. Catalog mới xuất hiện với "n trang · nạp ngày dd/mm/yyyy", chip "Mặc định" nếu là catalog đầu tiên của brand, còn lại "Phụ".
4. Toast "Đã nạp “<tên>” (n trang)".

**Kịch bản ngoại lệ:**
* **AF1 (Trùng nội dung):** `sha256` đã có ở brand → "File này đã có trong thư viện (trùng nội dung), không nạp lại".
* **AF2 (Không phải PDF, PDF hỏng hoặc có mật khẩu):** "Không đọc được file PDF".
* **AF3 (Vượt 200 MB):** "File vượt 200 MB, không nạp".

**Acceptance criteria:**
```gherkin
Scenario: Chặn nạp trùng catalog
  Given brand đã có catalog "sunkyung_2026_bang_gia.pdf"
  When người dùng nạp lại cùng file
  Then hiện thông báo "File này đã có trong thư viện (trùng nội dung), không nạp lại"
  And số catalog không tăng
```

## FRD-LIB-03. Quản lý catalog
**Overview:** Mở xem, đặt mặc định, xóa catalog. (Lưới ảnh thu nhỏ trang PDF để giai đoạn 3.)
**Vai trò:** Cộng tác viên nhập liệu.

**Kịch bản chính:**
1. Mỗi catalog hiện: tên, "n trang · nạp ngày ...", chip Mặc định/Phụ, "Đang dùng cho n sản phẩm" hoặc "Chưa sản phẩm nào dùng", nút "Mở PDF", "Đặt mặc định", "Xóa".
2. "Mở PDF" mở file ở tab trình duyệt mới (trình xem PDF có sẵn của trình duyệt) để người dùng tra số trang điền cột Page.
3. "Đặt mặc định": catalog đó thành mặc định, catalog khác thành Phụ; toast "Đã đặt “<tên>” làm catalog mặc định".
4. "Xóa": xóa khi không sản phẩm nào dùng; toast "Đã xóa catalog “<tên>”".

"Đang dùng cho n sản phẩm" đếm các `product_sources.catalog_id` trỏ tới catalog (ghi khi chạy GĐ1).

**Kịch bản ngoại lệ:**
* **AF1 (Còn sản phẩm đang dùng):** nút "Xóa" mờ; bấm thì báo "Còn n sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước", không xóa.
* **AF2 (Xóa catalog mặc định):** catalog còn lại đầu tiên tự thành mặc định; không còn catalog nào thì brand không có mặc định.

**Acceptance criteria:**
```gherkin
Scenario: Không xóa catalog đang dùng
  Given catalog "sunkyung.pdf" đang dùng cho 7 sản phẩm
  When người dùng bấm "Xóa" ở catalog đó
  Then hiện thông báo "Còn 7 sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước"
  And catalog vẫn còn trong danh sách
```

## FRD-LIB-04. Nạp gói ảnh .zip
**Overview:** Nhận gói ảnh thiết kế (Canva) dạng `.zip`. `.rar` để giai đoạn 3.
**Vai trò:** Cộng tác viên nhập liệu.

**Post-conditions:** Gói ảnh ở trạng thái xem trước (chưa ghi vào kho).

**Kịch bản chính:**
1. Tab Kho ảnh hiện cột trái "Gói ảnh của brand · n" (mỗi gói: tên, file nguồn, ngày nạp, số ảnh, "Số ảnh có: 1, 2, 3, 4", chip Đang dùng/Không dùng, nút "Dùng gói này", "Xóa gói") và cột phải là vùng kéo thả.
2. Người dùng kéo thả file `.zip` vào vùng nạp.
3. Hệ thống giải nén vào `storage/tmp/{phiên}/` theo quy tắc an toàn, rồi phân tích từng file.
4. Giao diện chuyển sang bước xem trước (FRD-LIB-05).

**Quy tắc nhận ảnh:**
* Số thứ tự là **số đầu tiên trong tên file** (`Design 1.jpg`, `2.png`, `03.webp`); dùng lại logic `extract_number` của `module3_image.py`.
* Chỉ nhận `jpg`, `jpeg`, `png`, `webp`.
* Bỏ qua `__MACOSX`, `Thumbs.db`, `.DS_Store`.
* Chặn zip-slip: bỏ mọi đường dẫn chứa `..` hoặc tuyệt đối.
* Giới hạn: file nén tối đa 500 MB, tổng giải nén tối đa 1 GB, tối đa 2.000 file.

**Kịch bản ngoại lệ:**
* **AF1 (File `.rar`):** "Chưa hỗ trợ .rar, hãy nén lại thành .zip" và không giải nén.
* **AF2 (Zip hỏng hoặc có mật khẩu):** "Không giải nén được gói ảnh".
* **AF3 (Vượt giới hạn):** báo giới hạn, xóa thư mục tạm.
* **AF4 (Định dạng khác):** "Chỉ nhận .zip".

**Acceptance criteria:**
```gherkin
Scenario: Từ chối rar ở MVP
  When người dùng kéo thả file "canva.rar"
  Then hiện thông báo "Chưa hỗ trợ .rar, hãy nén lại thành .zip"
  And không có gói ảnh nào được tạo

Scenario: Chặn đường dẫn nguy hiểm
  Given gói nén chứa file có đường dẫn "../evil.png"
  When hệ thống giải nén
  Then file đó bị bỏ qua và được ghi nhận là "đường dẫn không hợp lệ"
```

## FRD-LIB-05. Xem trước gói ảnh
**Overview:** Cho người dùng thấy hệ thống hiểu gói ảnh thế nào, trước khi ghi vào kho.
**Vai trò:** Cộng tác viên nhập liệu.

**Kịch bản chính:**
1. Cột phải hiện "Xem trước: <tên file>" và ghi chú "Chưa ghi vào kho".
2. Hàng chip: "n ảnh hợp lệ" (xanh), "n trùng số" (vàng), "n không có số" (vàng), "n sai định dạng" (đỏ), "n file hệ thống bỏ qua" (xám).
3. Lưới ảnh: mỗi ô có ảnh nhỏ, **số nhận ra**, tên file, nhãn "Hợp lệ", "Trùng số, bỏ qua", "Không có số, bỏ qua", "Sai định dạng, bỏ qua".
4. Dòng nhắc vàng: "Sau khi nạp, gói có số: ... . Mọi dải ảnh trong List đều đủ ảnh." hoặc "List còn thiếu ảnh số ...".
5. "Ghi vào": (a) "Thêm vào gói “<tên gói đang dùng>”" (mặc định khi brand đã có gói); (b) "Tạo gói mới tên [ô nhập]" (mặc định "Canva đợt n"; là lựa chọn duy nhất khi brand chưa có gói).
6. Hai nút: "Hủy" và "Xác nhận nạp n ảnh".

**Quy tắc trùng số:** hai ảnh cùng số trong một gói nén: giữ ảnh đầu theo thứ tự tên, ảnh sau bị bỏ và báo "Trùng số". Thêm vào gói có sẵn mà số đã tồn tại: hỏi "Thay ảnh số x bằng ảnh mới?" (một hộp hỏi liệt kê mọi số trùng, chọn "Thay tất cả" hoặc "Giữ ảnh cũ").

**Kịch bản ngoại lệ:**
* **AF1 (Không có ảnh hợp lệ):** nút "Xác nhận nạp 0 ảnh" khóa, hiện "Không có ảnh hợp lệ".
* **AF2 (Tên gói mới trùng):** "Tên gói đã có".
* **AF3 (Bấm "Hủy"):** xóa thư mục tạm, quay về trạng thái ban đầu của tab.

**Acceptance criteria:**
```gherkin
Scenario: Hiển thị cảnh báo trước khi ghi
  Given gói nén có "Design 5.png", "Design 6.jpg", "Design 6 copy.jpg", "logo.png", "ghi-chu.pdf", "Design 7.webp"
  When hệ thống phân tích gói
  Then chip hiển thị "3 ảnh hợp lệ", "1 trùng số", "1 không có số", "1 sai định dạng"
  And nút hiển thị "Xác nhận nạp 3 ảnh"

Scenario: Hủy không để lại dữ liệu
  When người dùng bấm "Hủy" ở bước xem trước
  Then gói ảnh của brand không thay đổi
  And thư mục tạm bị xóa
```

## FRD-LIB-06. Xác nhận ghi và quản lý gói ảnh
**Overview:** Ghi ảnh vào kho và quản lý các gói.
**Vai trò:** Cộng tác viên nhập liệu.

**Post-conditions:** Ảnh hợp lệ có trong gói; List cập nhật cảnh báo thiếu ảnh.

**Kịch bản chính:**
1. Người dùng bấm "Xác nhận nạp n ảnh".
2. Hệ thống chuyển ảnh từ thư mục tạm vào `storage/pictures/{brand_code}/{pack_id}/{số}.{đuôi}` và ghi `pack_images` trong **một transaction**.
3. "Thêm vào gói": gộp số vào gói đang dùng; toast "Đã thêm n ảnh vào gói “<tên>”".
4. "Tạo gói mới": tạo gói, đặt **Đang dùng**; toast "Đã tạo gói “<tên>” và đặt làm gói đang dùng".
5. Quay về danh sách gói; thẻ brand cập nhật "Ảnh Canva đã nạp".
6. "Dùng gói này": gói thành Đang dùng, gói khác Không dùng; toast "Đang dùng gói “<tên>” để kiểm tra dải ảnh".
7. "Xóa gói": xóa gói và file ảnh khi không bị ràng buộc.

**Kịch bản ngoại lệ:**
* **AF1 (Xóa gói đang dùng):** nút mờ; báo "Gói đang dùng, hãy chọn gói khác trước khi xóa".
* **AF2 (Gói có ảnh đã gắn cho sản phẩm):** không cho xóa, báo "Có n sản phẩm đã gắn ảnh từ gói này".
* **AF3 (Lỗi ghi giữa chừng):** rollback transaction, xóa file đã chép, giữ nguyên kho, báo lỗi.

**Acceptance criteria:**
```gherkin
Scenario: Thêm ảnh vào gói đang dùng
  Given gói "Canva đợt 1" có ảnh số 1, 2, 3, 4
  When người dùng xác nhận nạp ảnh số 5, 6, 7 ở chế độ "Thêm vào gói"
  Then gói có ảnh số 1, 2, 3, 4, 5, 6, 7
  And hiện thông báo "Đã thêm 3 ảnh vào gói “Canva đợt 1”"

Scenario: Không xóa gói đang dùng
  When người dùng bấm "Xóa gói" ở gói đang dùng
  Then hiện thông báo "Gói đang dùng, hãy chọn gói khác trước khi xóa"
```

---

# PHẦN D: SETTINGS

## FRD-SET-01. Tài khoản CMS và API Key Gemini
**Overview:** Nhập thông tin truy cập; lưu an toàn trong `.env`. MVP chỉ hỗ trợ Google Gemini.
**Vai trò:** Quản trị.

**Pre-conditions:** Mở Settings, tab "Thông tin tài khoản CMS và API Key".
**Post-conditions:** `.env` có `LLM_API_KEY`, `CMS_EMAIL`, `CMS_PASSWORD`; `app_settings.llm_model` cập nhật.

**Kịch bản chính:**
1. Ô **Nhà cung cấp AI** hiển thị cố định "Google Gemini" (chỉ đọc, chú thích "Nhà cung cấp khác: giai đoạn 3").
2. Người dùng nhập **Tên model** (mặc định `gemini-2.5-flash`) và **API Key Gemini**.
3. Người dùng nhập **Tài khoản CMS** và **Mật khẩu CMS**.
4. Người dùng nhấn "Lưu".
5. Nút "Lưu" mờ, hiện "Lưu thành công", các ô bí mật thay bằng dấu `*`.
6. "Sửa thông tin" để nhập lại; nút "Lưu" sáng trở lại. Ô bí mật để trống khi sửa nghĩa là **giữ giá trị cũ**.
7. Ghi chú trên trang: thông tin lưu trong file `.env` của máy này, không ghi vào database.

**Tương thích ngược:** nếu `.env` chưa có `LLM_API_KEY` mà có `GEMINI_API_KEY` (bản cũ), hệ thống đọc `GEMINI_API_KEY`; lần lưu đầu ghi thành `LLM_API_KEY`. Giá trị mẫu trong `.env.example` (`your_gemini_api_key`, ...) được coi là **chưa cấu hình**.

**Kịch bản ngoại lệ:**
* **AF1 (Thiếu ô bắt buộc lần đầu):** nút "Lưu" mờ, ô thiếu viền đỏ.
* **AF2 (Không ghi được `.env`):** "Không ghi được file .env", giữ nút "Lưu".

**Acceptance criteria:**
```gherkin
Scenario: Lưu thông tin API Key, user, pass CMS
  Given người dùng đang ở tab "Thông tin tài khoản CMS và API Key"
  When người dùng điền đầy đủ và nhấn "Lưu"
  Then nút "Lưu" bị mờ
  And hiển thị "Lưu thành công"
  And các ký tự trong ô bí mật được thay bằng dấu *

Scenario: Không lưu bí mật vào database
  When người dùng lưu thông tin
  Then file ".env" chứa khóa mới
  And bảng "app_settings" không chứa API Key hay mật khẩu
```

## FRD-SET-02. Cấu hình Review
**Overview:** Tham số cho màn Review và prompt.
**Vai trò:** Quản trị.

**Post-conditions:** `app_settings` cập nhật; áp dụng cho các lần chạy sau.

**Kịch bản chính:**
1. **Số từ khóa SEO** (nút − / + hoặc gõ; 1 đến 30, mặc định 10). AI sinh đúng số này; Review báo đỏ khi khác.
2. **Giới hạn ký tự mô tả ngắn** (100 đến 2000, mặc định 480), đưa vào prompt (`{short_desc_limit}`) và dùng để đếm ở Review.
3. **Đồng hồ đếm** (giây; 10 đến 600, mặc định 60).
4. **Khi đồng hồ về 0**: (a) "Chỉ chuyển sang sản phẩm kế nếu tên đã được xác nhận" (mặc định); (b) "Dừng chờ, không tự chuyển".
5. Có thay đổi chưa lưu: chữ vàng "● Có thay đổi chưa lưu"; "Lưu" ghi lại và toast "Đã lưu cấu hình Review".
6. "Khôi phục mặc định" đưa về 10, 480, 60, (a) (chưa lưu cho đến khi bấm "Lưu").

**Kịch bản ngoại lệ:**
* **AF1 (Giá trị ngoài khoảng hoặc không phải số):** viền đỏ, nút "Lưu" mờ.
* **AF2 (Đổi số từ khóa khi có sản phẩm `AI_GENERATED`):** sản phẩm cũ giữ từ khóa đã sinh; Review báo đỏ nếu khác cấu hình.

**Acceptance criteria:**
```gherkin
Scenario: Lưu cấu hình Review
  Given người dùng đổi "Đồng hồ đếm" từ 60 thành 90
  Then hiện "● Có thay đổi chưa lưu"
  When người dùng nhấn "Lưu"
  Then hiện thông báo "Đã lưu cấu hình Review"
  And các phiên Review mới đếm từ 90 giây

Scenario: Từ chối giá trị ngoài khoảng
  When người dùng nhập "0" vào "Số từ khóa SEO"
  Then ô có viền đỏ
  And nút "Lưu" bị mờ
```

---

# PHẦN E: REVIEW

## FRD-REV-01. Hàng đợi và vào Review
**Overview:** Duyệt nội dung AI sinh, từng sản phẩm một, có đồng hồ và PDF để đối chiếu.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Có sản phẩm `AI_GENERATED`.

**Kịch bản chính:**
1. Người dùng vào tab Review, hoặc bấm "Mở Review" ở dòng List.
2. Cột trái "Hàng đợi duyệt · n": các sản phẩm `AI_GENERATED` của mọi brand, nhóm theo brand, xếp theo thời điểm AI sinh; ô "Tìm model trong hàng đợi"; sản phẩm đang duyệt có nhãn "Đang duyệt", còn lại "Chờ"; bấm một dòng để chuyển.
3. Cột giữa là các trường nội dung; cột phải là **PDF** của sản phẩm (PDF đã cắt từ catalog, hoặc PDF tải về khi cào web), hiển thị bằng trình xem PDF của trình duyệt.
4. Thanh trên cùng có đồng hồ, nút "Adjust" và "Save / Next".

**Kịch bản ngoại lệ:**
* **AF1 (Hàng đợi rỗng):** hiện "None" và "Không còn sản phẩm nào cần duyệt", nút "Về danh sách".
* **AF2 (Chưa có PDF, ví dụ nguồn web chỉ có text):** cột phải hiện "Chưa có tài liệu PDF" và liên kết "Mở trang nguồn ↗" tới Link.

**Acceptance criteria:**
```gherkin
Scenario: Hàng đợi rỗng
  Given không còn sản phẩm "AI đã sinh"
  When người dùng mở Review
  Then màn hiển thị "None" và "Không còn sản phẩm nào cần duyệt"
```

## FRD-REV-02. Bước 1: xác nhận tên sản phẩm
**Overview:** Tên sản phẩm phải được xác nhận trước khi duyệt nội dung và trước khi đồng hồ chạy.
**Vai trò:** Nhân viên marketing.

**Post-conditions:** `products.product_name` lưu tên đã xác nhận; `product_contents(vi).slug` tạo từ tên.

**Kịch bản chính:**
1. Ô "Product name" hiện tên AI đề xuất (prompt 1.1); PDF bên phải.
2. Người dùng sửa tên nếu cần rồi bấm "✓" (Xác nhận tên sản phẩm).
3. Hệ thống tạo **slug** từ tên (chữ thường, bỏ dấu, `đ` → `d`, nối bằng `-`), hiện dòng nhỏ "Slug: ..." dưới ô tên.
4. Các ô nội dung mở khóa và **đồng hồ bắt đầu đếm** theo cấu hình.
5. Trước khi xác nhận: đồng hồ "— s"; Adjust, Save / Next và các ô nội dung khóa với chữ "Chờ bạn xác nhận tên sản phẩm…".

**Kịch bản ngoại lệ:**
* **AF1 (Tên rỗng):** dấu tích khóa.
* **AF2 (Tên chứa tên brand):** cảnh báo vàng "Tên chứa tên thương hiệu <brand>", vẫn cho xác nhận.
* **AF3 (Tên đã đổi so với đề xuất):** sau khi xác nhận hiện hộp hỏi "Tên đã đổi. Sinh lại nội dung theo tên mới?" với "Giữ nội dung" (mặc định) và "Sinh lại". "Sinh lại" chạy lại prompt 2.1 với tên mới (nền, có vòng quay); đồng hồ bắt đầu khi có kết quả. Lỗi AI thì giữ nội dung cũ và báo lỗi.

**Acceptance criteria:**
```gherkin
Scenario: Xác nhận tên rồi bắt đầu đếm giờ
  Given Review đang ở bước tên sản phẩm
  Then đồng hồ hiển thị "— s"
  When người dùng bấm dấu tích xác nhận tên
  Then đồng hồ hiển thị "60s" và bắt đầu đếm ngược
  And các nút "Adjust" và "Save / Next" được mở

Scenario: Tạo slug từ tên
  When người dùng xác nhận tên "Máy rửa chén băng chuyền"
  Then dòng slug hiển thị "may-rua-chen-bang-chuyen"
```

## FRD-REV-03. Nội dung tiếng Việt: từ khóa, mô tả ngắn, nội dung
**Overview:** Duyệt và sửa nội dung SEO bản tiếng Việt.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Đã xác nhận tên.

**Kịch bản chính:**
1. Các trường: **Keyword** (bộ đếm "n / <keyword_count> từ khóa", đỏ khi khác), **Short description** (bộ đếm "n / <short_desc_limit> ký tự", đỏ khi vượt), **Content** (HTML có bảng thông số, công tắc "Xem trước" / "Mã HTML").
2. Người dùng đối chiếu với PDF và sửa trực tiếp. Không có nút Prompt ở MVP.
3. Đồng hồ vẫn chạy cho đến khi Save / Next hoặc hết giờ.

**Kịch bản ngoại lệ:**
* **AF1 (Số từ khóa khác cấu hình):** báo đỏ (xử lý khi lưu ở FRD-REV-08 AF3).
* **AF2 (Mô tả ngắn vượt giới hạn):** báo đỏ số ký tự dư.
* **AF3 (HTML lỗi thẻ):** cảnh báo vàng "HTML có thẻ chưa đóng".

**Acceptance criteria:**
```gherkin
Scenario: Báo sai số từ khóa
  Given cấu hình số từ khóa là 10
  When ô Keyword có 9 từ khóa
  Then bộ đếm hiển thị "9 / 10 từ khóa" màu đỏ
```

## FRD-REV-08. Đồng hồ, Adjust, Save / Next, hết giờ
**Overview:** Giới hạn thời gian đối chiếu mỗi sản phẩm và chuyển sang sản phẩm kế.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Đã xác nhận tên.
**Post-conditions:** Sản phẩm `REVIEWED`, Review chuyển sang sản phẩm kế.

**Kịch bản chính:**
1. Đồng hồ đếm ngược mỗi giây theo `review_timer_seconds`, kèm thanh tiến độ.
2. **Adjust** tạm dừng; bấm lần nữa để tiếp tục.
3. **Save / Next**: lưu `product_contents(vi)` (`reviewed_at`), đặt `REVIEWED`, chuyển sang sản phẩm kế trong hàng đợi, đồng hồ đặt lại; toast "<Model> đã duyệt. Chuyển sang <Model kế>" hoặc "Hết hàng đợi".
4. **Hết giờ** theo cấu hình: (a) nếu tên đã xác nhận thì tự lưu và sang sản phẩm kế; (b) dừng chờ.
5. Chọn sản phẩm khác ở hàng đợi: sản phẩm đang duyệt **không** chuyển sang `REVIEWED` (nội dung đã sửa đã được lưu, xem AF4); sản phẩm mới bắt đầu từ bước tên.

> **Quyết định (28/11/2026):** giữ **tự duyệt** khi hết giờ (bước 4a). Mỗi lần tự duyệt do hết giờ ghi một dòng `onboarding_logs` (`stage = REVIEW`, `status = WARNING`, message "Tự duyệt do hết giờ").

**Kịch bản ngoại lệ:**
* **AF1 (Lỗi ghi database):** không đổi trạng thái, giữ dữ liệu đang nhập, báo lỗi.
* **AF2 (Ngăn rời trang):** rời Review khi có thay đổi chưa lưu thì hỏi xác nhận.
* **AF3 (Còn cảnh báo đỏ lúc bấm Save / Next):** hỏi "Còn cảnh báo, vẫn lưu?"; hết giờ tự lưu thì lưu kèm `WARNING`.
* **AF4 (Lưu ngay khi sửa):** mỗi lần sửa xong một ô (bấm ra ngoài), nội dung được **lưu thật** vào `product_contents(vi)`, không có bản nháp riêng. Trạng thái chỉ đổi sang `REVIEWED` khi Save / Next hoặc hết giờ. Chuyển sản phẩm hay tải lại trang không mất phần đã sửa.

**Acceptance criteria:**
```gherkin
Scenario: Hết giờ tự lưu khi đã xác nhận tên
  Given tên đã xác nhận và cấu hình "Chỉ chuyển sang sản phẩm kế nếu tên đã được xác nhận"
  When đồng hồ về 0
  Then sản phẩm chuyển sang "Đã duyệt"
  And Review chuyển sang sản phẩm kế
  And nhật ký có dòng cảnh báo "Tự duyệt do hết giờ"

Scenario: Không tự chuyển khi chưa xác nhận tên
  Given tên chưa được xác nhận
  Then đồng hồ không chạy
  And sản phẩm không tự chuyển

Scenario: Adjust tạm dừng
  When người dùng bấm "Adjust"
  Then đồng hồ đứng yên
  When người dùng bấm lần nữa
  Then đồng hồ tiếp tục đếm
```

---

# PHẦN F: PUBLISH

## FRD-PUB-01. Danh sách và bộ lọc
**Overview:** Xem và quản lý trạng thái đăng.
**Vai trò:** Nhân viên marketing.

**Kịch bản chính:**
1. Đầu trang: tên brand, trạng thái phiên CMS ("CMS: m2mstore · chưa đăng nhập" / "phiên đăng nhập hợp lệ") và nút "▶ Đăng n sản phẩm sẵn sàng".
2. Thẻ lọc kèm số lượng: Tất cả, Sẵn sàng đăng (`IMAGE_SYNCED`), Đang đăng, CMS lỗi, Đã đăng.
3. Bảng: Model, Product, Danh mục, Trạng thái CMS (một chip), Đăng lúc, Bài viết (liên kết `#id ↗ m2mstore.vn`), Hành động (Đăng CMS, Dừng, Thử lại CMS, Xem trên web).
4. "▶ Đăng n sản phẩm sẵn sàng" đưa mọi sản phẩm `IMAGE_SYNCED` của brand vào **hàng đợi đăng**; bot đăng lần lượt từng sản phẩm.

**Kịch bản ngoại lệ:**
* **AF1 (Không có sản phẩm sẵn sàng):** "Chưa có sản phẩm sẵn sàng".
* **AF2 (Bấm đăng khi đang có sản phẩm đăng):** sản phẩm được thêm vào cuối hàng đợi; toast "Đã thêm vào hàng đợi (vị trí n)".
* **AF3 (Tên danh mục không có trên CMS):** bước `CATEGORY` lỗi, sản phẩm `CMS_FAIL` (FRD-CAT-02 AF2); sửa tên danh mục rồi bấm "Thử lại CMS".

**Acceptance criteria:**
```gherkin
Scenario: Không có sản phẩm sẵn sàng
  Given không có sản phẩm "Đã gắn ảnh"
  When người dùng bấm "Đăng sản phẩm sẵn sàng"
  Then hiện thông báo "Chưa có sản phẩm sẵn sàng"
```

## FRD-PUB-02. Đăng bản tiếng Việt (6 bước)
**Overview:** Bot đăng nhập CMS, điền form, chọn danh mục và lưu bản tiếng Việt. MVP **chưa điền thuộc tính** trên CMS (giai đoạn 2).
**Vai trò:** Hệ thống (Playwright).

**Pre-conditions:** Sản phẩm `IMAGE_SYNCED`; tài khoản CMS đã cấu hình; sản phẩm có danh mục (tên đúng chữ như CMS) hoặc "Chưa phân loại".
**Post-conditions:** `product_publications(vi)` `PUBLISHED`, có `cms_product_id`, `cms_url`; `products.status = PUBLISHED`.

**Kịch bản chính:**
| Bước | Khóa `failed_step` | Nhãn trên panel | Việc làm |
| :--- | :--- | :--- | :--- |
| 1 | `LOGIN_FIND` | Đăng nhập CMS và tìm sản phẩm | Đăng nhập `https://m2mstore.vn/admin/login`, đóng pop-up. **Đã có `cms_url`/`cms_product_id` (từ lần đăng trước): mở thẳng sản phẩm đó để cập nhật.** Chưa có: **tìm theo tên tiếng Việt** (CMS không tìm được theo slug; ô "Nhập từ khóa..." của danh sách), chỉ nhận link có chữ **khớp hoàn toàn** tên (bỏ khoảng trắng thừa, không phân biệt hoa thường). Không thấy: mở form "Tạo sản phẩm". Thấy đúng một: mở để **cập nhật**, ghi `cms_product_id`/`cms_url`. |
| 2 | `FILL_BASIC` | Điền tên, keywords, slug | Điền `seo_title`, `seo_keywords`, `slug` |
| 3 | `CATEGORY` | Chọn danh mục | Gõ tên danh mục vào ô "Thể Loại", chọn khi khớp đúng một kết quả (FRD-CAT-02); "Chưa phân loại" thì bỏ qua kèm cảnh báo |
| 4 | `FILL_CONTENT` | Dán mô tả và bảng HTML | Mô tả ngắn vào khung mô tả (CKEditor); chuyển "Mã HTML" ở khung chi tiết rồi dán `full_content_html` |
| 5 | `UPLOAD_IMAGES` | Tải ảnh Thumbnail và Gallery | Thumbnail vào ô ảnh đại diện, Gallery vào album, theo `sort_order`, tên file `published_filename` |
| 6 | `SAVE_VI` | Lưu bản tiếng Việt | Bấm lưu, chờ phản hồi thành công, **ghi ngay** `cms_product_id`, `cms_url`, `published_at` |

Panel chạy hiện "Bước n / 6", trạng thái từng bước (chưa tới / đang chạy / xong / lỗi / bỏ qua) và khung "Nhật ký" có giờ. "Dừng" dừng sau bước đang chạy (sản phẩm về `IMAGE_SYNCED` nếu chưa tới bước 6).

> **Đã chốt (29/11/2026):** mỗi bước lưu bằng **khóa chữ**. Giai đoạn 2 chèn thêm `ATTRIBUTES` (sau `CATEGORY`), `SWITCH_EN`, `FILL_EN`, `SAVE_EN` mà không đổi nghĩa dữ liệu cũ.

**Kịch bản ngoại lệ:**
* **AF1 (Đăng nhập thất bại):** lỗi bước 1; "Sai tài khoản hoặc mật khẩu CMS, kiểm tra Settings".
* **AF2 (Không tìm thấy phần tử trên form trong 30 giây):** lỗi bước tương ứng, ghi `failed_step`, `last_error`, lưu ảnh chụp và Playwright trace vào `storage/errors/` (NFR-07).
* **AF3 (Pop-up bất thường):** thử đóng; không được thì lỗi bước hiện tại.
* **AF4 (CMS không phản hồi thành công sau khi lưu):** lỗi bước 6, không ghi `PUBLISHED`.
* **AF5 (Tìm theo tên thấy nhiều sản phẩm khớp hoàn toàn):** không đoán; lỗi bước 1 "Có n sản phẩm trùng tên trên CMS, cần xử lý tay".
* **AF6 (Captcha hoặc kiểm tra người dùng):** bot không né; lỗi bước hiện tại "CMS yêu cầu xác minh, hãy đăng thủ công hoặc thử lại sau".

**Acceptance criteria:**
```gherkin
Scenario: Đăng bản tiếng Việt thành công
  Given sản phẩm "SK-2080" ở "Đã gắn ảnh"
  When bot hoàn thành bước 6
  Then "product_publications" bản VI là "PUBLISHED" và có "cms_url"
  And sản phẩm ở "Đã đăng"

Scenario: Thử lại không tạo trùng sản phẩm
  Given lần chạy trước đã lưu "SK-2080" trên CMS nhưng chưa ghi vào database
  When bot chạy lại bước 1
  Then bot tìm thấy sản phẩm có tên của "SK-2080"
  And mở sản phẩm đó để cập nhật thay vì tạo mới

Scenario: Lỗi đăng nhập
  Given mật khẩu CMS sai
  When bot chạy bước 1
  Then bước 1 báo lỗi
  And sản phẩm chuyển sang "CMS lỗi"
```

## FRD-PUB-04. Lỗi đăng và thử lại
**Overview:** Hiển thị lỗi rõ ràng và thử lại đúng chỗ.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Sản phẩm `CMS_FAIL`.

**Kịch bản chính:**
1. Thẻ lỗi hiện: Model, bước lỗi ("Bước 5: Tải ảnh Thumbnail và Gallery"), thông báo lỗi, thời điểm, liên kết "Xem log đầy đủ" (mở thư mục `storage/errors/...` của lần lỗi).
2. Người dùng bấm "Thử lại CMS".
3. Bot chạy lại **từ bước 1** (đăng nhập, mở lại theo `cms_url` hoặc tìm theo tên); vì bước 1 tìm sản phẩm có sẵn nên không tạo trùng.

**Kịch bản ngoại lệ:**
* **AF1 (Lỗi lặp lại 3 lần liên tiếp):** thẻ lỗi gợi ý "Đã lỗi 3 lần, hãy xem log hoặc đăng thủ công".

**Acceptance criteria:**
```gherkin
Scenario: Thử lại sau khi lỗi tải ảnh
  Given sản phẩm "SK-2080" lỗi ở bước "UPLOAD_IMAGES" và CMS đã có bản nháp sản phẩm
  When người dùng bấm "Thử lại CMS"
  Then bot mở sản phẩm có sẵn trên CMS thay vì tạo mới
```

## FRD-PUB-05. Xem trên web
**Overview:** Mở nhanh trang sản phẩm trên m2mstore.vn.

**Kịch bản chính:** Với sản phẩm đã đăng, "Xem trên web" (List, Publish) hoặc liên kết ở cột Bài viết mở `cms_url` ở tab mới.

**Kịch bản ngoại lệ:**
* **AF1 (Chưa có `cms_url`):** nút mờ.

---

# PHẦN G: HELP

## FRD-HELP-01. Hướng dẫn tĩnh
**Overview:** Trang hướng dẫn chỉ đọc cho người dùng mới. Video, ghi chú sửa được: giai đoạn 3.

**Kịch bản chính:**
1. Cột trái là mục lục: Bắt đầu nhanh, Quy trình 4 bước, Xử lý lỗi thường gặp, Sao lưu dữ liệu.
2. Nội dung lấy từ file Markdown đi kèm ứng dụng (`ui/help/*.md`), sửa bằng cách sửa file.
3. "Quy trình 4 bước": Nhập liệu (thêm brand, nạp catalog, nhập Link hoặc Model + trang, dải ảnh), Chạy GĐ1 và AI, Review, Gắn ảnh và Publish.
4. "Sao lưu dữ liệu": vị trí `rpa_store.db`, `storage/backups/`, và nhắc người dùng tự sao lưu thư mục `storage/`.

---

# PHẦN H: YÊU CẦU PHI CHỨC NĂNG (ÁP DỤNG CHO MVP)

> Các con số là **mục tiêu đề xuất**; chốt lại sau khi đo thời gian làm tay ở Giai đoạn 0.

| Mã | Chủ đề | Yêu cầu ở MVP |
| :--- | :--- | :--- |
| **NFR-01** | Người dùng và môi trường | Một máy Windows 10/11, **một người dùng**, Chrome cài sẵn. Ứng dụng chạy cục bộ (NiceGUI), không đăng nhập ứng dụng. |
| **NFR-02** | Phản hồi giao diện | Lọc, sửa ô, chuyển tab dưới 300 ms; List mượt với 1.000 dòng. Tác vụ nặng chạy nền. |
| **NFR-03** | Thời gian xử lý | Cắt trang PDF dưới 5 giây mỗi sản phẩm. Mỗi lần gọi AI chờ tối đa 60 giây, thử lại tối đa 3 lần (chờ tăng dần) khi 429/503. Đăng một sản phẩm bản VI dưới 3 phút. Giải nén gói 500 MB dưới 2 phút. |
| **NFR-04** | Ổn định bot CMS | Không ngủ cố định; chờ theo điều kiện, tối đa 30 giây mỗi bước. Mọi selector trong Page Object `cms_pages.py`. **Một trình duyệt CMS tại một thời điểm.** Không né captcha. |
| **NFR-05** | Sao lưu | Tự sao lưu `rpa_store.db` lần đầu mở ứng dụng mỗi ngày (SQLite backup API) vào `storage/backups/`, giữ 14 bản. |
| **NFR-06** | Nhật ký | `logs/app.log` xoay vòng (10 MB × 5) và bảng `onboarding_logs`. **Không** ghi API Key, mật khẩu, nội dung `.env`. |
| **NFR-07** | Ảnh và trace khi lỗi | Bước CMS lỗi: ảnh chụp màn hình và Playwright trace vào `storage/errors/{product_id}/{thời điểm}/`, giữ 30 ngày. |
| **NFR-08** | Bảo mật | Bí mật chỉ trong `.env` (đã trong `.gitignore`); `.env.example` chỉ giá trị mẫu; giao diện che bằng `*`. |
| **NFR-09** | Toàn vẹn khi sự cố | Tắt máy giữa chừng không hỏng dữ liệu (WAL, transaction). Khi mở lại, sản phẩm chạy dở giữ trạng thái trước bước đó. |
| **NFR-10** | Kiểm thử | Unit test: tách dải trang và dải ảnh, lấy số từ tên file, tạo slug, kiểm tra đầu ra AI, chuyển trạng thái, import Excel, giải nén an toàn, so khớp nhãn danh mục (đúng một kết quả). Thử luồng CMS bằng tay trên sản phẩm nháp sau mỗi lần đổi selector. |

---

## Phụ lục A: Thông điệp cố định (MVP)
| Ngữ cảnh | Thông điệp |
| :--- | :--- |
| Lưu CMS / API | "Lưu thành công" |
| Lưu cấu hình Review | "Đã lưu cấu hình Review" |
| Thiếu ảnh khi gắn | "<Model>: thiếu ảnh số x, hãy nạp thêm trong Thư viện" |
| Catalog trùng | "File này đã có trong thư viện (trùng nội dung), không nạp lại" |
| Xóa catalog đang dùng | "Còn n sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước" |
| Xóa gói đang dùng | "Gói đang dùng, hãy chọn gói khác trước khi xóa" |
| Thêm ảnh vào gói | "Đã thêm n ảnh vào gói “x”" |
| Nạp `.rar` | "Chưa hỗ trợ .rar, hãy nén lại thành .zip" |
| Chưa có API Key | "Chưa có API Key, kiểm tra Settings" |
| Duyệt xong | "<Model> đã duyệt. Chuyển sang <Model kế>" |
| Đăng xong | "<Model> đã đăng bản tiếng Việt" |
| Tạo danh mục | "Đã tạo danh mục “x”" |
| Tạo danh mục trùng | "Danh mục đã tồn tại" |
| Không khớp danh mục trên CMS | "Không tìm thấy đúng một danh mục “x” trên CMS (thấy n kết quả)" |
| Import sai tên cột | "Thiếu cột: ..." |
| Trùng slug trên CMS | "Có n sản phẩm trùng slug trên CMS, cần xử lý tay" |
| Hàng đợi rỗng | "None" / "Không còn sản phẩm nào cần duyệt" |

## Phụ lục B: Việc phải xong ở Giai đoạn 0 (trước khi code MVP)
1. **Đổi mật khẩu CMS** (mật khẩu cũ từng nằm trong lịch sử git).
2. ~~**Codegen luồng đăng bản VI**~~ **XONG 29/11/2026, kết quả ở `CMS_SELECTORS.md`.** (yêu cầu gốc: codegen luồng đăng bản VI trên một sản phẩm thử, có cả bước tìm sản phẩm theo tên và mở để cập nhật, và **bước chọn "Thể Loại"** (gõ tìm, chọn, bỏ danh mục cũ); ghi lại selector cho `cms_pages.py`.
2a. **Lập danh sách tên "Thể Loại"** đang có trên CMS (chép tay) để tạo danh mục trong app **đúng chữ** (tên danh mục = nhãn CMS, không có ô ghép riêng).
3. **Hỏi quản trị m2mstore** CMS có API hoặc import CSV/Excel không (nếu có thì bền hơn điền form).
4. **Đo mốc:** thời gian làm tay 5 sản phẩm hiện nay.

## Phụ lục C: Câu hỏi còn mở ảnh hưởng MVP
1. Giới hạn dung lượng nạp (đang đề xuất: PDF 200 MB; zip 500 MB, giải nén 1 GB, 2.000 file).
2. ~~CMS tìm theo slug hay tên?~~ **Đã chốt (29/11/2026, codegen):** chỉ tìm được theo **tên**, không theo slug. Sau "Cập nhật" trang **không chuyển đi** và sản phẩm **không bị ẩn**; dấu hiệu thành công là thông báo "Sản phẩm đã được lưu.". Rủi ro còn lại: đổi tên sau khi đăng nhưng chưa có `cms_url` thì lần tìm theo tên không thấy và có thể tạo trùng; vì vậy luôn ghi `cms_url` ngay sau lần lưu đầu.
3. ~~Số danh mục mỗi sản phẩm~~ **Đã chốt (29/11/2026):** mỗi sản phẩm **một** danh mục (`products.category_id`).
4. ~~Danh mục theo brand~~ **Đã chốt (29/11/2026):** danh mục **dùng chung mọi brand**, không cần danh mục riêng từng brand.
