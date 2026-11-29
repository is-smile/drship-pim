# UI SPEC GIAI ĐOẠN 1 (MVP)
## Dự án: SmartPost RPA (HoReCa Content Automation)

> **Phiên bản MVP 1.0 (28/11/2026).** Chỉ mô tả giao diện cần làm ở **giai đoạn 1**. Bản đầy đủ: `docs/UI_SPEC.md`. Hình tham chiếu: artifact https://claude.ai/artifact/8TQ4BJmuwoXnToKt1kuWZK (mockup vẽ đủ mọi giai đoạn; mục 9 liệt kê phần **bỏ đi** ở MVP).
> Nghiệp vụ: `docs/mvp/FRD_MVP.md`.

---

## 1. Nguyên tắc chung

### 1.1. Khung hiển thị
* Thiết kế chuẩn **1440 × 900**; nội dung co giãn theo chiều ngang; thanh menu cao 44 px cố định ở trên.
* Giao diện tiếng Việt; giữ các nhãn kỹ thuật tiếng Anh như mockup: Link, Page, Model, Image, Product, Status, Keyword, Short description, Content, Adjust, Save / Next.

### 1.2. Màu và kiểu chữ
| Token | Giá trị | Dùng cho |
| :--- | :--- | :--- |
| `bg-page` | `#F4F5F8` | Nền trang |
| `bg-card` | `#FFFFFF` | Thẻ, bảng, hộp thoại |
| `nav-bg` | `#1F2430` | Thanh menu; tab đang chọn nền `#2C3447`, gạch chân `#5B8CFF`; chữ tab chưa chọn `#C3CAD9` |
| `primary` | `#2457D6` (đậm: `#1A47B8`) | Nút chính, liên kết, viền chọn |
| `primary-soft` | `#EEF3FF` | Nền dòng/thẻ đang chọn |
| `text` | `#1B1F29` | Chữ chính |
| `text-muted` | `#5B6475` | Nhãn, ghi chú |
| `border` | `#D5DAE3` (nhạt `#E3E6EC`) | Viền, đường kẻ |
| `danger` | `#A4161A`, nền `#FDE0E0` | Lỗi, xóa |
| `warn` | chữ `#7A4A00`, nền `#FFEBC2` / `#FFF7E0` | Cảnh báo |
| `success` | chữ `#14602C`, nền `#D6F2DE` | Thành công, "Đang dùng" |

Font **Inter** (dự phòng `system-ui`). Tiêu đề trang 22 px/700; tiêu đề thẻ 15 px/700; nội dung 13–14 px; nhãn bảng 12 px/700 chữ hoa; chip 12 px/600.

### 1.3. Thành phần dùng chung
| Thành phần | Quy cách |
| :--- | :--- |
| **Nút thường** | Cao 40 px (nút chính trên trang 44 px), viền `border`, bo 8 px, chữ 13 px/600 |
| **Nút chính** | Nền `primary`, chữ trắng; khóa: mờ 40%, con trỏ `not-allowed` |
| **Nút nguy hiểm** | Chữ `danger`; không được phép thì mờ 40% nhưng vẫn bấm được để hiện lý do |
| **Ô nhập** | Cao 44 px (trong hộp thoại 34–36 px), viền `border`, bo 8 px; lỗi: viền đỏ + dòng chữ lỗi dưới ô |
| **Chip** | Bo tròn, đệm 4×10 px, màu theo 1.4 |
| **Thẻ** | Nền trắng, viền `border`, bo 10 px |
| **Hộp thoại** | Nền mờ `rgba(20,24,40,.55)`; hộp bo 14 px, bóng đổ; nút "×" góc phải trên |
| **Toast** | Giữa dưới (cách đáy 28 px), nền `#1F2430`, chữ trắng 14 px/600, tắt sau ~2,6 giây, `role="status"` |
| **Tab** | Gạch chân 3 px `primary` khi chọn, chữ `primary` 600; chưa chọn `text-muted` 500 |
| **Vòng quay** | Dùng trên nút hành động khi tác vụ nền đang chạy; nút khóa |

