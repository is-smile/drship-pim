# FRD: YÊU CẦU CHỨC NĂNG CHI TIẾT
## Dự án: SmartPost RPA (HoReCa Content Automation)

> **Phiên bản 1.0.** Dựa trên mockup và prototype đã chốt (artifact: https://claude.ai/artifact/8TQ4BJmuwoXnToKt1kuWZK, mở Play → "PROTOTYPE bấm được").
> Tài liệu đi kèm: `docs/SYSTEM_ARCHITECTURE.md` (mã tính năng F-x.x), `docs/DATABASE_SCHEMA.md` (bảng và trạng thái), `docs/UI_SPEC.md` (bố cục, thành phần, thông điệp).

---

## 0. Quy ước chung

### 0.1. Vai trò (Actor)
| Vai trò | Mô tả |
| :--- | :--- |
| **Nhân viên marketing** | Duyệt nội dung, chọn prompt, gán danh mục, đăng CMS |
| **Cộng tác viên nhập liệu** | Nhập danh sách sản phẩm, tìm và thay thế, nạp catalog và ảnh |
| **Quản trị** | Cấu hình tài khoản CMS, API Key, prompt (trên thực tế thường cùng người với nhân viên marketing) |

### 0.2. Thuật ngữ
| Thuật ngữ | Nghĩa |
| :--- | :--- |
| **Brand** | Thương hiệu, mỗi brand một "bảng tính" trong List |
| **Catalog** | File PDF tổng của hãng. Một brand có nhiều catalog, một catalog mặc định |
| **Gói ảnh** | Tập ảnh nạp từ một file `.zip`/`.rar`. Một brand có nhiều gói, một gói "Đang dùng" |
| **Dải ảnh** | Chuỗi như `1-3, 5`, tham chiếu **số thứ tự** của ảnh trong gói |
| **Số thứ tự ảnh** | Số đầu tiên trong tên file (`Design 5.png` → 5) |
| **Nhóm prompt** | 1 tên sản phẩm; 2 nội dung đầy đủ; 3 thuộc tính và danh mục; 4 nội dung khác |
| **Biến thể** | Phiên bản của prompt trong nhóm 1-3 (1.1, 1.2...). Đúng một biến thể "Đang dùng" mỗi nhóm |
| **Bản VI / EN** | Hai bộ nội dung riêng; bản EN đăng tại `https://m2mstore.vn/en/` |

### 0.3. Trạng thái sản phẩm
`PENDING` → `RAW_EXTRACTED` → `AI_GENERATED` → **`REVIEWED`** → `IMAGE_SYNCED` → `PUBLISHED`; nhánh lỗi `AI_FAIL` (quay về `RAW_EXTRACTED`) và `CMS_FAIL` (quay về `IMAGE_SYNCED`). Chip hiển thị: Chờ xử lý, Đã lấy dữ liệu, AI lỗi, AI đã sinh, Đã duyệt, Đã gắn ảnh, CMS lỗi, Đã đăng.

### 0.4. Quy tắc chung
* **GR-1.** Mọi tác vụ chậm (cào, gọi AI, giải nén, Playwright) chạy nền; giao diện không bị khóa.
* **GR-2.** Thông báo ngắn (toast) hiện khoảng 2,6 giây ở giữa dưới màn hình; thông báo lỗi nêu nguyên nhân và việc cần làm.
* **GR-3.** API Key, user và mật khẩu CMS chỉ lưu trong `.env`; không bao giờ ghi vào database hay hiện rõ sau khi lưu.
* **GR-4.** AI không bao giờ được đưa **tên thương hiệu gốc** vào tên sản phẩm, từ khóa hay mô tả (qua biến `{brand_name}` trong prompt).
* **GR-5.** AI chỉ chọn danh mục trong danh sách danh mục người dùng đã tạo.
* **GR-6.** Cách đăng: **luôn lưu bản tiếng Việt trước, rồi mới chuyển sang bản tiếng Anh.**
* **GR-7.** Không có thay đổi dữ liệu nào bị mất khi tải lại trang, vì mọi bước ghi ngay vào SQLite.

### 0.5. Bảng truy vết
| Màn hình | Mục FRD | Mã tính năng |
| :--- | :--- | :--- |
| Toàn hệ thống | FRD-GEN-01, 02 | F-5.1, F-5.2 |
| List | FRD-LIST-01..07 | F-1.1..1.3, F-3.2..3.4, F-5.3 |
| Quản lý danh mục | FRD-CAT-01..03 | F-5.7, F-4.3 |
| Thư viện | FRD-LIB-01..06 | F-1.4, F-3.1 |
| Settings | FRD-SET-01..05 | F-2.8, F-2.9, F-5.4, F-5.5 |
| Review | FRD-REV-01..08 | F-2.1..2.8, F-5.6 |
| Publish | FRD-PUB-01..05 | F-4.1..4.8 |
| Help | FRD-HELP-01 | F-5.8 |

### 0.6. Giai đoạn triển khai
Mỗi mục FRD có dòng **Giai đoạn** ngay dưới tiêu đề. Mỗi giai đoạn tự dùng được; chi tiết lộ trình ở `docs/SYSTEM_ARCHITECTURE.md` mục 5. Bản FRD chỉ gồm phạm vi giai đoạn 1: `docs/mvp/FRD_MVP.md`.

| Giai đoạn | Phạm vi | Mục FRD |
| :--- | :--- | :--- |
| **MVP** | SQLite thay Excel; List (bảng, nút hành động, dải ảnh, thiếu ảnh); Thư viện (catalog, nạp `.zip`, xem trước); Review bản VI (xác nhận tên, đồng hồ, Save / Next, dùng prompt đang dùng); Publish bản VI; Settings tab CMS/API Key và Cấu hình Review | GEN-01, 02; LIST-01, 02, 05, 06, 07; LIB-01..06; SET-01, 02; REV-01, 02, 03, 08; PUB-01, 02, 04, 05 |
| **2** | Bản English (dịch máy) và đăng bước 7-9; danh mục (gán hàng loạt, quản lý, ghép nhãn CMS); thuộc tính; Find & Replace | LIST-03, 04; CAT-01..03; REV-04, 05; PUB-03 |
| **3** | Biến thể prompt và ngăn kéo Prompt; Settings → Prompt; nội dung nhóm 4; `.rar`; xem trước trang PDF; nhiều nhà cung cấp LLM; Help sửa được | SET-03, 04, 05; REV-06, 07; HELP-01 |

### 0.7. Quyết định đã chốt (28/11/2026)
| Chủ đề | Quyết định |
| :--- | :--- |
| Dịch máy bản English | **Google Cloud Translation API** với `format=html` (giữ nguyên thẻ HTML), không dùng LLM |
| Hết giờ ở Review | **Giữ tự duyệt**: hết giờ và tên đã xác nhận thì lưu thành `REVIEWED` và sang sản phẩm kế (FRD-REV-08) |
| Phạm vi MVP | Như bảng 0.6 |
| Đăng trùng khi thử lại | Bot **tìm sản phẩm theo slug trước khi tạo** (FRD-PUB-02) |

---

# PHẦN A: TOÀN HỆ THỐNG

## FRD-GEN-01. Máy trạng thái sản phẩm
**Giai đoạn:** MVP
**Overview:** Mỗi sản phẩm đi qua các trạng thái cố định; chỉ các chuyển tiếp hợp lệ mới được phép.
**Vai trò:** Hệ thống.

**Pre-conditions:** Sản phẩm tồn tại.
**Post-conditions:** `products.status` phản ánh đúng bước đã hoàn thành, `updated_at` được cập nhật, một dòng `onboarding_logs` được ghi.

**Kịch bản chính:**
1. Sản phẩm mới tạo ở `PENDING`.
2. Chạy Giai đoạn 1 thành công → `RAW_EXTRACTED`.
3. Chạy AI thành công → `AI_GENERATED`; sản phẩm vào hàng đợi Review.
4. Người dùng duyệt (Save / Next, hoặc hết giờ khi đã xác nhận tên) → `REVIEWED`.
5. Gắn ảnh thành công (dải ảnh đủ trong gói đang dùng) → `IMAGE_SYNCED`.
6. Đăng thành công mọi bản cần đăng → `PUBLISHED`.

**Kịch bản ngoại lệ:**
* **AF1 (Lỗi AI):** tại bước 3, nếu gọi AI lỗi → `AI_FAIL`.
* **AF2 (Lỗi CMS):** tại bước 6, nếu một bản đăng lỗi → `CMS_FAIL`.
* **AF3 (Thiếu ảnh):** tại bước 5, nếu dải ảnh chưa đủ, trạng thái giữ `REVIEWED` (xem FRD-LIST-06).

**Acceptance criteria:**
```gherkin
Scenario: Không cho nhảy cóc trạng thái
  Given sản phẩm đang ở trạng thái "PENDING"
  When hệ thống nhận lệnh đăng CMS
  Then lệnh bị từ chối
  And trạng thái vẫn là "PENDING"
```

## FRD-GEN-02. Thử lại độc lập từng bước
**Giai đoạn:** MVP
**Overview:** Lỗi ở bước nào thì chỉ chạy lại bước đó, không lặp công và không tốn token vô ích.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Sản phẩm ở `AI_FAIL` hoặc `CMS_FAIL`.
**Post-conditions:** Sản phẩm chạy lại đúng bước lỗi.

**Kịch bản chính:**
1. Người dùng nhấn "Thử lại AI" (List) hoặc "Thử lại CMS" (List hoặc Publish).
2. `AI_FAIL`: hệ thống chạy lại AI từ dữ liệu thô đã có (không cào lại).
3. `CMS_FAIL`: hệ thống chỉ chạy các bản `product_publications` chưa `PUBLISHED`.

**Kịch bản ngoại lệ:**
* **AF1 (Bản VI đã đăng, bản EN lỗi):** thử lại chỉ chạy bước 7-9 của luồng đăng, không đăng lại bản VI.

**Acceptance criteria:**
```gherkin
Scenario: Thử lại CMS không đăng trùng
  Given sản phẩm "SK-2090" có bản VI "PUBLISHED" và bản EN "FAILED"
  When người dùng nhấn "Thử lại CMS"
  Then hệ thống chỉ chạy các bước đăng bản English
  And không tạo thêm sản phẩm tiếng Việt trên CMS
```

---

# PHẦN B: MÀN HÌNH LIST

## FRD-LIST-01. Bảng sản phẩm của brand
**Giai đoạn:** MVP
**Overview:** Hiển thị và sửa trực tiếp danh sách sản phẩm của brand đang chọn.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Có ít nhất một brand.
**Post-conditions:** Người dùng xem được và sửa được các ô cho phép; thay đổi lưu ngay.

**Kịch bản chính:**
1. Người dùng mở tab List.
2. Cột trái hiển thị danh sách brand; brand đang chọn mở rộng, hiện: Tổng sản phẩm, Chờ duyệt, Đã đăng, Lỗi (AI / CMS), Danh mục đã tạo, Catalog PDF, Ảnh Canva đã nạp.
3. Bảng bên phải hiển thị các cột: ô chọn, Link, Page, Model, Image, Danh mục, Product, Status, Hành động.
4. Người dùng gõ vào ô lọc "Lọc theo model, tên sản phẩm, trạng thái…" để lọc dòng.
5. Người dùng bấm vào ô Link, Page, Model, Image, Product hoặc Danh mục để sửa trực tiếp; kết thúc bằng Enter hoặc bấm ra ngoài thì lưu.
6. Thanh dưới bảng hiện "Đã chọn x / y dòng".

**Kịch bản ngoại lệ:**
* **AF1 (Brand chưa có sản phẩm):** bảng trống, hiện gợi ý "Thêm sản phẩm hoặc Import Excel".
* **AF2 (Giá trị không hợp lệ):** ô Page hoặc Image sai cú pháp (chỉ nhận số, dấu `-`, dấu `,`) thì viền đỏ và không lưu.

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
**Giai đoạn:** MVP
**Overview:** Tạo bảng tính mới cho một brand và nhập sản phẩm vào bảng.
**Vai trò:** Nhân viên marketing, Cộng tác viên nhập liệu.

**Pre-conditions (brand mới):** Brand đó chưa tồn tại.
**Post-conditions:** Brand trống được tạo; sản phẩm mới ở `PENDING`.

**Kịch bản chính (thêm brand):**
1. Người dùng nhấn nút dấu cộng cạnh tiêu đề "Brand".
2. Một thanh nhập hiện ra với tên mặc định "Name" và con trỏ nhấp nháy.
3. Người dùng gõ tên brand rồi nhấn Enter hoặc bấm ra ngoài. Nếu không gõ gì thì giữ tên "Name".
4. Brand mới được tạo với các cột mặc định Link, Page, Model, Image, Danh mục, Product, Status; các số liệu đếm đều bằng 0.

**Kịch bản chính (thêm sản phẩm):**
1. Người dùng nhấn "+ Thêm sản phẩm". Một dòng trống thêm vào bảng ở `PENDING`.
2. Người dùng điền Link hoặc (Model và Page), và Image.

**Kịch bản chính (Import Excel):**
1. Người dùng nhấn "Import Excel" và chọn file `.xlsx`.
2. Hệ thống đọc các cột Link, Page, Model, Image, Product và tạo các dòng `PENDING`.

**Kịch bản ngoại lệ:**
* **AF1 (Đã có brand chưa đổi tên "Name"):** tại bước 3, brand mới có tên "Name" + số tăng dần ("Name1", "Name2", ...).
* **AF2 (Trùng tên brand):** từ chối và báo "Brand đã tồn tại".
* **AF3 (Excel sai định dạng):** báo cột nào thiếu, không nhập dòng nào.

**Acceptance criteria:**
```gherkin
Scenario: Đặt tên mặc định khi đã có brand "Name"
  Given đã tồn tại brand tên "Name"
  When người dùng nhấn dấu cộng rồi nhấn Enter mà không gõ tên
  Then brand mới có tên "Name1"
```

## FRD-LIST-03. Tìm và thay thế
**Giai đoạn:** 2 (Within "All" ở giai đoạn 3)
**Overview:** Tìm ký tự trong bảng, sáng viền dòng chứa ký tự và thay thế.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Ký tự cần tìm tồn tại trên bảng.
**Post-conditions:** Người dùng thấy được dòng chứa ký tự và thay đổi được ký tự.

**Kịch bản chính:**
1. Người dùng nhấn nút biểu tượng "Kính lúp".
2. Một hộp thoại nhỏ hiện ra gồm ô "Find:", ô "Replace with:", ô thả xuống "Within:" với lựa chọn **Current** (brand hiện tại) hoặc **All** (mọi brand), và các nút Replace All, Replace, Find Next, Close.
3. Người dùng nhập ký tự cần tìm và nhấn "Find Next".
4. Bảng cuộn đến dòng chứa ký tự và ký tự được tô sáng.
5. Người dùng nhập ký tự thay thế, chọn "Cột áp dụng" nếu cần (mặc định Model và Product; Link, Page, Image, Status không thay), rồi nhấn "Replace" (một chỗ) hoặc "Replace All (n)" (tất cả chỗ tìm thấy). Dòng kết quả hiện "Tìm thấy n dòng · đang ở i / n".

**Kịch bản ngoại lệ:**
* **AF1 (Không tồn tại ký tự):** tại bước 3, hiện dòng chữ nhỏ "Không tồn tại".
* **AF2 (Ô được thay thuộc cột không cho sửa):** bỏ qua ô đó, báo số ô đã bỏ qua.

**Acceptance criteria:**
```gherkin
Scenario: Không tìm thấy
  When người dùng nhập "zzz" vào ô Find và nhấn "Find Next"
  Then hộp thoại hiển thị "Không tồn tại"

Scenario: Thay thế tất cả trong brand hiện tại
  Given "Within" là "Current" và ký tự "Suzumo" xuất hiện ở 3 dòng
  When người dùng nhập "Brand A" vào ô Replace with và nhấn "Replace All"
  Then cả 3 dòng đều được thay thế
```

## FRD-LIST-04. Chọn nhiều dòng và gán danh mục hàng loạt
**Giai đoạn:** 2
**Overview:** Gán một danh mục cho nhiều sản phẩm cùng lúc; người dùng có thể tạo danh mục ngay trong lúc gán.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Có ít nhất một dòng.
**Post-conditions:** Các dòng đã chọn mang danh mục mới.

**Kịch bản chính:**
1. Người dùng đánh dấu ô chọn ở một hoặc nhiều dòng.
2. Một thanh hiện ra trên bảng: "Đã chọn n dòng", nút "Danh mục: <tên> ▾", nút "Áp dụng cho n dòng", nút "Bỏ chọn".
3. Người dùng bấm nút "Danh mục" để mở menu "Danh mục bạn đã tạo".
4. Người dùng chọn một danh mục, hoặc gõ tên vào ô "Tên danh mục mới…" và bấm "+ Tạo" để tạo và chọn luôn.
5. Người dùng bấm "Áp dụng cho n dòng".
6. Cột Danh mục của các dòng được cập nhật, các dòng bỏ chọn, hiện toast "Đã gán danh mục “x” cho n dòng".
7. Cuối menu có mục "Quản lý danh mục (đổi tên, xóa, khớp CMS)…" mở FRD-CAT-01.

**Kịch bản ngoại lệ:**
* **AF1 (Tên danh mục trùng):** tại bước 4, báo "Danh mục đã tồn tại", không tạo thêm.
* **AF2 (Tên rỗng):** tạo tên tự động "Danh mục mới n".
* **AF3 (Không chọn dòng nào):** thanh hàng loạt không hiện.

**Acceptance criteria:**
```gherkin
Scenario: Tạo và gán danh mục cho 2 dòng
  Given người dùng đã chọn 2 dòng
  When người dùng mở menu danh mục, gõ "Máy rửa chén", bấm "+ Tạo" và bấm "Áp dụng cho 2 dòng"
  Then cột Danh mục của 2 dòng hiển thị "Máy rửa chén"
  And hiện thông báo "Đã gán danh mục “Máy rửa chén” cho 2 dòng"
  And số "Danh mục đã tạo" ở thẻ brand tăng thêm 1
```

## FRD-LIST-05. Nút hành động theo trạng thái
**Giai đoạn:** MVP
**Overview:** Mỗi dòng có một nút hành động đẩy sản phẩm sang bước kế.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Dòng có dữ liệu đầu vào (Link, hoặc Model và Page).
**Post-conditions:** Trạng thái chuyển theo FRD-GEN-01.

**Bảng hành động:**
| Trạng thái | Nút | Hiệu ứng |
| :--- | :--- | :--- |
| `PENDING` | Chạy GĐ1 | Cào web (F-1.1) hoặc cắt trang từ catalog đã chọn (F-1.2); → `RAW_EXTRACTED` |
| `RAW_EXTRACTED` | Chạy AI | Gọi prompt nhóm 1, 2, 3 đang dùng; → `AI_GENERATED` hoặc `AI_FAIL` |
| `AI_FAIL` | Thử lại AI | Như "Chạy AI", không cào lại |
| `AI_GENERATED` | Mở Review | Chuyển sang màn Review với sản phẩm này |
| `REVIEWED` | Gắn ảnh | Xem FRD-LIST-06, 07; → `IMAGE_SYNCED` |
| `IMAGE_SYNCED` | Đăng CMS | Chuyển sang Publish và chạy đăng (FRD-PUB-02) |
| `CMS_FAIL` | Thử lại CMS | FRD-GEN-02 |
| `PUBLISHED` | Xem trên web | Mở link m2mstore.vn |

**Kịch bản chính:**
1. Người dùng bấm nút hành động của một dòng.
2. Hệ thống chạy nền, chip trạng thái cập nhật khi xong; hiện toast kết quả.
3. Khi Giai đoạn 1 dùng catalog: hệ thống dùng **catalog mặc định của brand** (hoặc catalog đã chọn ở ô Page) và cắt các trang trong dải `catalog_pages`.

**Kịch bản ngoại lệ:**
* **AF1 (Thiếu dữ liệu đầu vào):** báo "Dòng này chưa có Link hoặc Page", không chạy.
* **AF2 (Trang vượt số trang catalog):** báo "Catalog chỉ có N trang", không chạy.
* **AF3 (Brand chưa có catalog mà dòng cần catalog):** báo và mở Thư viện ở tab Catalog PDF.

**Acceptance criteria:**
```gherkin
Scenario: Chạy Giai đoạn 1 rồi AI
  Given dòng "SK-2030" ở "Chờ xử lý"
  When người dùng bấm "Chạy GĐ1"
  Then trạng thái đổi thành "Đã lấy dữ liệu" và nút đổi thành "Chạy AI"
  When người dùng bấm "Chạy AI"
  Then trạng thái đổi thành "AI đã sinh" và nút đổi thành "Mở Review"
```

## FRD-LIST-06. Dải ảnh và cảnh báo thiếu ảnh
**Giai đoạn:** MVP
**Overview:** Dải ảnh tham chiếu số thứ tự ảnh trong gói đang dùng; hệ thống báo khi còn thiếu.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Brand có ít nhất một gói ảnh "Đang dùng".
**Post-conditions:** Sản phẩm chỉ gắn ảnh khi dải ảnh khớp đủ.

**Kịch bản chính:**
1. Hệ thống tách dải ảnh: `"1-3, 5"` → `[1, 2, 3, 5]`.
2. Hệ thống đối chiếu với `pack_images.original_index` của gói đang dùng.
3. Nếu thiếu, dưới giá trị Image hiện chữ đỏ "thiếu ảnh 5" (liệt kê các số thiếu, cách nhau dấu phẩy).
4. Người dùng bấm "Gắn ảnh" ở dòng `REVIEWED`.
5. Nếu đủ ảnh: → `IMAGE_SYNCED`, hiện toast "đã gắn ảnh theo dải ...".

**Kịch bản ngoại lệ:**
* **AF1 (Thiếu ảnh):** tại bước 4, hệ thống **không đổi trạng thái**, hiện toast "<Model>: thiếu ảnh số x, hãy nạp thêm trong Thư viện" và mở Thư viện ở tab Kho ảnh.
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
**Giai đoạn:** MVP
**Overview:** Khi gắn ảnh, số nhỏ nhất là Thumbnail, các số còn lại là Gallery.
**Vai trò:** Hệ thống.

**Pre-conditions:** Dải ảnh đủ trong gói.
**Post-conditions:** `product_images` có một `THUMBNAIL` và các `GALLERY` với `sort_order` tăng dần theo số ảnh.

**Kịch bản chính:**
1. Hệ thống xác định số nhỏ nhất làm `THUMBNAIL`.
2. Các số còn lại làm `GALLERY`, xếp tăng dần.
3. Hệ thống đặt `published_filename` theo tên SEO: `Tên SP 1.jpg`, `Tên SP 2.jpg`, ...; ký tự cấm trong tên file Windows bị bỏ.
4. Cột ảnh nhỏ đầu dòng hiện thumbnail.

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

# PHẦN C: QUẢN LÝ DANH MỤC

## FRD-CAT-01. Quản lý danh mục và ghép nhãn CMS
**Giai đoạn:** 2
**Overview:** Danh mục do người dùng tự tạo (không đồng bộ từ CMS). Mỗi danh mục được ghép với nhãn trong ô chọn danh mục của CMS, cho cả tiếng Việt và tiếng Anh.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Mở từ menu danh mục ở List.
**Post-conditions:** Danh sách danh mục và nhãn CMS được lưu.

**Kịch bản chính:**
1. Người dùng bấm "Quản lý danh mục (đổi tên, xóa, khớp CMS)…".
2. Hộp thoại liệt kê mỗi danh mục với: tên ("Danh mục của bạn"), "Khớp CMS (Tiếng Việt)", "Khớp CMS (English)", số sản phẩm (SP), nút "Sửa tên" và "Xóa". Đầu hộp có ô "Tên danh mục mới" và nút "+ Tạo".
3. Người dùng sửa tên, hoặc chọn/nhập nhãn CMS VI và EN (đúng chữ hiển thị trong ô "Thể Loại" của CMS).
4. Người dùng xóa danh mục; bấm Lưu.

**Trạng thái ghép hiển thị:**
* **Đỏ (chưa ghép CMS):** chưa có nhãn nào; **sản phẩm thuộc danh mục này chưa đăng được**.
* **Vàng (thiếu bản English):** có nhãn VI, thiếu nhãn EN; **chỉ đăng được bản tiếng Việt**.
* **Đã ghép:** có cả hai nhãn.

**Kịch bản ngoại lệ:**
* **AF1 (Xóa danh mục còn sản phẩm):** hệ thống hỏi xác nhận; nếu đồng ý, các sản phẩm đó về "Chưa phân loại".
* **AF2 (Tên trùng):** báo "Danh mục đã tồn tại".

**Acceptance criteria:**
```gherkin
Scenario: Đánh dấu thiếu nhãn tiếng Anh
  Given danh mục "Tủ lạnh" có nhãn VI "Tủ lạnh công nghiệp" và chưa có nhãn EN
  Then hộp thoại hiển thị trạng thái "Thiếu EN"

Scenario: Xóa danh mục đang dùng
  Given danh mục "Xe đẩy" đang gán cho 1 sản phẩm
  When người dùng xóa danh mục và xác nhận
  Then sản phẩm đó có Danh mục là "—"
```

## FRD-CAT-02. Chọn danh mục trên CMS khi đăng
**Giai đoạn:** 2
**Overview:** Ô danh mục trên CMS là ô chọn có tìm kiếm (`input[type="search"]`); bot gõ nhãn đã ghép rồi chọn kết quả khớp.
**Vai trò:** Hệ thống (Playwright).

**Pre-conditions:** Sản phẩm có danh mục và danh mục đó có nhãn CMS cho ngôn ngữ đang đăng.
**Post-conditions:** Ô danh mục trên CMS được chọn.

**Kịch bản chính:**
1. Ở bước điền danh mục (bản VI), bot gõ `cms_label_vi` vào ô tìm kiếm của "Thể Loại" và **chỉ chọn khi có đúng một kết quả trùng khớp**.
2. Ở bước điền danh mục (bản EN), bot gõ `cms_label_en` và áp dụng cùng quy tắc.
3. Bot **không đoán**: nếu không khớp hoặc trùng nhiều mục thì báo lỗi bước đó.

**Kịch bản ngoại lệ:**
* **AF1 (Danh mục chưa ghép CMS, trạng thái đỏ):** sản phẩm không được đưa vào luồng đăng; Publish hiện "Danh mục “x” chưa ghép CMS" kèm liên kết mở Quản lý danh mục.
* **AF2 (Thiếu nhãn English, trạng thái vàng):** chỉ đăng bản VI; bản EN không chạy (bước 7-9 bỏ qua), chip EN hiển thị "Thiếu nhãn EN", `product_publications(en)` ở `PENDING` kèm ghi chú; sản phẩm vẫn `PUBLISHED` khi bản VI xong.
* **AF3 (Không khớp hoặc trùng nhiều kết quả trên CMS):** lỗi bước đó (`failed_step`), sản phẩm `CMS_FAIL`, bot không chọn.
* **AF4 (Sản phẩm "Chưa phân loại"):** bot bỏ qua chọn danh mục, ghi `WARNING` vào nhật ký, tiếp tục đăng.

**Acceptance criteria:**
```gherkin
Scenario: Chọn danh mục bản English
  Given danh mục "Máy sấy tay" có nhãn EN "Hand dryers"
  When bot đăng bản English
  Then bot gõ "Hand dryers" vào ô tìm kiếm danh mục và chọn kết quả khớp
```

## FRD-CAT-03. Đồng bộ danh sách nhãn từ CMS
**Giai đoạn:** 2
**Overview:** Giúp người dùng chọn nhãn CMS chính xác thay vì gõ tay.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Đã lưu tài khoản CMS hợp lệ.
**Post-conditions:** Danh sách nhãn CMS có sẵn để chọn khi ghép (không tự tạo danh mục).

**Kịch bản chính:**
1. Người dùng bấm "Đồng bộ danh sách từ CMS" trong hộp thoại quản lý danh mục.
2. Bot mở ô danh mục trên CMS, đọc các nhãn VI, rồi đổi sang tiếng Anh và đọc nhãn EN.
3. Hộp thoại hiện danh sách nhãn để chọn vào từng ô ghép.

**Kịch bản ngoại lệ:**
* **AF1 (Đăng nhập CMS lỗi):** báo "Không đăng nhập được CMS, kiểm tra Settings".

---

# PHẦN D: THƯ VIỆN (CATALOG PDF VÀ KHO ẢNH)

## FRD-LIB-01. Mở Thư viện
**Giai đoạn:** MVP
**Overview:** Hộp thoại quản lý catalog PDF và gói ảnh của một brand.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Có brand đang chọn.
**Post-conditions:** Hộp thoại mở đúng tab.

**Kịch bản chính:**
1. Người dùng bấm "Thư viện" ở thanh công cụ, hoặc "Catalog PDF" / "Nạp ảnh .zip / .rar" ở thẻ brand.
2. Hộp thoại hiện ở giữa màn hình, nền mờ, tiêu đề "Thư viện" kèm chip "Brand: <tên>", hai tab: "Catalog PDF (n)" và "Kho ảnh (n gói)".
3. Nút "Catalog PDF" mở tab Catalog; "Nạp ảnh .zip / .rar" mở tab Kho ảnh; "Thư viện" mở tab Catalog.
4. Người dùng bấm "×" hoặc phím Esc để đóng.

**Kịch bản ngoại lệ:**
* **AF1 (Đang có gói ảnh ở bước xem trước mà đóng):** hỏi xác nhận bỏ; nếu đồng ý thì xóa thư mục tạm, không ghi gì.

**Acceptance criteria:**
```gherkin
Scenario: Mở đúng tab
  When người dùng bấm "Nạp ảnh .zip / .rar" ở thẻ brand
  Then Thư viện mở ở tab "Kho ảnh"
```

## FRD-LIB-02. Nạp catalog PDF
**Giai đoạn:** MVP
**Overview:** Thêm file catalog PDF vào brand.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Đang ở tab Catalog PDF.
**Post-conditions:** Catalog mới có trong danh sách; được chọn xem trước.

**Kịch bản chính:**
1. Người dùng kéo thả file `.pdf` vào vùng nạp (hoặc bấm để chọn file).
2. Hệ thống tính `sha256`, đọc số trang bằng `pypdf`, lưu vào `storage/catalogs/{brand_code}/{sha256}.pdf`.
3. Catalog mới xuất hiện trong danh sách với "n trang · nạp ngày dd/mm/yyyy", chip "Phụ" (hoặc "Mặc định" nếu là catalog đầu tiên của brand).
4. Hiện toast "Đã nạp “<tên>” (n trang)".

**Kịch bản ngoại lệ:**
* **AF1 (Trùng nội dung):** nếu `sha256` đã có ở brand, báo "File này đã có trong thư viện (trùng nội dung), không nạp lại".
* **AF2 (Không phải PDF hoặc PDF hỏng/có mật khẩu):** báo "Không đọc được file PDF".
* **AF3 (Vượt dung lượng cho phép):** báo giới hạn và không nạp.

**Acceptance criteria:**
```gherkin
Scenario: Chặn nạp trùng catalog
  Given brand đã có catalog "sunkyung_2026_bang_gia.pdf"
  When người dùng nạp lại cùng file
  Then hiện thông báo "File này đã có trong thư viện (trùng nội dung), không nạp lại"
  And số catalog không tăng
```

## FRD-LIB-03. Quản lý catalog
**Giai đoạn:** MVP (ảnh xem trước trang PDF ở giai đoạn 3)
**Overview:** Xem trước, đặt mặc định, xóa catalog.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Brand có catalog.
**Post-conditions:** Danh sách phản ánh thay đổi.

**Kịch bản chính:**
1. Mỗi catalog hiện: tên, "n trang · nạp ngày ...", chip Mặc định/Phụ, "Đang dùng cho n sản phẩm" hoặc "Chưa sản phẩm nào dùng", nút "Đặt mặc định" và "Xóa".
2. Bấm vào một catalog để xem trước: lưới ảnh thu nhỏ các trang (12 trang đầu) kèm số trang, và ghi chú "Dùng số trang này để điền cột Page trong List".
3. "Đặt mặc định": catalog đó thành mặc định, catalog khác thành Phụ; toast "Đã đặt “<tên>” làm catalog mặc định".
4. "Xóa": xóa catalog khi không có sản phẩm dùng; toast "Đã xóa catalog “<tên>”".

**Kịch bản ngoại lệ:**
* **AF1 (Còn sản phẩm đang dùng):** nút "Xóa" mờ; khi bấm báo "Còn n sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước" và không xóa.
* **AF2 (Xóa catalog mặc định):** catalog còn lại đầu tiên tự thành mặc định; nếu không còn catalog nào thì brand không có mặc định.

**Acceptance criteria:**
```gherkin
Scenario: Không xóa catalog đang dùng
  Given catalog "sunkyung.pdf" đang dùng cho 7 sản phẩm
  When người dùng bấm "Xóa" ở catalog đó
  Then hiện thông báo "Còn 7 sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước"
  And catalog vẫn còn trong danh sách

Scenario: Xóa catalog chưa dùng
  Given catalog "sunkyung_2026_phu_luc.pdf" chưa có sản phẩm dùng
  When người dùng bấm "Xóa"
  Then tab hiển thị "Catalog PDF (1)"
```

## FRD-LIB-04. Nạp gói ảnh .zip / .rar
**Giai đoạn:** MVP (chỉ .zip; .rar ở giai đoạn 3)
**Overview:** Nhận gói ảnh thiết kế (Canva) dạng nén.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Đang ở tab Kho ảnh.
**Post-conditions:** Gói ảnh ở trạng thái xem trước (chưa ghi vào kho).

**Kịch bản chính:**
1. Tab Kho ảnh hiện cột trái "Gói ảnh của brand · n" (mỗi gói: tên, file nguồn, ngày nạp, số ảnh, "Số ảnh có: 1, 2, 3, 4", chip Đang dùng/Không dùng, nút "Dùng gói này", "Xóa gói") và cột phải là vùng kéo thả.
2. Một dòng trạng thái UnRAR: xanh "UnRAR đã sẵn sàng: nhận cả .zip và .rar", hoặc vàng "Chưa tìm thấy UnRAR: chỉ nhận .zip" (FRD-SET-03).
3. Người dùng kéo thả file `.zip` hoặc `.rar` vào vùng nạp.
4. Hệ thống giải nén vào `storage/tmp/` theo quy tắc an toàn, rồi phân tích từng file (xem FRD-LIB-05).
5. Giao diện chuyển sang bước xem trước (FRD-LIB-05).

**Quy tắc nhận ảnh:**
* Số thứ tự là **số đầu tiên trong tên file** (`Design 1.jpg`, `2.png`, `03.webp`).
* Chỉ nhận `jpg`, `jpeg`, `png`, `webp`.
* Bỏ qua thư mục và file hệ thống (`__MACOSX`, `Thumbs.db`, `.DS_Store`).
* Chặn zip-slip: bỏ mọi đường dẫn chứa `..` hoặc tuyệt đối.
* Giới hạn tổng dung lượng giải nén và số file; vượt thì từ chối.

**Kịch bản ngoại lệ:**
* **AF1 (File `.rar` khi chưa có UnRAR):** báo "Chưa cài UnRAR/WinRAR, hãy nén lại thành .zip hoặc cài WinRAR" và không giải nén.
* **AF2 (File nén hỏng hoặc có mật khẩu):** báo "Không giải nén được gói ảnh".
* **AF3 (Vượt giới hạn):** báo giới hạn, xóa thư mục tạm.
* **AF4 (Định dạng khác zip/rar):** báo "Chỉ nhận .zip và .rar".

**Acceptance criteria:**
```gherkin
Scenario: Từ chối rar khi thiếu UnRAR
  Given hệ thống chưa tìm thấy UnRAR
  When người dùng kéo thả file "canva.rar"
  Then hiện thông báo hướng dẫn cài UnRAR hoặc nén lại thành .zip
  And không có gói ảnh nào được tạo

Scenario: Chặn đường dẫn nguy hiểm
  Given gói nén chứa file có đường dẫn "../evil.png"
  When hệ thống giải nén
  Then file đó bị bỏ qua và được ghi nhận là "đường dẫn không hợp lệ"
```

## FRD-LIB-05. Xem trước gói ảnh
**Giai đoạn:** MVP
**Overview:** Cho người dùng thấy hệ thống hiểu gói ảnh thế nào, trước khi ghi vào kho.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Đã giải nén tạm thành công.
**Post-conditions:** Người dùng nắm số ảnh hợp lệ và cảnh báo.

**Kịch bản chính:**
1. Cột phải hiện "Xem trước: <tên file>" và ghi chú "Chưa ghi vào kho".
2. Hàng chip tổng hợp: "n ảnh hợp lệ" (xanh), "n trùng số" (vàng), "n không có số" (vàng), "n sai định dạng" (đỏ), "n file hệ thống bỏ qua" (xám).
3. Lưới ảnh: mỗi ô có ảnh nhỏ kèm **số nhận ra** ở giữa, tên file, và nhãn trạng thái: "Hợp lệ", "Trùng số, bỏ qua", "Không có số, bỏ qua", "Sai định dạng, bỏ qua".
4. Dòng nhắc vàng: "Sau khi nạp, gói có số: ... . Mọi dải ảnh trong List đều đủ ảnh." hoặc "List còn thiếu ảnh số ...".
5. Mục "Ghi vào": (a) "Thêm vào gói “<tên gói đang dùng>” (trùng số sẽ được hỏi lại)" (mặc định); (b) "Tạo gói mới tên [ô nhập]" (mặc định "Canva đợt n").
6. Hai nút: "Hủy" và "Xác nhận nạp n ảnh".

**Quy tắc trùng số:** hai ảnh cùng số trong một gói nén: giữ ảnh đầu (theo thứ tự tên), ảnh sau bị bỏ và báo "Trùng số". Khi thêm vào gói có sẵn mà số đã tồn tại: hỏi "Thay ảnh số x bằng ảnh mới?".

**Kịch bản ngoại lệ:**
* **AF1 (Không có ảnh hợp lệ nào):** nút "Xác nhận nạp 0 ảnh" bị khóa, hiện "Không có ảnh hợp lệ".
* **AF2 (Tên gói mới trùng tên gói khác của brand):** báo "Tên gói đã có".
* **AF3 (Người dùng bấm "Hủy"):** xóa thư mục tạm, quay về trạng thái ban đầu của tab.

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
**Giai đoạn:** MVP
**Overview:** Ghi ảnh vào kho và quản lý các gói.
**Vai trò:** Cộng tác viên nhập liệu.

**Pre-conditions:** Đang ở bước xem trước với ít nhất một ảnh hợp lệ.
**Post-conditions:** Ảnh hợp lệ có trong gói; List cập nhật cảnh báo thiếu ảnh.

**Kịch bản chính:**
1. Người dùng bấm "Xác nhận nạp n ảnh".
2. Hệ thống chuyển ảnh từ thư mục tạm vào `storage/pictures/{brand_code}/{pack_id}/{số}.{đuôi}` và ghi `pack_images` trong **một transaction**.
3. Chế độ "Thêm vào gói": gộp số vào gói đang dùng; toast "Đã thêm n ảnh vào gói “<tên>”".
4. Chế độ "Tạo gói mới": tạo gói mới, đặt **Đang dùng**; toast "Đã tạo gói “<tên>” và đặt làm gói đang dùng".
5. Giao diện quay về danh sách gói; thẻ brand cập nhật "Ảnh Canva đã nạp".
6. "Dùng gói này": đặt gói là Đang dùng (gói khác thành Không dùng); toast "Đang dùng gói “<tên>” để kiểm tra dải ảnh".
7. "Xóa gói": xóa gói và ảnh của nó khi không bị ràng buộc.

**Kịch bản ngoại lệ:**
* **AF1 (Xóa gói đang dùng):** nút mờ; báo "Gói đang dùng, hãy chọn gói khác trước khi xóa".
* **AF2 (Gói có ảnh đã gắn cho sản phẩm `PUBLISHED`):** không cho xóa, báo số sản phẩm liên quan.
* **AF3 (Lỗi ghi giữa chừng):** rollback transaction, giữ nguyên kho, báo lỗi.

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

# PHẦN E: SETTINGS

## FRD-SET-01. Tài khoản CMS và API Key
**Giai đoạn:** MVP (chỉ Gemini; nhà cung cấp khác ở giai đoạn 3; API Key dịch máy ở giai đoạn 2)
**Overview:** Nhập thông tin truy cập; lưu an toàn trong `.env`.
**Vai trò:** Quản trị.

**Pre-conditions:** Mở Settings, tab "Thông tin tài khoản CMS và API Key".
**Post-conditions:** `.env` có `LLM_API_KEY`, `CMS_EMAIL`, `CMS_PASSWORD`; `app_settings` có nhà cung cấp, model, Base URL.

**Kịch bản chính:**
1. Người dùng chọn **Nhà cung cấp AI (LLM)**: Google Gemini, OpenAI, Anthropic Claude, hoặc Khác (tương thích OpenAI).
2. Người dùng nhập **Tên model** và **API Key của nhà cung cấp đã chọn**. Với "Khác", hiện thêm ô **Base URL**.
3. Người dùng nhập **Tài khoản CMS** và **Mật khẩu CMS**.
3a. (Giai đoạn 2) Người dùng nhập **API Key Google Cloud Translation** cho bản English; lưu vào `.env` (`GOOGLE_TRANSLATE_API_KEY`).
4. Người dùng nhấn "Lưu".
5. Nút "Lưu" bị mờ, hiện thông điệp "Lưu thành công", các ô bí mật được thay bằng dấu `*`.
6. Nhấn "Sửa thông tin" để nhập lại; nút "Lưu" sáng trở lại.
7. Ghi chú trên trang: thông tin lưu trong file `.env` của máy này, không ghi vào database.

**Kịch bản ngoại lệ:**
* **AF1 (Thiếu ô bắt buộc):** nút "Lưu" mờ, ô thiếu có viền đỏ.
* **AF2 (Không ghi được `.env`):** báo "Không ghi được file .env" và giữ nút "Lưu".
* **AF3 (Đổi nhà cung cấp):** nhắc người dùng nhập lại API Key của nhà cung cấp mới.

**Acceptance criteria:**
```gherkin
Scenario: Điền thông tin API Key, user, pass CMS
  Given người dùng đang ở Settings tab "Thông tin tài khoản CMS và API Key"
  When người dùng điền đầy đủ thông tin vào các ô và nhấn "Lưu"
  Then nút "Lưu" bị mờ
  And hiển thị thông điệp "Lưu thành công"
  And các ký tự trong ô vừa nhập được thay bằng dấu *

Scenario: Không lưu bí mật vào database
  When người dùng lưu thông tin
  Then file ".env" chứa khóa mới
  And bảng "app_settings" không chứa API Key hay mật khẩu
```

## FRD-SET-02. Cấu hình Review
**Giai đoạn:** MVP
**Overview:** Tham số cho màn Review và các prompt.
**Vai trò:** Quản trị.

**Pre-conditions:** Tab "Cấu hình Review".
**Post-conditions:** `app_settings` cập nhật; áp dụng cho các lần chạy tiếp theo.

**Kịch bản chính:**
1. Người dùng chỉnh **Số từ khóa SEO** (nút − / + hoặc gõ số; 1 đến 30). AI sinh đúng số này; Review báo đỏ khi số từ khóa khác.
2. Chỉnh **Giới hạn ký tự mô tả ngắn** (100 đến 2000, mặc định 480), đưa vào prompt (`{short_desc_limit}`) và dùng để đếm ở Review.
3. Chỉnh **Đồng hồ đếm** (giây; 10 đến 600, mặc định 60).
4. Chọn **Khi đồng hồ về 0**: (a) "Chỉ chuyển sang sản phẩm kế nếu tên đã được xác nhận" (mặc định); (b) "Dừng chờ, không tự chuyển".
5. Bật/tắt **Dịch nội dung sang tiếng Anh** (dịch máy, không dùng AI).
6. Khi có thay đổi chưa lưu hiện chữ vàng "● Có thay đổi chưa lưu"; bấm "Lưu" ghi lại và toast "Đã lưu cấu hình Review".
7. "Khôi phục mặc định" đưa các giá trị về 10, 480, 60, (a), bật.

**Kịch bản ngoại lệ:**
* **AF1 (Giá trị ngoài khoảng hoặc không phải số):** viền đỏ, nút "Lưu" mờ.
* **AF2 (Đổi số từ khóa khi có sản phẩm đang `AI_GENERATED`):** sản phẩm cũ giữ số từ khóa đã sinh; Review báo đỏ nếu khác cấu hình để người dùng sửa hoặc chạy lại.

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

## FRD-SET-03. Trạng thái UnRAR
**Giai đoạn:** 3
**Overview:** Cho người dùng biết có nạp được `.rar` hay không.
**Vai trò:** Quản trị.

**Pre-conditions:** Tab "Thông tin tài khoản CMS và API Key".
**Post-conditions:** Hệ thống biết đường dẫn UnRAR.

**Kịch bản chính:**
1. Khi mở tab, hệ thống tìm `UnRAR.exe` hoặc WinRAR theo `app_settings.unrar_path`, rồi các đường dẫn cài đặt thông dụng.
2. Nếu thấy: dòng xanh "Giải nén .rar: đã tìm thấy UnRAR (WinRAR). Nạp ảnh nhận cả .zip và .rar."
3. Nếu không: dòng vàng "Chưa tìm thấy UnRAR: chỉ nhận .zip", kèm ô nhập đường dẫn và hướng dẫn cài.

**Kịch bản ngoại lệ:**
* **AF1 (Đường dẫn nhập tay không đúng):** báo "Không phải UnRAR hợp lệ".

## FRD-SET-04. Prompt: xem và sửa
**Giai đoạn:** 3
**Overview:** Quản lý nội dung prompt gửi tới AI.
**Vai trò:** Quản trị.

**Pre-conditions:** Tab "Prompt".
**Post-conditions:** Nội dung prompt được lưu; các lần gọi AI sau dùng nội dung mới.

**Kịch bản chính:**
1. Cột trái: **cây prompt** gồm 4 nhóm: "1. Đề xuất tên sản phẩm", "2. Sinh nội dung đầy đủ", "3. Thuộc tính và danh mục", "4. Nội dung khác". Mỗi nhóm liệt kê biến thể (`1.1  Mặc định`, `1.2  ...`); biến thể đang dùng có chip "Đang dùng".
2. Người dùng chọn một biến thể; cột giữa hiện **tên prompt** và **nội dung** (ô soạn thảo).
3. Cột phải: các **biến có thể chèn** (`{product_url}`, `{sku_model}`, `{product_name}`, `{brand_name}`, `{keyword_count}`, `{short_desc_limit}`, `{category_list}`), mục "Dùng ở đâu" và "Phát hiện từ prompt hiện tại".
4. Người dùng sửa tên và nội dung rồi bấm "Lưu"; toast "Đã lưu prompt <mã>".
5. "Khôi phục mặc định" đưa nội dung biến thể về nguyên bản hệ thống; toast "Đã khôi phục prompt <mã> về mặc định".

**Kịch bản ngoại lệ:**
* **AF1 (Dùng biến không tồn tại, ví dụ `{abc}`):** cảnh báo vàng "Biến {abc} không được hỗ trợ", vẫn cho lưu nhưng đánh dấu.
* **AF2 (Prompt có tên thương hiệu viết cứng):** gợi ý dùng `{brand_name}`.
* **AF3 (Nội dung rỗng):** không cho lưu.

**Acceptance criteria:**
```gherkin
Scenario: Sửa và lưu prompt
  Given người dùng chọn biến thể "1.2" ở nhóm 1
  When người dùng sửa nội dung và nhấn "Lưu"
  Then hiện thông báo "Đã lưu prompt 1.2"

Scenario: Cảnh báo biến lạ
  When prompt chứa "{abc}"
  Then hiện cảnh báo "Biến {abc} không được hỗ trợ"
```

## FRD-SET-05. Prompt: biến thể và nhóm 4
**Giai đoạn:** 3
**Overview:** Thêm, nhân bản, xóa, đặt biến thể đang dùng; quản lý các loại nội dung ở nhóm 4.
**Vai trò:** Quản trị.

**Pre-conditions:** Tab "Prompt".
**Post-conditions:** `prompt_templates` thay đổi; ràng buộc "đúng một Đang dùng mỗi nhóm 1-3" luôn giữ.

**Kịch bản chính (nhóm 1-3):**
1. "+ Thêm biến thể" tạo biến thể mới với mã kế tiếp (ví dụ 1.4), sao chép nội dung biến thể đang chọn; toast "Đã thêm prompt 1.4".
2. "Nhân bản" tạo bản sao của biến thể đang chọn; toast "Đã nhân bản thành 1.5".
3. "Đặt làm đang dùng" đổi biến thể đang dùng của nhóm; toast "Prompt <mã> đang được dùng cho bước này" nếu đã là đang dùng.
4. "Xóa" xóa biến thể; toast "Đã xóa prompt <mã>".

**Kịch bản chính (nhóm 4):**
1. "+ Thêm loại nội dung" tạo prompt mới (ví dụ 4.1 "Câu hỏi thường gặp").
2. Với mỗi mục nhóm 4, người dùng chọn: **Bật/Tắt**, **Nơi lưu kết quả** (chỉ để xem / nối vào nội dung đăng), **Chế độ chạy** (bấm Chạy ở Review / tự chạy cùng Giai đoạn 1).
3. Mục đang bật hiện ở tab "Nội dung khác" của Review (FRD-REV-06).

**Kịch bản ngoại lệ:**
* **AF1 (Xóa biến thể mặc định x.1):** báo "Không xóa được prompt mặc định".
* **AF2 (Xóa biến thể đang dùng ở nhóm 1-3):** báo "Đang dùng, hãy chọn biến thể khác làm đang dùng trước".
* **AF3 (Xóa prompt nhóm 4 đã có kết quả cho sản phẩm):** hỏi xác nhận; nếu đồng ý thì xóa cả kết quả.

**Acceptance criteria:**
```gherkin
Scenario: Không xóa prompt mặc định
  When người dùng chọn "1.1" và nhấn "Xóa"
  Then hiện thông báo "Không xóa được prompt mặc định"

Scenario: Đổi biến thể đang dùng
  Given nhóm 2 có "2.1" đang dùng và "2.2"
  When người dùng chọn "2.2" và nhấn "Đặt làm đang dùng"
  Then "2.2" có chip "Đang dùng"
  And "2.1" không còn chip "Đang dùng"
```

---

# PHẦN F: REVIEW

## FRD-REV-01. Hàng đợi và vào Review
**Giai đoạn:** MVP
**Overview:** Duyệt nội dung do AI làm giàu, từng sản phẩm một, có đồng hồ đối chiếu PDF.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Có sản phẩm `AI_GENERATED`.
**Post-conditions:** Người dùng thấy sản phẩm đầu hàng đợi.

**Kịch bản chính:**
1. Người dùng vào tab Review, hoặc bấm "Mở Review" ở dòng List.
2. Cột trái "Hàng đợi duyệt · n": các sản phẩm `AI_GENERATED`; sản phẩm đang duyệt có nhãn "Đang duyệt", còn lại "Chờ"; bấm một dòng để chuyển.
3. Cột giữa là các trường nội dung; cột phải là **PDF** của sản phẩm (tài liệu đã cắt từ catalog hoặc PDF tải về).
4. Thanh trên cùng có đồng hồ, nút "Adjust" (tạm dừng/tiếp tục) và "Save / Next".

**Kịch bản ngoại lệ:**
* **AF1 (Hàng đợi rỗng):** hiện "None" và "Không còn sản phẩm nào cần duyệt", nút "Về danh sách".
* **AF2 (Chưa có PDF):** cột phải hiện "Chưa có tài liệu nguồn".

**Acceptance criteria:**
```gherkin
Scenario: Hàng đợi rỗng
  Given không còn sản phẩm "AI đã sinh"
  When người dùng mở Review
  Then màn hiển thị "None" và "Không còn sản phẩm nào cần duyệt"
```

## FRD-REV-02. Bước 1: xác nhận tên sản phẩm
**Giai đoạn:** MVP
**Overview:** Tên sản phẩm phải được người dùng xác nhận trước khi nội dung còn lại được sinh và đồng hồ chạy.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Sản phẩm vừa vào Review.
**Post-conditions:** `products.product_name` lưu tên đã xác nhận.

**Kịch bản chính:**
1. Hệ thống hiện tên sản phẩm gợi ý ở ô "Product name" (từ prompt nhóm 1 đang dùng) và PDF bên phải.
2. Nút "Prompt · x.y ▾" cạnh ô cho chọn biến thể nhóm 1 (FRD-REV-07).
3. Người dùng sửa tên nếu cần rồi bấm dấu tích "✓" (Xác nhận tên sản phẩm).
4. Hệ thống sinh/hiện các trường còn lại (từ khóa, mô tả ngắn, nội dung), chuyển sang bước nội dung và **bắt đầu đếm giờ** theo cấu hình.
5. Trước khi xác nhận tên: đồng hồ hiển thị "— s" và các nút Adjust, Save / Next bị khóa.

**Kịch bản ngoại lệ:**
* **AF1 (Tên rỗng):** dấu tích bị khóa.
* **AF2 (Tên chứa tên thương hiệu gốc):** cảnh báo vàng "Tên chứa tên thương hiệu <brand>", vẫn cho xác nhận.

**Acceptance criteria:**
```gherkin
Scenario: Xác nhận tên rồi bắt đầu đếm giờ
  Given Review đang ở bước tên sản phẩm
  Then đồng hồ hiển thị "— s"
  When người dùng bấm dấu tích xác nhận tên
  Then đồng hồ hiển thị "60s" và bắt đầu đếm ngược
  And các nút "Adjust" và "Save / Next" được mở
```

## FRD-REV-03. Tab Tiếng Việt: từ khóa, mô tả ngắn, nội dung
**Giai đoạn:** MVP
**Overview:** Duyệt và sửa nội dung SEO bản tiếng Việt.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Đã xác nhận tên.
**Post-conditions:** Nội dung `vi` được sửa nằm trong trạng thái chờ lưu.

**Kịch bản chính:**
1. Tab "Tiếng Việt" gồm: **Keyword** (kèm bộ đếm "n / <keyword_count> từ khóa", đỏ khi khác), **Short description** (kèm "n / <short_desc_limit> ký tự", đỏ khi vượt), **Content** (HTML, có bảng thông số).
2. Mỗi trường có nút "Prompt · x.y ▾" (từ khóa, mô tả ngắn, nội dung dùng nhóm 2; FRD-REV-07).
3. Người dùng đối chiếu với PDF và sửa trực tiếp.
4. Sửa xong, đồng hồ vẫn chạy cho đến khi Save / Next hoặc hết giờ.

**Kịch bản ngoại lệ:**
* **AF1 (Số từ khóa khác cấu hình):** báo đỏ, vẫn cho lưu sau khi người dùng xác nhận cảnh báo.
* **AF2 (Mô tả ngắn vượt giới hạn):** báo đỏ số ký tự dư.
* **AF3 (HTML lỗi thẻ):** cảnh báo vàng "HTML có thẻ chưa đóng".

**Acceptance criteria:**
```gherkin
Scenario: Báo sai số từ khóa
  Given cấu hình số từ khóa là 10
  When ô Keyword có 9 từ khóa
  Then bộ đếm hiển thị "9 / 10 từ khóa" màu đỏ
```

## FRD-REV-04. Tab Thuộc tính và danh mục
**Giai đoạn:** 2
**Overview:** Duyệt thuộc tính do AI trích và danh mục AI gợi ý.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Đã xác nhận tên.
**Post-conditions:** `product_attributes(vi)` và `products.category_id` được cập nhật khi lưu.

**Kịch bản chính:**
1. Tab "Thuộc tính và danh mục" liệt kê các cặp Tên thuộc tính và Giá trị thuộc tính (sửa được, thêm/xóa dòng).
2. Ô **Danh mục** là danh sách thả xuống chỉ gồm danh mục người dùng đã tạo, cộng mục "Chưa phân loại"; mặc định là gợi ý của AI (prompt nhóm 3 với `{category_list}`).
3. Nút "Prompt · x.y ▾" cho phép chọn biến thể nhóm 3.

**Kịch bản ngoại lệ:**
* **AF1 (AI trả danh mục không có trong danh sách):** coi là "Chưa phân loại".
* **AF2 (Chưa có danh mục nào được tạo):** ô hiện "Chưa phân loại", kèm liên kết "Tạo danh mục ở List".

**Acceptance criteria:**
```gherkin
Scenario: Danh mục chỉ lấy từ danh sách của người dùng
  Given người dùng đã tạo "Máy sấy tay", "Tủ lạnh"
  When mở ô Danh mục
  Then các lựa chọn gồm "Máy sấy tay", "Tủ lạnh", "Chưa phân loại"
```

## FRD-REV-05. Tab English (dịch máy)
**Giai đoạn:** 2
**Overview:** Bản tiếng Anh là dịch máy phần chữ, không dùng AI.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Bật "Dịch nội dung sang tiếng Anh" ở Settings.
**Post-conditions:** `product_contents(en)` và `product_attributes(en)` có nội dung.

**Kịch bản chính:**
1. Tab "English (dịch máy)" hiện tên, từ khóa, slug, mô tả ngắn, nội dung và thuộc tính bằng tiếng Anh.
2. Hệ thống dịch bằng **Google Cloud Translation API** với `format=html`: API chỉ dịch phần chữ và giữ nguyên thẻ HTML; số liệu, đơn vị, mã hiệu được giữ nguyên (đặt trong thẻ `<span translate="no">` khi cần).
3. Tab không có nút Prompt (vì không dùng AI).
4. Người dùng sửa trực tiếp; sau khi sửa tay `source` đổi thành `MANUAL`.
5. Khi nội dung Việt được sửa sau khi đã dịch, hiện cảnh báo "Bản English cũ hơn bản Việt" và nút "Dịch lại".

**Kịch bản ngoại lệ:**
* **AF1 (Tắt dịch ở Settings):** tab hiện "Dịch tiếng Anh đang tắt" kèm liên kết sang Settings; sản phẩm chỉ đăng bản VI.
* **AF2 (Dịch lỗi hoặc không có mạng):** báo lỗi, giữ bản Việt, cho "Dịch lại".
* **AF3 (Chưa có hoặc sai API Key dịch máy, hết hạn mức):** báo "Chưa cấu hình dịch máy, kiểm tra Settings" hoặc "Đã hết hạn mức dịch", không đổi bản English đang có.

**Acceptance criteria:**
```gherkin
Scenario: Giữ nguyên thẻ và số liệu khi dịch
  Given nội dung Việt có "<td>Công suất</td><td>1500 W</td>"
  When hệ thống dịch sang tiếng Anh
  Then kết quả chứa "<td>" và "1500 W"
  And phần chữ "Công suất" được dịch thành tiếng Anh

Scenario: Báo bản English cũ
  Given bản English đã được dịch
  When người dùng sửa nội dung tiếng Việt
  Then tab English hiện "Bản English cũ hơn bản Việt"
```

## FRD-REV-06. Tab Nội dung khác (prompt nhóm 4)
**Giai đoạn:** 3
**Overview:** Sinh các loại nội dung bổ sung (FAQ, bài viết...) theo prompt nhóm 4.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Có ít nhất một prompt nhóm 4 đang bật.
**Post-conditions:** Kết quả lưu vào `product_extra_contents`.

**Kịch bản chính:**
1. Tab "Nội dung khác" liệt kê mỗi prompt nhóm 4 đang bật thành một khối: tên, ô kết quả và nút "Chạy".
2. Người dùng bấm "Chạy"; hệ thống gọi AI bằng prompt đó; kết quả hiện trong ô, sửa được; toast "Đã chạy prompt <mã>".
3. Khối nào có nơi lưu là "nối vào nội dung đăng" thì kết quả được thêm vào `full_content_html` khi đăng.

**Kịch bản ngoại lệ:**
* **AF1 (Chưa bật mục nào):** hiện nút "Bật trong Settings → Prompt".
* **AF2 (Lỗi AI):** báo lỗi trong khối đó, giữ kết quả cũ.

**Acceptance criteria:**
```gherkin
Scenario: Chạy prompt nhóm 4
  Given prompt "4.1" đang bật
  When người dùng bấm "Chạy" ở khối "4.1"
  Then ô kết quả có nội dung
  And hiện thông báo "Đã chạy prompt 4.1"
```

## FRD-REV-07. Ngăn kéo Prompt (chỉ chọn biến thể)
**Giai đoạn:** 3
**Overview:** Chọn biến thể prompt cho đúng nhóm và chạy lại cho sản phẩm đang duyệt. Không sửa, nhân bản, xóa hay thêm ở đây (làm ở Settings).
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Sản phẩm đang duyệt.
**Post-conditions:** Kết quả AI cho nhóm đó được chạy lại bằng biến thể đã chọn.

**Kịch bản chính:**
1. Người dùng bấm nút "Prompt · x.y ▾" cạnh một ô (Product name → nhóm 1; Keyword, Short description, Content → nhóm 2; Danh mục và Thuộc tính → nhóm 3).
2. Ngăn kéo mở bên phải, **thay cột PDF**, có tiêu đề nhóm ("Product name", "Keyword, Short description, Content", "Danh mục và Thuộc tính") và danh sách biến thể dạng lựa chọn (radio); biến thể đang dùng được chọn sẵn.
3. Chọn một biến thể thì nội dung prompt hiện ở chế độ **chỉ đọc**.
4. Ô tick "Đặt làm biến thể đang dùng cho các sản phẩm sau" (mặc định **không tick**).
5. Liên kết "Sửa, nhân bản, xóa hoặc thêm biến thể trong Settings → Prompt →" dẫn sang Settings.
6. Nút "Chạy lại cho sản phẩm này": chạy lại nhóm đó bằng biến thể đã chọn; nhãn nút Prompt đổi thành biến thể vừa chọn; toast "Đã chạy lại bằng prompt <mã>" (kèm "và đặt làm đang dùng" nếu có tick).
7. Nút "Đóng" hoặc "×" đóng ngăn kéo; PDF hiện lại.
8. **Đồng hồ tạm dừng khi ngăn kéo mở; sau "Chạy lại" đồng hồ đếm lại từ đầu** (đặt về giá trị cấu hình).

**Kịch bản ngoại lệ:**
* **AF1 (Nhóm không có biến thể nào ngoài mặc định):** ngăn kéo vẫn hiện biến thể mặc định duy nhất, nút "Chạy lại" chạy lại bằng biến thể đó.
* **AF2 (Lỗi AI khi chạy lại):** báo lỗi, giữ nội dung cũ, đồng hồ không đặt lại.
* **AF3 (Chạy lại nhóm 1 sau khi đã xác nhận tên):** hỏi "Chạy lại sẽ thay tên đã xác nhận. Tiếp tục?".

**Acceptance criteria:**
```gherkin
Scenario: Chọn biến thể và chạy lại
  Given Review đang ở bước nội dung và đồng hồ đang chạy
  When người dùng bấm "Prompt · 2.1 ▾" ở ô Keyword
  Then ngăn kéo Prompt mở và cột PDF ẩn
  And đồng hồ đứng yên
  When người dùng chọn "2.2" và bấm "Chạy lại cho sản phẩm này"
  Then hiện thông báo "Đã chạy lại bằng prompt 2.2"
  And đồng hồ về giá trị cấu hình (60s) và đếm lại

Scenario: Đặt làm biến thể đang dùng
  When người dùng tick "Đặt làm biến thể đang dùng cho các sản phẩm sau" và chạy lại bằng "2.2"
  Then ở Settings, "2.2" có chip "Đang dùng"

Scenario: Ngăn kéo không cho sửa prompt
  Then nội dung prompt trong ngăn kéo ở chế độ chỉ đọc
```

## FRD-REV-08. Đồng hồ, Adjust, Save / Next, hết giờ
**Giai đoạn:** MVP
**Overview:** Giới hạn thời gian đối chiếu mỗi sản phẩm và chuyển sản phẩm kế.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Đã xác nhận tên.
**Post-conditions:** Sản phẩm `REVIEWED` và Review chuyển sang sản phẩm kế.

**Kịch bản chính:**
1. Đồng hồ đếm ngược mỗi giây theo `review_timer_seconds`, kèm thanh tiến độ.
2. Nút **Adjust** tạm dừng đồng hồ; bấm lần nữa để tiếp tục.
3. **Save / Next**: lưu nội dung `vi` (và `en` nếu bật), đặt `REVIEWED`, `reviewed_at`, chuyển sang sản phẩm kế trong hàng đợi, đồng hồ đặt lại; toast "<Model> đã duyệt. Chuyển sang <Model kế>" hoặc "Hết hàng đợi".
4. **Hết giờ:** theo cấu hình "Khi đồng hồ về 0": (a) nếu tên đã xác nhận thì tự lưu và sang sản phẩm kế; (b) hoặc dừng chờ.
5. Đồng hồ **tạm dừng khi ngăn kéo Prompt mở** và **đặt lại sau khi chạy lại** (FRD-REV-07).
6. Chuyển sang sản phẩm khác (chọn ở hàng đợi) thì đồng hồ của sản phẩm đó bắt đầu từ bước tên.

> **Quyết định (28/11/2026):** giữ **tự duyệt** khi hết giờ (bước 4a). Đã cân nhắc phương án "hết giờ chỉ lưu nháp, giữ trong hàng đợi" để tránh duyệt nội dung chưa ai đọc, nhưng không chọn. Mỗi lần tự duyệt do hết giờ ghi một dòng `onboarding_logs` (`stage = REVIEW`, `status = WARNING`, message "Tự duyệt do hết giờ") để tra lại khi cần.

**Kịch bản ngoại lệ:**
* **AF1 (Dịch tiếng Anh lỗi lúc lưu):** vẫn lưu bản VI và đặt `REVIEWED`, ghi cảnh báo, bản EN để dịch lại sau.
* **AF2 (Mất kết nối trong lúc lưu):** không đổi trạng thái, giữ nguyên dữ liệu đã nhập, báo lỗi.
* **AF3 (Còn cảnh báo đỏ ở số từ khóa hoặc ký tự lúc bấm Save / Next):** hỏi "Còn cảnh báo, vẫn lưu?"; hết giờ tự lưu thì lưu kèm ghi `WARNING`.

**Acceptance criteria:**
```gherkin
Scenario: Hết giờ tự lưu khi đã xác nhận tên
  Given tên đã xác nhận và cấu hình "Chỉ chuyển sang sản phẩm kế nếu tên đã được xác nhận"
  When đồng hồ về 0
  Then sản phẩm chuyển sang "Đã duyệt"
  And Review chuyển sang sản phẩm kế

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

# PHẦN G: PUBLISH

## FRD-PUB-01. Danh sách và bộ lọc
**Giai đoạn:** MVP
**Overview:** Xem và quản lý trạng thái đăng của sản phẩm trên web.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Mở tab Publish.
**Post-conditions:** Người dùng thấy sản phẩm sẵn sàng và kết quả đăng.

**Kịch bản chính:**
1. Đầu trang hiện brand, trạng thái "CMS: m2mstore · phiên đăng nhập hợp lệ" và nút "▶ Đăng n sản phẩm sẵn sàng".
2. Hàng thẻ lọc kèm số lượng: Tất cả, Sẵn sàng đăng (`IMAGE_SYNCED`), Đang đăng, CMS lỗi, Đã đăng.
3. Bảng: Model, Product, "Trạng thái CMS (VI · EN)" (hai chip; EN hiện "Chờ dịch" khi chưa tới lượt), "Đăng lúc", "Bài viết" (liên kết `#id ↗ m2mstore.vn` và `↗ m2mstore.vn/en` khi đã đăng), Hành động (Đăng CMS, Dừng, Thử lại CMS, Xem trên web).
4. Nút "▶ Đăng n sản phẩm sẵn sàng" đăng lần lượt các sản phẩm `IMAGE_SYNCED`.

**Kịch bản ngoại lệ:**
* **AF1 (Không có sản phẩm sẵn sàng):** nút bấm báo "Chưa có sản phẩm sẵn sàng".
* **AF2 (Đang đăng một sản phẩm mà bấm đăng tiếp):** báo "Đang đăng một sản phẩm, vui lòng chờ".

**Acceptance criteria:**
```gherkin
Scenario: Không có sản phẩm sẵn sàng
  Given không có sản phẩm "Đã gắn ảnh"
  When người dùng bấm "Đăng sản phẩm sẵn sàng"
  Then hiện thông báo "Chưa có sản phẩm sẵn sàng"
```

## FRD-PUB-02. Đăng bản tiếng Việt (bước 1-6)
**Giai đoạn:** MVP
**Overview:** Bot đăng nhập CMS, điền form và lưu bản tiếng Việt.
**Vai trò:** Hệ thống (Playwright).

**Pre-conditions:** Sản phẩm `IMAGE_SYNCED`; tài khoản CMS hợp lệ.
**Post-conditions:** `product_publications(vi)` `PUBLISHED`, có `cms_product_id` và `cms_url`.

**Kịch bản chính (các bước hiển thị trên panel chạy):**
1. **Đăng nhập CMS** tại `https://m2mstore.vn/admin/login` và đóng pop-up. Sau đó **tìm sản phẩm theo slug trước khi tạo** (nếu chưa có slug thì tìm theo tên tiếng Việt):
   * Không thấy: mở form "Tạo sản phẩm".
   * Thấy đúng một sản phẩm: mở sản phẩm đó để **cập nhật**, không tạo mới (trường hợp lần chạy trước đã lưu được trên CMS nhưng chưa kịp ghi vào database). Ghi `cms_product_id` của sản phẩm tìm thấy.
2. **Điền tên, từ khóa, slug** (bản VI).
3. **Chọn danh mục và điền thuộc tính** (bản VI), theo FRD-CAT-02.
4. **Dán mô tả và bảng HTML** (CKEditor: mô tả ngắn vào khung mô tả; chuyển sang "Mã HTML" ở khung chi tiết).
5. **Tải ảnh** (Thumbnail vào ô ảnh đại diện, Gallery vào album).
6. **Lưu bản tiếng Việt**: bấm lưu, kiểm tra phản hồi thành công, ghi nhận `cms_product_id` và `cms_url`.

Panel chạy hiện "Bước n / 9", từng bước với trạng thái (chưa tới / đang chạy / xong / lỗi) và khung "Nhật ký" có giờ. Nhãn bước hiển thị theo `docs/UI_SPEC.md` mục 6.4; nút "Dừng" dừng sau bước đang chạy.

**Kịch bản ngoại lệ:**
* **AF1 (Đăng nhập thất bại):** bước 1 lỗi; báo "Sai tài khoản hoặc mật khẩu CMS, kiểm tra Settings".
* **AF2 (Không tìm thấy phần tử trên form):** bước tương ứng lỗi, ghi `failed_step`, `last_error`, chụp ảnh màn hình lưu cạnh nhật ký.
* **AF3 (Pop-up bất thường):** thử đóng; nếu không được thì lỗi bước hiện tại.
* **AF4 (CMS không phản hồi thành công sau khi lưu):** coi bước 6 lỗi, không ghi `PUBLISHED`.
* **AF5 (Tìm theo slug thấy nhiều sản phẩm):** không đoán; lỗi bước 1 với thông báo "Có n sản phẩm trùng slug trên CMS, cần xử lý tay".
* **AF6 (Ghi database ngay sau khi lưu):** `cms_product_id` và `cms_url` được ghi **ngay** sau khi CMS báo lưu thành công, trước mọi bước tiếp theo, để lần thử lại sau đó không tạo trùng.

**Acceptance criteria:**
```gherkin
Scenario: Đăng bản tiếng Việt thành công
  Given sản phẩm "SK-2080" ở "Đã gắn ảnh"
  When bot hoàn thành bước 6
  Then "product_publications" bản VI là "PUBLISHED" và có "cms_url"
  And panel hiển thị bước 1 đến 6 hoàn tất

Scenario: Thử lại không tạo trùng sản phẩm
  Given lần chạy trước đã lưu "SK-2080" trên CMS nhưng chưa ghi vào database
  When bot chạy lại bước 1
  Then bot tìm thấy sản phẩm có slug của "SK-2080"
  And mở sản phẩm đó để cập nhật thay vì tạo mới

Scenario: Lỗi đăng nhập
  Given mật khẩu CMS sai
  When bot chạy bước 1
  Then bước 1 báo lỗi
  And sản phẩm chuyển sang "CMS lỗi"
```

## FRD-PUB-03. Đăng bản tiếng Anh (bước 7-9)
**Giai đoạn:** 2
**Overview:** Sau khi lưu bản VI, bot chuyển ngôn ngữ trên CMS và lưu bản `/en/`.
**Vai trò:** Hệ thống (Playwright).

**Pre-conditions:** Bản VI đã `PUBLISHED`; có `product_contents(en)`; Settings bật dịch.
**Post-conditions:** `product_publications(en)` `PUBLISHED`; `products.status` = `PUBLISHED`.

**Kịch bản chính:**
7. **Chuyển sang tiếng Anh**: tìm sản phẩm vừa tạo bằng ô tìm kiếm (`input[type="search"]`) theo tên tiếng Việt; chuyển ngôn ngữ từ "Tiếng Việt" sang "Tiếng Anh"; xác nhận hộp thoại "có chắc chắn rời trang" bằng OK (vì bản VI đã lưu nên không mất dữ liệu).
8. **Điền tên, danh mục và nội dung bản English** (nhãn danh mục `cms_label_en`).
9. **Lưu bản tiếng Anh**: nút lưu và phản hồi giống bản VI; ghi `product_publications(en)` với `cms_url` dạng `https://m2mstore.vn/en/...`.
10. Khi cả hai bản thành công: `products.status = PUBLISHED`; toast "<Model> đã đăng cả bản VI và EN".

**Kịch bản ngoại lệ:**
* **AF1 (Không tìm thấy sản phẩm ở bước 7):** lỗi bước 7, giữ bản VI đã đăng, sản phẩm `CMS_FAIL`.
* **AF2 (Dịch tiếng Anh tắt):** bỏ bước 7-9; `PUBLISHED` khi bản VI xong.
* **AF3 (Thiếu nội dung EN dù dịch bật):** báo "Chưa có bản English, mở Review để dịch", `CMS_FAIL` ở bước 7.
* **AF4 (Hộp thoại rời trang không xuất hiện):** tiếp tục nếu đã đổi được ngôn ngữ.

**Acceptance criteria:**
```gherkin
Scenario: Đăng đủ hai ngôn ngữ
  Given bản VI đã đăng
  When bot hoàn thành bước 9
  Then "product_publications" bản EN là "PUBLISHED" với "cms_url" bắt đầu bằng "https://m2mstore.vn/en/"
  And sản phẩm ở "Đã đăng"
  And hiện thông báo "SK-2080 đã đăng cả bản VI và EN"

Scenario: Lỗi bản English giữ bản VI
  Given bản VI đã đăng và bước 8 lỗi
  Then bản VI vẫn "PUBLISHED"
  And bản EN là "FAILED" với "failed_step" là 8
  And sản phẩm ở "CMS lỗi"
```

## FRD-PUB-04. Lỗi đăng và thử lại
**Giai đoạn:** MVP
**Overview:** Hiển thị lỗi rõ ràng và thử lại đúng chỗ.
**Vai trò:** Nhân viên marketing.

**Pre-conditions:** Sản phẩm `CMS_FAIL`.
**Post-conditions:** Sản phẩm đăng lại thành công hoặc vẫn lỗi với thông tin mới.

**Kịch bản chính:**
1. Thẻ lỗi hiện: Model, bản bị lỗi (VI hoặc EN), bước lỗi ("Bước 8: điền bản English"), thông báo lỗi, thời điểm.
2. Người dùng bấm "Thử lại CMS".
3. Hệ thống chạy lại **chỉ các bản chưa `PUBLISHED`** (FRD-GEN-02) bắt đầu từ bước lỗi nếu đăng nhập còn hiệu lực, nếu không thì đăng nhập lại.

**Kịch bản ngoại lệ:**
* **AF1 (Lỗi lặp lại):** tăng số lần thử; sau 3 lần liên tiếp, gợi ý mở nhật ký chi tiết.

**Acceptance criteria:**
```gherkin
Scenario: Thử lại chỉ bản lỗi
  Given bản VI "PUBLISHED" và bản EN "FAILED"
  When người dùng bấm "Thử lại CMS"
  Then bot chạy từ bước 7
```

## FRD-PUB-05. Xem trên web
**Giai đoạn:** MVP
**Overview:** Mở nhanh trang sản phẩm trên m2mstore.vn.
**Vai trò:** Nhân viên marketing.

**Kịch bản chính:**
1. Với sản phẩm đã đăng, nút "Xem trên web" hoặc liên kết VI/EN mở `cms_url` ở tab mới.
2. Sản phẩm chỉ có một bản thì chỉ hiện liên kết của bản đó.

**Kịch bản ngoại lệ:**
* **AF1 (Chưa có `cms_url`):** nút mờ.

---

# PHẦN H: HELP

## FRD-HELP-01. Hướng dẫn, video, ghi chú
**Giai đoạn:** 3 (MVP chỉ có nội dung tĩnh)
**Overview:** Giúp người dùng mới và lưu lại kinh nghiệm.
**Vai trò:** Mọi người dùng.

**Pre-conditions:** Mở tab Help.
**Post-conditions:** Nội dung hiển thị; nội dung tự thêm được lưu.

**Kịch bản chính:**
1. Cột trái là mục lục (Bắt đầu nhanh, Quy trình 4 bước, Video hướng dẫn, Ghi chú kinh nghiệm, Xử lý lỗi thường gặp, Câu hỏi thường gặp) và ô "Tìm trong hướng dẫn" lọc nội dung.
2. Mục "Quy trình 4 bước" mô tả: Nhập liệu, Chạy Giai đoạn 1, Review, Publish.
3. Mục "Video hướng dẫn" liệt kê video (tiêu đề, liên kết); bấm để mở; nút "+ Thêm video (dán link hoặc chọn file)".
4. Mục "Ghi chú kinh nghiệm" liệt kê ghi chú có nhãn (Nhập liệu, Review, Lỗi, Ảnh); nút "+ Thêm ghi chú"; người dùng sửa, xóa ghi chú.

**Kịch bản ngoại lệ:**
* **AF1 (Chưa có video/ghi chú):** hiện "Chưa có nội dung" kèm nút thêm.

**Acceptance criteria:**
```gherkin
Scenario: Thêm ghi chú kinh nghiệm
  When người dùng thêm ghi chú "Luôn nạp ảnh trước khi bấm Gắn ảnh"
  Then ghi chú xuất hiện trong mục "Ghi chú kinh nghiệm"
  And còn lại sau khi tải lại trang
```

---

# PHẦN I: YÊU CẦU PHI CHỨC NĂNG

> Các con số là **mục tiêu đề xuất**. Ở Giai đoạn 0 cần đo thời gian làm tay hiện tại để chốt lại.

| Mã | Chủ đề | Yêu cầu |
| :--- | :--- | :--- |
| **NFR-01** | Người dùng và môi trường | Một máy Windows 10/11, **một người dùng** tại một thời điểm, Chrome cài sẵn. Ứng dụng chạy cục bộ (NiceGUI), không cần đăng nhập ứng dụng. |
| **NFR-02** | Thời gian phản hồi giao diện | Thao tác thường (lọc, sửa ô, chuyển tab) phản hồi dưới 300 ms; bảng List mượt với 1.000 dòng. Tác vụ nặng luôn chạy nền (GR-1). |
| **NFR-03** | Thời gian xử lý | Cắt trang PDF dưới 5 giây mỗi sản phẩm. Mỗi lần gọi AI có thời gian chờ tối đa 60 giây và thử lại tối đa 3 lần (chờ tăng dần) khi lỗi 429/503. Dịch bản English dưới 10 giây mỗi sản phẩm. Đăng một sản phẩm đủ hai bản dưới 5 phút. Giải nén gói ảnh 500 MB dưới 2 phút. |
| **NFR-04** | Ổn định bot CMS | Không dùng ngủ cố định; chờ theo điều kiện (phần tử hiện, request xong) với thời gian chờ tối đa 30 giây mỗi bước. Mọi selector nằm trong một Page Object. **Một trình duyệt CMS tại một thời điểm** (hàng đợi). Không né captcha hay kiểm tra người dùng (Phụ lục B mục 6). |
| **NFR-05** | Sao lưu | Tự sao lưu `rpa_store.db` mỗi ngày lần đầu mở ứng dụng, bằng SQLite backup API, vào `storage/backups/` và giữ 14 bản gần nhất. Thư mục `storage/` do người dùng sao lưu theo lịch riêng (ghi trong Help). Có nút "Sao lưu ngay" trong Settings (giai đoạn 2). |
| **NFR-06** | Nhật ký | Ghi file `logs/app.log` xoay vòng (10 MB × 5 file) và bảng `onboarding_logs` cho từng sản phẩm. **Không** ghi API Key, mật khẩu hay nội dung `.env` vào log. |
| **NFR-07** | Ảnh và trace khi lỗi | Khi một bước CMS lỗi: lưu ảnh chụp màn hình và Playwright trace vào `storage/errors/{product_id}/{thời điểm}/`, giữ 30 ngày; liên kết "Xem log đầy đủ" ở Publish mở được các file này. |
| **NFR-08** | Bảo mật | Bí mật chỉ trong `.env` (đã nằm trong `.gitignore`); `.env.example` chỉ chứa giá trị mẫu; giao diện che bằng `*` sau khi lưu. Khuyến nghị bật quét bí mật trước khi commit. |
| **NFR-09** | Toàn vẹn khi sự cố | Tắt ứng dụng hay mất điện giữa chừng không làm hỏng dữ liệu (SQLite WAL, ghi theo transaction); khi mở lại, sản phẩm đang chạy dở trở về trạng thái trước bước đó và chạy lại được (FRD-GEN-02). |
| **NFR-10** | Kiểm thử | Unit test cho: tách dải trang và dải ảnh, lấy số từ tên file, tạo slug, kiểm tra đầu ra AI (số từ khóa, giới hạn ký tự, không có tên thương hiệu), chuyển trạng thái. Kiểm thử luồng CMS bằng tay trên một sản phẩm nháp trước mỗi lần đổi selector. |

---

## Phụ lục A: Danh sách thông điệp cố định
| Ngữ cảnh | Thông điệp |
| :--- | :--- |
| Lưu CMS / API | "Lưu thành công" |
| Lưu cấu hình Review | "Đã lưu cấu hình Review" |
| Tạo danh mục trùng | "Danh mục đã tồn tại" |
| Gán danh mục | "Đã gán danh mục “x” cho n dòng" |
| Thiếu ảnh khi gắn | "<Model>: thiếu ảnh số x, hãy nạp thêm trong Thư viện" |
| Catalog trùng | "File này đã có trong thư viện (trùng nội dung), không nạp lại" |
| Xóa catalog đang dùng | "Còn n sản phẩm đang dùng catalog này, hãy chuyển sang catalog khác trước" |
| Xóa gói đang dùng | "Gói đang dùng, hãy chọn gói khác trước khi xóa" |
| Thêm ảnh vào gói | "Đã thêm n ảnh vào gói “x”" |
| Xóa prompt mặc định | "Không xóa được prompt mặc định" |
| Xóa biến thể đang dùng | "Đang dùng, hãy chọn biến thể khác làm đang dùng trước" |
| Chạy lại prompt | "Đã chạy lại bằng prompt <mã>" |
| Duyệt xong | "<Model> đã duyệt. Chuyển sang <Model kế>" |
| Đăng xong | "<Model> đã đăng cả bản VI và EN" |
| Hàng đợi rỗng | "None" / "Không còn sản phẩm nào cần duyệt" |

## Phụ lục B: Giả định và câu hỏi còn mở
1. **Gói ảnh theo sản phẩm hay theo brand?** Thiết kế hiện dùng một **gói đang dùng cho cả brand**; cột `products.image_pack_id` đã dự phòng nếu cần chọn gói riêng từng sản phẩm.
2. **Giới hạn dung lượng nạp** (catalog PDF, gói ảnh) cần chốt số cụ thể (đề xuất: PDF 200 MB, gói ảnh 500 MB, 2000 file).
3. **Danh mục dùng chung mọi brand** (như prototype). Nếu cần danh mục riêng theo brand thì thêm `brand_id` vào `categories`.
4. ~~Thư viện dịch máy~~ **Đã chốt:** Google Cloud Translation API (`format=html`). Còn cần thử chất lượng trên mẫu nội dung thật và ước tính chi phí theo số ký tự mỗi tháng.
5. **Cơ chế đồng bộ nhãn CMS (FRD-CAT-03)** cần xác nhận selector thật của ô danh mục từ codegen.
6. **Xác minh người dùng của website (captcha, kiểm tra bot):** bot không né; nếu CMS hay trang nào yêu cầu thì bước đó báo lỗi để người dùng xử lý thủ công.