Với NiceGUI: `ui.dialog` (Thư viện, hộp xác nhận), `ui.timer` (đồng hồ), `ui.upload` (nạp file), `ui.aggrid` (bảng List), `ui.notify` tùy biến thành toast.

### 1.4. Chip trạng thái sản phẩm
| Trạng thái | Nhãn | Nền | Chữ |
| :--- | :--- | :--- | :--- |
| `PENDING` | Chờ xử lý | `#E8EBF1` | `#3B4252` |
| `RAW_EXTRACTED` | Đã lấy dữ liệu | `#DCE8FF` | `#1A47B8` |
| `AI_FAIL` | AI lỗi | `#FDE0E0` | `#A4161A` |
| `AI_GENERATED` | AI đã sinh | `#FFEBC2` | `#7A4A00` |
| `REVIEWED` | Đã duyệt | `#D4F1EE` | `#0B5F59` |
| `IMAGE_SYNCED` | Đã gắn ảnh | `#E9E0FF` | `#5329AE` |
| `CMS_FAIL` | CMS lỗi | `#FDE0E0` | `#A4161A` |
| `PUBLISHED` | Đã đăng | `#D6F2DE` | `#14602C` |

### 1.5. Truy cập
* Nút chỉ có biểu tượng phải có `aria-label` ("Thêm brand mới", "Đóng thư viện", "Xác nhận tên sản phẩm", "Giảm", "Tăng").
* Hộp thoại: `role="dialog"`, `aria-label`, Esc để đóng, giữ tiêu điểm trong hộp.
* Chip luôn có chữ, không chỉ phân biệt bằng màu. Vòng tiêu điểm 2 px `primary`. Mục tiêu bấm tối thiểu 36–44 px.

---

## 2. Thanh menu
* Cao 44 px, nền `nav-bg`; trái: ô vuông xanh + "SmartPost RPA" (14 px/700).
* Tab theo thứ tự: **List, Review, Publish, Settings, Help**. Tab Review có số đếm hàng đợi ("Review · 3") khi > 0.

---

## 3. Màn hình List (artboard 1)

### 3.1. Bố cục
Hai cột, đệm 16 px, khoảng cách 16 px:
* **Cột trái 300 px: Brand.** Tiêu đề "Brand" và nút "+" 32 × 32 (`aria-label="Thêm brand mới"`). Bấm "+" chèn một thanh nhập tên ở đầu danh sách (FRD-LIST-02).
* **Cột phải: thanh công cụ, bảng, thanh dưới.**

### 3.2. Thẻ Brand
* Brand đang chọn: viền 2 px `primary`, đầu thẻ nền `primary-soft`, mũi tên mở/đóng. Brand khác: một dòng "Tên" và "n chờ duyệt".
* Mở rộng: lưới 2 cột nhãn / giá trị: **Tổng sản phẩm, Chờ duyệt, Đã đăng, Lỗi (AI / CMS)** (chữ đỏ khi > 0), **Lần đăng cuối, Ngày tạo brand, Catalog PDF** ("n file (mặc định: tên)"), **Ảnh Canva đã nạp** ("n ảnh · n gói").
* Cuối thẻ: hai nút cao 44 px chia đôi: **"Catalog PDF"** và **"Nạp ảnh .zip"**.

### 3.3. Thanh công cụ
Trái sang phải: ô lọc giãn hết chỗ (placeholder "Lọc theo model, tên sản phẩm, trạng thái, danh mục…") → nút **"Danh mục"** (mở hộp Quản lý danh mục, mục 3.6) → nút **"Thư viện"** (viền `primary`, chữ `#1A47B8`) → **"Import Excel"** → nút chính **"+ Thêm sản phẩm"**.

### 3.4. Bảng (AG Grid)
Cột: **Ảnh 48 | Link 130 | Page 64 | Model 100 | Image 110 | Danh mục 140 | Product (giãn) | Status 132 | Hành động 130**. Hàng tiêu đề 44 px, nền `bg-page`, chữ hoa 12 px. Hàng dữ liệu cao 56–60 px, kẻ `#E3E6EC`.

| Cột | Hiển thị | Sửa trực tiếp |
| :--- | :--- | :--- |
| Ảnh | Thumbnail 44 × 44 (ô xám khi chưa gắn) | Không |
| Link | Liên kết xanh, cắt "…" nếu dài; "—" xám nếu trống | Khi `PENDING` |
| Page | Dải trang, vd `16-17` | Khi `PENDING` |
| Model | Chữ đậm | Có |
| Image | Dải ảnh; **dưới giá trị chữ đỏ 11 px/700 "thiếu ảnh x"** khi thiếu | Đến hết `REVIEWED` (viền xanh 2 px khi đang sửa) |
| Danh mục | Tên, gạch chân nét đứt `#8A93A6`; "—" xám nếu chưa phân loại | Trước `PUBLISHED`: thả xuống gồm "Chưa phân loại", các danh mục (xếp A-Z), đường kẻ, "Quản lý danh mục…" |
| Product | Tên; "(chưa có)" xám nếu trống | Trước `PUBLISHED` |
| Status | Chip (1.4) | Không |
| Hành động | Nút viền 36 px theo bảng FRD-LIST-05; đỏ cho "Thử lại AI", "Thử lại CMS"; vòng quay khi đang chạy | Không |

Ô sai cú pháp: viền đỏ, chú giải dưới ô ("Chỉ nhận số, dấu - và dấu ,").
Thanh dưới bảng (44 px, nền `bg-page`): "Tổng **n** dòng · đang lọc **m**"; bên phải tiến trình nền ("Đang chạy nền: SK-2030 · Gọi AI").

### 3.5. Trạng thái
| Trạng thái | Hiển thị |
| :--- | :--- |
| Chưa có danh mục nào | Thả xuống ở ô Danh mục chỉ có "Chưa phân loại" và "Quản lý danh mục…" |
| Chưa có brand | Cột phải: "Chưa có brand. Bấm + để tạo brand đầu tiên." |
| Brand trống | Bảng trống, dòng gợi ý và hai nút "+ Thêm sản phẩm", "Import Excel" |
| Đang chạy nền | Nút hành động có vòng quay và khóa; chip không đổi cho đến khi xong |
| Kết quả Import | Toast "Đã nhập n sản phẩm"; nếu có dòng bỏ qua, ô sai hoặc tên danh mục chưa có, thêm hộp nhỏ liệt kê dòng cần sửa |
| Import sai tên cột | Hộp lỗi "Thiếu cột: ..." kèm danh sách cột hợp lệ: Link, Page, Model, Image, Product, Danh mục |

### 3.6. Hộp thoại Quản lý danh mục (artboard "Quản lý danh mục", bản MVP)
Rộng **720 px**, `aria-label="Quản lý danh mục"`:
* Đầu hộp: tiêu đề "Quản lý danh mục", nút "×"; hàng ô "Tên danh mục mới" + nút "+ Tạo" (khóa khi ô trống).
* Bảng: **Danh mục (đúng chữ trên CMS) | SP | Sửa tên | Xóa**.
  * "SP": số sản phẩm đang gán.
  * "Xóa" chữ đỏ; còn sản phẩm thì hỏi xác nhận (FRD-CAT-01 AF3).
* Chú giải dưới bảng: "Tên danh mục phải **đúng chữ** trong ô “Thể Loại” của CMS. Khi đăng, bot gõ tên này vào ô tìm kiếm và chỉ chọn khi có đúng một kết quả trùng khớp; không khớp hoặc trùng nhiều mục thì báo CMS lỗi, không đoán."
* Trống: "Chưa có danh mục. Gõ tên ở trên và bấm “+ Tạo”."
* **Khác mockup:** bỏ cột "Khớp CMS" (tên = nhãn CMS) và "Khớp CMS (English)", trạng thái vàng "Thiếu EN", khối "Đồng bộ danh sách từ CMS" (giai đoạn 2).

---

## 4. Hộp thoại Thư viện (artboard 6a, 6b, 6c)

### 4.1. Khung
Hộp **1080 × 760** (tối thiểu 900 px rộng), giữa màn hình. Đầu hộp: "Thư viện" (18 px/700), chip "Brand: <tên>" (nền `primary-soft`), nút "×" (`aria-label="Đóng thư viện"`). Hai tab: **"Catalog PDF (n)"** và **"Kho ảnh (n gói)"**.

### 4.2. Tab Catalog PDF
* **Cột trái (giãn):** nhãn "CATALOG PDF CỦA BRAND · n"; mỗi catalog một thẻ: dòng 1 tên (14 px/700), dòng 2 "n trang · nạp ngày dd/mm/yyyy", dòng 3 "Đang dùng cho n sản phẩm" hoặc "Chưa sản phẩm nào dùng"; bên phải chip **Mặc định** (xanh) hoặc **Phụ** (xám) và ba nút **"Mở PDF"**, "Đặt mặc định", "Xóa" (đỏ; mờ 40% khi còn sản phẩm dùng).
* **Cột phải (380 px):** vùng nạp nét đứt cao 120 px: "Kéo thả file PDF vào đây" / "hoặc bấm để chọn. Chỉ .pdf, tối đa 200 MB, trùng nội dung sẽ bị chặn". Dưới đó ghi chú "Bấm “Mở PDF” để tra số trang điền cột Page trong List".
* **Khác mockup:** không có lưới ảnh thu nhỏ trang (giai đoạn 3). "Mở PDF" mở `/media/catalogs/...` ở tab mới.

### 4.3. Tab Kho ảnh: ban đầu (artboard 6b)
* **Cột trái (360 px):** "GÓI ẢNH CỦA BRAND · n"; thẻ mỗi gói: tên đậm + chip "Đang dùng" (xanh) / "Không dùng" (xám); "<file nguồn> · nạp ngày ... · n ảnh"; "Số ảnh có: 1, 2, 3, 4" (dải gọn: "1-40, 42"); nút "Dùng gói này", "Xóa gói" (mờ nếu đang dùng).
* **Cột phải:** vùng nạp nét đứt cao 150 px "Kéo thả gói ảnh .zip vào đây" / "hoặc bấm để chọn. Sau khi nạp sẽ có bước xem trước, chưa ghi gì vào kho"; thẻ "Quy tắc nhận ảnh" 4 gạch đầu dòng (số thứ tự là số đầu tiên trong tên file; dải "1-3, 5" gắp theo số này, số nhỏ nhất là Thumbnail; chỉ nhận jpg, jpeg, png, webp; trùng số giữ ảnh đầu).
* **Khác mockup:** bỏ dòng trạng thái UnRAR; chữ ".zip / .rar" đổi thành ".zip".

### 4.4. Tab Kho ảnh: xem trước (artboard 6c)
Cột phải đổi thành:
1. "XEM TRƯỚC: <TÊN FILE>" và chữ nhỏ "Chưa ghi vào kho".
2. Hàng chip: "n ảnh hợp lệ" (xanh), "n trùng số" (vàng), "n không có số" (vàng), "n sai định dạng" (đỏ), "n file hệ thống bỏ qua" (xám).
3. Lưới 4 cột: ô viền 2 px (xanh nhạt = hợp lệ; vàng = trùng/không số; đỏ + mờ 70% = sai định dạng); ảnh cao 64 px có **số nhận ra** ở giữa (18 px/700, "—" nếu không có); dưới là tên file và nhãn trạng thái. Lưới cuộn trong khung.
4. Dòng nhắc nền vàng: "Sau khi nạp, gói có số: ... Mọi dải ảnh trong List đều đủ ảnh." hoặc "... List còn thiếu ảnh số x."
5. "Ghi vào" (radio): "Thêm vào gói “<tên>” (trùng số sẽ được hỏi lại)" và "Tạo gói mới tên [ô nhập, mặc định "Canva đợt n"]".
6. Góc phải dưới: "Hủy" và nút chính **"Xác nhận nạp n ảnh"** (khóa khi n = 0).

### 4.5. Trạng thái
| Trạng thái | Hiển thị |
| :--- | :--- |
| Đang đọc file | Vùng nạp có vòng quay và "Đang đọc gói ảnh…" / "Đang đọc PDF…"; nút khác khóa |
| Lỗi nạp | Thẻ đỏ trong vùng nạp với thông điệp theo FRD-LIB-02, 04 |
| Chưa có catalog / gói | "Chưa có catalog. Kéo thả file PDF để bắt đầu." / "Chưa có gói ảnh. Kéo thả file .zip." |
| Đóng khi đang xem trước | Hộp xác nhận "Bỏ gói ảnh đang xem trước?" |
| Trùng số khi thêm vào gói | Hộp xác nhận liệt kê số trùng, nút "Thay tất cả" / "Giữ ảnh cũ" |

---

## 5. Màn hình Review (artboard 4a, 4b)

### 5.1. Bố cục
* **Cột trái 280 px: "Hàng đợi duyệt · n".** Ô "Tìm model trong hàng đợi"; nhóm theo brand; mỗi sản phẩm một nút: Model trái (dấu "›" ở sản phẩm đang duyệt), nhãn "Đang duyệt" / "Chờ" phải; đang duyệt nền `primary-soft`, viền `primary`. Dưới hàng đợi: thẻ tóm tắt ảnh "Thumbnail" và "Gallery · n ảnh" theo dải ảnh (chỉ hiển thị, chưa gắn).
* **Cột giữa (giãn): thanh trên + các trường.**
* **Cột phải (~40%): PDF** của sản phẩm trong `<iframe>` trình xem PDF của trình duyệt.

### 5.2. Thanh trên cột giữa
Tên sản phẩm đang duyệt; nhãn **"Lasting"** kèm "mặc định 60s" và **đồng hồ** (24 px/700; "— s" xám khi chưa xác nhận tên); thanh tiến độ mảnh; nút **"Adjust (tạm dừng đếm giờ)"** (đổi thành "Tiếp tục" khi tạm dừng); nút chính **"Save / Next"** (44 px). Hai nút khóa ở bước tên.

### 5.3. Bước 1: tên sản phẩm (artboard 4a)
* Ô "Product name" (44 px) và nút vuông 44 × 44 "✓" (`aria-label="Xác nhận tên sản phẩm"`, khóa khi ô trống).
* Cảnh báo vàng dưới ô khi tên chứa tên brand.
* Các ô Keyword, Short description, Content ở dạng khóa với chữ "Chờ bạn xác nhận tên sản phẩm…".
* Sau khi xác nhận: dòng nhỏ "Slug: may-rua-chen-..." dưới ô tên; nếu tên đã đổi so với đề xuất, hộp hỏi "Tên đã đổi. Sinh lại nội dung theo tên mới?" ("Giữ nội dung" / "Sinh lại").

### 5.4. Bước 2: nội dung tiếng Việt (artboard 4b, chỉ phần tab "Tiếng Việt")
Không có dải tab (chỉ một bản VI) và **không có nút "Prompt · x.y ▾"**.
| Trường | Thành phần | Chú thích |
| :--- | :--- | :--- |
| Product name | ô 1 dòng, khóa sau khi xác nhận; liên kết nhỏ "Sửa tên" mở lại bước 1 (đồng hồ dừng) | |
| Danh mục | dòng chỉ đọc "Danh mục: <tên>" (hoặc "Chưa phân loại") | Gán ở List |
| Keyword | ô nhiều dòng + bộ đếm "n / 10 từ khóa" | Đỏ khi khác cấu hình |
| Short description | ô nhiều dòng + bộ đếm "n / 480 ký tự" | Đỏ khi vượt |
| Content | ô nhiều dòng chứa HTML; công tắc **"Xem trước" / "Mã HTML"** | Vàng khi HTML có thẻ chưa đóng |

### 5.5. Trạng thái
| Trạng thái | Hiển thị |
| :--- | :--- |
| Hàng đợi rỗng | Thẻ giữa: "None" (22 px/700), "Không còn sản phẩm nào cần duyệt.", nút "Về danh sách" |
| Chưa xác nhận tên | Đồng hồ "— s", Adjust và Save / Next khóa |
| Đang sinh lại nội dung | Các ô nội dung mờ, vòng quay, chữ "Đang sinh lại nội dung theo tên mới…" |
| Vừa lưu một ô | Chữ nhỏ xám "Đã lưu hh:mm:ss" ở góc phải thanh trên (mỗi ô lưu thật khi bấm ra ngoài) |
| Đang đếm | Đồng hồ giảm mỗi giây; thanh tiến độ theo tỉ lệ còn lại; dưới 10 giây đồng hồ màu đỏ |
| Tạm dừng | Đồng hồ đứng, nút "Tiếp tục" |
| Hết giờ | Tự lưu và chuyển (theo cấu hình), toast |
| Không có PDF | Cột phải: "Chưa có tài liệu PDF" và "Mở trang nguồn ↗" |

---

## 6. Màn hình Publish (artboard 3, bản cắt cho VI)

### 6.1. Bố cục
Đệm 16 px. Từ trên xuống: đầu trang (tên brand, chọn brand bằng ô thả xuống, dòng "CMS: m2mstore · <trạng thái phiên>", nút chính **"▶ Đăng n sản phẩm sẵn sàng"**); hàng thẻ lọc; bảng (trái) và **panel chạy** (phải, 380 px).

### 6.2. Hàng thẻ lọc
Năm thẻ có chấm màu, nhãn, số: **Tất cả, Sẵn sàng đăng, Đang đăng, CMS lỗi, Đã đăng**. Thẻ chọn viền 2 px `primary`.

### 6.3. Bảng
Cột: **Model | Product | Danh mục | Trạng thái CMS | Đăng lúc | Bài viết | Hành động**.
* **Danh mục:** tên, hoặc "Chưa phân loại" (xám).
* **Trạng thái CMS:** một chip: Sẵn sàng đăng, Trong hàng đợi (n), Đang đăng, CMS lỗi, Đã đăng.
* **Đăng lúc:** "09:38 hôm nay", "14/09/2026" hoặc "—".
* **Bài viết:** "#<id> ↗ m2mstore.vn" khi đã đăng, "—" nếu chưa.
* **Hành động:** "Đăng CMS", "Dừng" (đỏ, khi đang đăng), "Thử lại CMS" (đỏ), "Xem trên web". Dòng đang đăng nền `#F3F7FF`.
* **Khác mockup:** bỏ chip EN và liên kết `/en`.

### 6.4. Panel chạy (6 bước)
Đầu panel: "Đang đăng <Model> · <tên>" và nút "Dừng"; dòng "Bước n / 6 · còn n sản phẩm trong hàng đợi". Sáu dòng bước, biểu tượng: xong (✓ nền xanh nhạt), đang chạy (• nền `primary`, chữ đậm), chưa tới (vòng trống, xám), lỗi (! nền đỏ nhạt), bỏ qua (– xám, chữ gạch ngang nhạt):
1. Đăng nhập CMS và tìm sản phẩm (theo tên)
2. Điền tên, keywords, slug
3. Chọn danh mục (bỏ qua khi "Chưa phân loại")
4. Dán mô tả và bảng HTML
5. Tải ảnh Thumbnail và Gallery
6. Lưu bản tiếng Việt

Dưới là khung **"Nhật ký"**: "hh:mm:ss ✓ <việc xong>" / "hh:mm:ss … <việc đang làm>" / "hh:mm:ss ⚠ <cảnh báo>", chữ đơn cách, tự cuộn. Khi không đăng gì: "Chưa có phiên đăng nào. Bấm “Đăng” để bắt đầu."

### 6.5. Thẻ lỗi
Nền và viền đỏ nhạt, hiện trên bảng khi lọc "CMS lỗi" hoặc khi chọn dòng lỗi: "<Model> · CMS lỗi · Bước n: <nhãn>", thông báo lỗi (vd "Hết thời gian chờ ô “Ảnh đại diện” (30s). Nội dung AI đã lưu nên thử lại không tốn token AI."), thời điểm, nút **"Thử lại CMS"**, liên kết **"Xem log đầy đủ"** (mở thư mục lỗi). Sau 3 lần lỗi liên tiếp thêm dòng "Đã lỗi 3 lần, hãy xem log hoặc đăng thủ công".

### 6.6. Trạng thái
| Trạng thái | Hiển thị |
| :--- | :--- |
| Chưa có sản phẩm sẵn sàng | Bấm nút đăng: toast "Chưa có sản phẩm sẵn sàng"; bảng có dòng gợi ý |
| Đang đăng | Bước hiện tại nền xanh; bấm đăng sản phẩm khác: thêm vào hàng đợi, toast vị trí |
| Xong | Chip "Đã đăng"; toast "<Model> đã đăng bản tiếng Việt" |
| Lỗi | Bước lỗi đỏ; thẻ lỗi hiện |
| Chưa phân loại | Đăng bình thường; bước 3 hiện "bỏ qua"; Nhật ký có dòng "⚠ Sản phẩm chưa phân loại, bỏ qua chọn danh mục" |

---

## 7. Màn hình Settings (artboard 2, 2b)

Tiêu đề "Settings" (22 px/700); **hai tab**: **"Thông tin tài khoản CMS và API Key" | "Cấu hình Review"**. Khung giữa rộng tối đa 720 px. (Tab "Prompt" ở giai đoạn 3.)

### 7.1. Tab Thông tin tài khoản CMS và API Key
* Dải "Lưu thành công" (nền `#D6F2DE`, ✓) sau khi lưu.
* Hàng đôi: **"Nhà cung cấp AI (LLM)"** hiển thị "Google Gemini" chỉ đọc (chú thích "Nhà cung cấp khác: giai đoạn 3") và **"Tên model"** (mặc định `gemini-2.5-flash`).
* **"API Key Gemini"** (ô mật khẩu; chú thích "Dùng cho đề xuất tên và sinh nội dung").
* **"Tài khoản CMS (email / user)"**, **"Mật khẩu CMS"**.
* Hộp thông tin xanh: "Thông tin được lưu trong file .env trên máy này, không ghi vào database nên có thể chia sẻ file .db an toàn. Sau khi lưu, các ô được che bằng dấu *."
* Hàng nút: **"Sửa thông tin"** (trái), **"Lưu"** (phải; mờ sau khi lưu).
* Đã lưu: ô bí mật "••••" chỉ đọc nền xám. Đang sửa: ô bí mật trống với placeholder "Để trống nếu giữ nguyên".
* **Khác mockup:** bỏ thả xuống nhà cung cấp, ô Base URL, dòng UnRAR, ô API Key dịch máy.

### 7.2. Tab Cấu hình Review
Một thẻ trắng, mỗi hàng nhãn đậm + chú thích nhỏ bên trái, điều khiển bên phải, kẻ ngăn:
1. **Số từ khóa SEO**: "−" (`aria-label="Giảm"`), ô số 64 px, "+" (`aria-label="Tăng"`).
2. **Giới hạn ký tự mô tả ngắn**: ô số 88 px + "ký tự".
3. **Đồng hồ đếm (Lasting)**: ô số 88 px + "giây".
4. **Khi đồng hồ về 0**: hai radio ("Chỉ chuyển sang sản phẩm kế nếu tên đã được xác nhận" mặc định; "Dừng chờ, không tự chuyển").

Chân thẻ: "Khôi phục mặc định" (trái); phải: chữ vàng "● Có thay đổi chưa lưu" và nút chính "Lưu".
**Khác mockup:** bỏ hàng "Dịch nội dung sang tiếng Anh".

---

## 8. Màn hình Help (artboard 5, bản tĩnh)
Hai cột:
* **Trái:** mục lục: Bắt đầu nhanh, **Quy trình 4 bước**, Xử lý lỗi thường gặp, Sao lưu dữ liệu. Mục đang xem nền `primary-soft`, chữ `#1A47B8` đậm.
* **Phải:** nội dung Markdown từ `ui/help/*.md`. Mục "Quy trình 4 bước" là bốn thẻ có số trong vòng tròn xanh: 1 Nhập liệu, 2 Chạy GĐ1 và AI, 3 Review, 4 Gắn ảnh và Publish.
* **Khác mockup:** bỏ ô tìm, khối video, ghi chú kinh nghiệm và các nút thêm/sửa.

---

## 9. Phần trong mockup **không làm** ở MVP
| Artboard / thành phần | Giai đoạn |
| :--- | :--- |
| List: ô chọn dòng, thanh chọn nhiều dòng (gán danh mục hàng loạt), nút kính lúp | 2 |
| List: thẻ brand dòng "Danh mục đã tạo" | 2 |
| Find & Replace (dialog) | 2 |
| Quản lý danh mục: cột "Khớp CMS (English)", trạng thái "Thiếu EN", "Đồng bộ danh sách từ CMS" | 2 |
| 4c Review: Thuộc tính và danh mục (AI gợi ý danh mục, thuộc tính) | 2 |
| 4d Review: English (dịch máy) | 2 |
| Publish: chip EN, điền thuộc tính, bước 7-9, liên kết `/en` | 2 |
| Settings: ô API Key Google Cloud Translation, hàng "Dịch nội dung sang tiếng Anh" | 2 |
| 4e Review: ngăn kéo Prompt; mọi nút "Prompt · x.y ▾" | 3 |
| 4f Review: Nội dung khác | 3 |
| 2c Settings: Prompt | 3 |
| Thư viện: lưới ảnh trang PDF, nhận `.rar`, dòng UnRAR | 3 |
| Settings: nhiều nhà cung cấp LLM, Base URL | 3 |
| Help: video, ghi chú sửa được, tìm kiếm | 3 |

## 10. Bảng đối chiếu màn hình và FRD (MVP)
| Màn hình | Artboard tham chiếu | FRD |
| :--- | :--- | :--- |
| List | 1 | FRD-LIST-01, 02, 05, 06, 07 |
| Quản lý danh mục | "Quản lý danh mục" (bỏ cột EN) | FRD-CAT-01 |
| Thư viện: Catalog | 6a (không lưới trang) | FRD-LIB-01..03 |
| Thư viện: Kho ảnh | 6b, 6c | FRD-LIB-04..06 |
| Review | 4a, 4b (chỉ tab Tiếng Việt) | FRD-REV-01, 02, 03, 08 |
| Publish | 3 (chỉ VI, 6 bước) | FRD-PUB-01, 02, 04, 05, FRD-CAT-02 |
| Settings | 2, 2b | FRD-SET-01, 02 |
| Help | 5 (tĩnh) | FRD-HELP-01 |
