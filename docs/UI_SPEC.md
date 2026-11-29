# UI SPEC: ĐẶC TẢ GIAO DIỆN
## Dự án: SmartPost RPA (HoReCa Content Automation)

> **Phiên bản 1.0.** Nguồn tham chiếu hình ảnh: artifact https://claude.ai/artifact/8TQ4BJmuwoXnToKt1kuWZK (canvas có các artboard 1 đến 6c; mở Play → "PROTOTYPE bấm được").
> Nghiệp vụ chi tiết nằm ở `docs/FRD.md` (mã FRD-xxx-nn). Tài liệu này mô tả **bố cục, thành phần, trạng thái, nội dung hiển thị** để lập trình NiceGUI.

---

## 1. Nguyên tắc chung

### 1.1. Khung hiển thị
* Thiết kế chuẩn **1440 × 900** (máy tính để bàn). Nội dung chính co giãn theo chiều ngang; thanh menu cao 44 px cố định ở trên.
* Ngôn ngữ giao diện: tiếng Việt. Các nhãn kỹ thuật giữ nguyên tiếng Anh như đã dùng trong mockup: Link, Page, Model, Image, Product, Status, Keyword, Short description, Content, Adjust, Save / Next, Find, Replace.

### 1.2. Màu và kiểu chữ (design tokens)
| Token | Giá trị | Dùng cho |
| :--- | :--- | :--- |
| `bg-page` | `#F4F5F8` | Nền trang |
| `bg-card` | `#FFFFFF` | Thẻ, bảng, hộp thoại |
| `nav-bg` | `#1F2430` | Thanh menu; tab đang chọn nền `#2C3447`, gạch chân `#5B8CFF`; chữ tab chưa chọn `#C3CAD9` |
| `primary` | `#2457D6` (đậm hơn: `#1A47B8`) | Nút chính, liên kết, viền chọn |
| `primary-soft` | `#EEF3FF` | Nền dòng/thẻ đang chọn |
| `text` | `#1B1F29` | Chữ chính |
| `text-muted` | `#5B6475` (phụ: `#3B4252`) | Nhãn, ghi chú |
| `border` | `#D5DAE3` (nhạt: `#E3E6EC`) | Viền thẻ, đường kẻ |
| `danger` | `#A4161A`, nền `#FDE0E0` | Lỗi, xóa |
| `warn` | chữ `#7A4A00`, nền `#FFEBC2` / `#FFF7E0` | Cảnh báo |
| `success` | chữ `#14602C`, nền `#D6F2DE` | Thành công, "Đang dùng" |

Font **Inter** (dự phòng `system-ui`). Cỡ chữ: tiêu đề trang 22 px/700; tiêu đề thẻ 15 px/700; nội dung 13–14 px; nhãn bảng 12 px/700 chữ hoa; chip 12 px/600.

### 1.3. Thành phần dùng chung
| Thành phần | Quy cách |
| :--- | :--- |
| **Nút thường** | Cao 40 px (nút chính trên trang 44 px), viền `border`, bo 8 px, chữ 13 px/600 |
| **Nút chính** | Nền `primary`, chữ trắng; khi bị khóa độ mờ 40%, con trỏ `not-allowed` |
| **Nút nguy hiểm** | Chữ `danger`; khi không được phép thì mờ 40% (vẫn bấm được để hiện giải thích) |
| **Ô nhập** | Cao 44 px (trong hộp thoại có thể 34–36 px), viền `border`, bo 8 px; lỗi: viền đỏ + dòng chữ lỗi dưới ô |
| **Chip** | Bo tròn, đệm 4×10 px; có màu theo ngữ nghĩa ở 1.4 |
| **Thẻ** | Nền trắng, viền `border`, bo 10 px |
| **Hộp thoại** | Nền mờ `rgba(20,24,40,.55)` phủ dưới thanh menu; hộp bo 14 px, bóng đổ; nút đóng "×" góc phải trên |
| **Toast** | Giữa dưới màn hình (cách đáy 28 px), nền `#1F2430`, chữ trắng 14 px/600, tự tắt sau khoảng 2,6 giây, `role="status"` |
| **Tab** | Gạch chân 3 px `primary` khi chọn, chữ `primary` 600; chưa chọn chữ `text-muted` 500 |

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

### 1.5. Truy cập (accessibility)
* Mọi nút chỉ có biểu tượng phải có `aria-label` ("Thêm brand mới", "Tìm và thay thế", "Đóng thư viện", "Đóng ngăn kéo", "Xác nhận tên sản phẩm", "Giảm", "Tăng").
* Hộp thoại: `role="dialog"` và `aria-label`; Esc để đóng; giữ tiêu điểm trong hộp.
* Toast `role="status"`; chip không chỉ phân biệt bằng màu mà có chữ.
* Vòng tiêu điểm: viền 2 px `primary`, cách 2 px.
* Mục tiêu bấm tối thiểu 36–44 px.

---

## 2. Thanh menu (Nav)
* Cao 44 px, nền `nav-bg`. Bên trái: logo ô vuông xanh + chữ "SmartPost RPA" (14 px/700).
* Các tab, theo thứ tự: **List, Review, Publish, Settings, Help**. Tab hiện tại: nền `#2C3447`, chữ trắng, gạch chân `#5B8CFF` 3 px.
* Không có tab Prompt: việc chọn biến thể ở Review, việc quản lý ở Settings → Prompt.

---

## 3. Màn hình List (artboard 1, 6a–6c)

### 3.1. Bố cục
Hai cột, đệm 16 px, khoảng cách 16 px:
* **Cột trái 300 px: danh sách Brand.** Tiêu đề "Brand" và nút "+" (32 × 32, `aria-label="Thêm brand mới"`).
* **Cột phải: thanh công cụ, thanh chọn nhiều dòng (khi cần), bảng, thanh dưới.**

### 3.2. Thẻ Brand
* Brand đang chọn: viền 2 px `primary`, đầu thẻ nền `primary-soft`, mũi tên mở/đóng. Brand khác: một dòng "Tên" và "n chờ duyệt".
* Khi mở rộng hiện lưới 2 cột (nhãn / giá trị): **Tổng sản phẩm, Chờ duyệt, Đã đăng, Lỗi (AI / CMS)** (chữ đỏ), **Lần đăng cuối, Ngày tạo brand, Danh mục đã tạo, Catalog PDF** ("n file (mặc định: tên)"), **Ảnh Canva đã nạp** ("n ảnh · n gói").
* Cuối thẻ: hai nút cao 44 px chia đôi: **"Catalog PDF"** (mở Thư viện tab Catalog) và **"Nạp ảnh .zip / .rar"** (mở Thư viện tab Kho ảnh).

### 3.3. Thanh công cụ
Từ trái sang phải: nút kính lúp 44 × 44 (`aria-label="Tìm và thay thế"`) → ô lọc giãn hết chỗ (placeholder "Lọc theo model, tên sản phẩm, trạng thái…") → nút **"Thư viện"** (viền `primary`, chữ `#1A47B8`) → nút **"Import Excel"** → nút chính **"+ Thêm sản phẩm"**.

### 3.4. Thanh chọn nhiều dòng (chỉ hiện khi có ít nhất một dòng được chọn)
Nền `primary-soft`, viền `primary`, bo 10 px: chữ "Đã chọn n dòng" → nút "Danh mục: <tên> ▾" → nút chính "Áp dụng cho n dòng" → nút chữ "Bỏ chọn".
* **Menu danh mục** (mở dưới nút, rộng 290 px): tiêu đề "Danh mục bạn đã tạo"; mỗi dòng là tên danh mục, mục đang chọn nền `primary-soft`, chữ đậm và dấu ✓; đường kẻ; ô "Tên danh mục mới…" và nút "+ Tạo"; cuối cùng liên kết "Quản lý danh mục (đổi tên, xóa, khớp CMS)…".

### 3.5. Bảng (AG Grid)
Cột (lưới 10 px): **ô chọn 36 | Ảnh 48 (chỉ bản chính thức) | Link 120 | Page 56 | Model 90 | Image 96 | Danh mục 130 | Product (giãn) | Status 132 | Hành động 120**. Hàng tiêu đề cao 44 px, nền `bg-page`, chữ hoa 12 px. Hàng dữ liệu cao tối thiểu 56–60 px, đường kẻ `#E3E6EC`; hàng được chọn nền `#F3F7FF`.

| Cột | Hiển thị | Sửa trực tiếp |
| :--- | :--- | :--- |
| Ảnh | Thumbnail 44 × 44 (nền xám nếu chưa có ảnh) | Không |
| Link | Liên kết xanh, cắt bằng "…" nếu dài; "—" (xám) nếu trống | Có |
| Page | Dải trang, ví dụ `16–17` | Có |
| Model | Chữ đậm | Có |
| Image | Dải ảnh; **dưới giá trị: chữ đỏ 11 px/700 "thiếu ảnh x"** khi thiếu | Có (viền xanh 2 px khi đang sửa) |
| Danh mục | Tên, gạch chân nét đứt `#8A93A6`; "—" nếu chưa phân loại | Có (chọn từ danh sách) |
| Product | Tên; "(chưa có)" xám nếu chưa có | Có |
| Status | Chip (mục 1.4) | Không |
| Hành động | Nút viền 36 px theo bảng ở FRD-LIST-05; nút đỏ cho `AI_FAIL`, `CMS_FAIL` | Không |

Thanh dưới bảng (cao 44–48 px, nền `bg-page`): "Đã chọn **n** / tổng dòng" và gợi ý ngắn; bên phải có thể hiện tiến trình nền ("Đang chạy nền: <Model> · Giai đoạn 1").

### 3.6. Hộp thoại Tìm và thay thế (artboard "Find & Replace")
Rộng 520 px: ô "Find:", dòng kết quả "Tìm thấy n dòng · đang ở 1 / n (ký tự được tô sáng trong bảng)" (hoặc "Không tồn tại"), ô "Replace with:", thả xuống "Within:" ("Current (brand hiện tại)" / "All (tất cả brand)"), nhóm "Cột áp dụng" (chọn cột được thay: Model, Product; các cột Link, Page, Image, Status mặc định không thay), nút **Close, Find Next, Replace, Replace All (n)**. Hàng khớp được sáng viền và ký tự được tô sáng trong ô.

### 3.7. Hộp thoại Quản lý danh mục (artboard "Quản lý danh mục")
Rộng 900 px. Đầu hộp: ô "Tên danh mục mới" + nút "+ Tạo"; khối "Đồng bộ danh sách từ CMS" kèm chữ "Lần đồng bộ cuối: chưa có. Bot đăng nhập CMS và đọc danh sách ô “Thể Loại” để bạn chọn ghép, tránh gõ sai tên.". Bảng **Danh mục của bạn | Khớp CMS (Tiếng Việt) | Khớp CMS (English) | SP | Sửa tên | Xóa**. Chú giải màu: **Đỏ** = chưa ghép CMS, sản phẩm thuộc danh mục này chưa đăng được; **Vàng** = thiếu bản English, chỉ đăng được bản tiếng Việt. Ghi chú cuối: khi đăng, bot gõ tên đã ghép vào ô tìm kiếm của “Thể Loại” trên CMS và chỉ chọn khi có đúng một kết quả trùng khớp; không khớp hoặc trùng nhiều mục thì báo CMS lỗi, không đoán.

### 3.8. Trạng thái giao diện
| Trạng thái | Hiển thị |
| :--- | :--- |
| Brand trống | Bảng trống với dòng gợi ý và hai nút "+ Thêm sản phẩm", "Import Excel" |
| Đang chạy nền | Chip của dòng không đổi cho đến khi xong; thanh dưới hiện tiến trình |
| Lỗi cục bộ | Ô sai cú pháp có viền đỏ và chú thích; toast cho lỗi cả hàng |

---

## 4. Hộp thoại Thư viện (artboard 6a, 6b, 6c)

### 4.1. Khung
Hộp **1080 × 760** (co lại theo màn hình nhỏ, tối thiểu 900 px), giữa màn hình. Đầu hộp: tiêu đề "Thư viện" (18 px/700), chip "Brand: <tên>" (nền `primary-soft`), nút "×" bên phải. Dưới đầu hộp là hai tab: **"Catalog PDF (n)"** và **"Kho ảnh (n gói)"**.

### 4.2. Tab Catalog PDF (artboard 6a)
* **Cột trái (giãn):** nhãn "CATALOG PDF CỦA BRAND · n"; mỗi catalog là một thẻ viền 2 px (xanh nếu đang chọn xem trước): dòng 1 tên (14 px/700), dòng 2 "n trang · nạp ngày dd/mm/yyyy", dòng 3 "Đang dùng cho n sản phẩm" hoặc "Chưa sản phẩm nào dùng"; bên phải chip **Mặc định** (xanh) hoặc **Phụ** (xám) và hai nút "Đặt mặc định", "Xóa" (chữ đỏ; mờ 40% khi còn sản phẩm dùng, có chú giải khi rê chuột).
* **Cột phải (380 px):** vùng nạp nét đứt cao 120 px: "Kéo thả file PDF vào đây" / "hoặc bấm để chọn. Chỉ .pdf, trùng nội dung sẽ bị chặn". Dưới đó "XEM TRƯỚC: <tên file>" và lưới 4 cột ảnh trang (tỉ lệ 3:4, nhãn "Trang n"), tối đa 12 trang kèm cuộn; ghi chú "Dùng số trang này để điền cột Page trong List".

### 4.3. Tab Kho ảnh (artboard 6b, trạng thái ban đầu)
* **Cột trái (360 px):** "GÓI ẢNH CỦA BRAND · n"; thẻ mỗi gói: tên đậm + chip "Đang dùng" (xanh) hoặc "Không dùng" (xám); dòng "<file nguồn> · nạp ngày ... · n ảnh"; dòng "Số ảnh có: 1, 2, 3, 4"; nút "Dùng gói này", "Xóa gói" (mờ nếu gói đang dùng).
* **Cột phải:** vùng nạp nét đứt cao 150 px "Kéo thả gói ảnh .zip / .rar vào đây" / "hoặc bấm để chọn. Sau khi nạp sẽ có bước xem trước, chưa ghi gì vào kho"; **dòng trạng thái UnRAR** (xanh "UnRAR đã sẵn sàng: nhận cả .zip và .rar", vàng "Chưa tìm thấy UnRAR: chỉ nhận .zip"); thẻ "Quy tắc nhận ảnh" với 4 gạch đầu dòng (số thứ tự là số đầu tiên trong tên file; dải "1-3, 5" gắp theo số này và số nhỏ nhất là Thumbnail; chỉ nhận jpg, jpeg, png, webp; bỏ qua `__MACOSX`, `Thumbs.db`; trùng số giữ ảnh đầu).

### 4.4. Tab Kho ảnh: bước xem trước (artboard 6c)
Cột phải đổi thành:
1. Đầu: "XEM TRƯỚC: <TÊN FILE>" và chữ nhỏ "Chưa ghi vào kho".
2. Hàng chip: "n ảnh hợp lệ" (xanh), "n trùng số" (vàng), "n không có số" (vàng), "n sai định dạng" (đỏ), "n file hệ thống bỏ qua" (xám).
3. Lưới ảnh 4 cột: mỗi ô viền 2 px (xanh nhạt = hợp lệ; vàng = trùng số/không có số; đỏ + mờ 70% = sai định dạng), phần ảnh cao 64 px có **số nhận ra** ở giữa (18 px/700, "—" nếu không có), dưới là tên file và nhãn trạng thái ("Hợp lệ", "Trùng số, bỏ qua", "Không có số, bỏ qua", "Sai định dạng, bỏ qua").
4. Dòng nhắc nền vàng: "Sau khi nạp, gói có số: 1, 2, 3, 4, 5, 6, 7. Mọi dải ảnh trong List đều đủ ảnh." hoặc "... List còn thiếu ảnh số x."
5. Nhóm "Ghi vào" (hai radio): "Thêm vào gói “<tên>” (trùng số sẽ được hỏi lại)" (mặc định) và "Tạo gói mới tên [ô nhập, mặc định "Canva đợt n"]".
6. Hai nút ở góc phải dưới: "Hủy" và nút chính **"Xác nhận nạp n ảnh"** (khóa khi n = 0).

Cột trái (danh sách gói) vẫn hiển thị ở bước này.

### 4.5. Trạng thái
| Trạng thái | Hiển thị |
| :--- | :--- |
| Đang giải nén | Vùng nạp hiện vòng quay và "Đang đọc gói ảnh…"; các nút khác khóa |
| Lỗi giải nén | Thẻ đỏ trong vùng nạp, nội dung lỗi theo FRD-LIB-04 |
| Chưa có catalog / gói | Dòng "Chưa có catalog. Kéo thả file PDF để bắt đầu." / "Chưa có gói ảnh. Kéo thả file .zip hoặc .rar." |
| Đóng khi đang ở bước xem trước | Hộp xác nhận "Bỏ gói ảnh đang xem trước?" |

---

## 5. Màn hình Review (artboard 4a–4f)

### 5.1. Bố cục (ba vùng)
* **Cột trái 280 px: "Hàng đợi duyệt · n".** Ô "Tìm model trong hàng đợi"; tên brand ("Sunkyung") và mỗi sản phẩm là một nút: Model bên trái (dấu "›" ở sản phẩm đang duyệt), nhãn "Đang duyệt" hoặc "Chờ" bên phải; đang duyệt nền `primary-soft`, viền `primary`, chữ đậm. Dưới hàng đợi có thẻ tóm tắt ảnh của sản phẩm: "Thumbnail" và "Gallery · n ảnh".
* **Cột giữa (giãn): thanh trên + các trường.**
* **Cột phải: PDF** của sản phẩm (hoặc **ngăn kéo Prompt** khi mở).

### 5.2. Thanh trên cột giữa
Tên sản phẩm đang duyệt, nhãn **"Lasting"** kèm chú "mặc định 60s" và **đồng hồ** ("60s" 24 px/700; "— s" xám khi chưa xác nhận tên), thanh tiến độ mảnh, nút **"Adjust (tạm dừng đếm giờ)"** (đổi nhãn khi đang tạm dừng) và nút chính **"Save / Next"** (cao 44 px). Hai nút này khóa ở bước tên. Dưới thanh đồng hồ có dòng gợi ý (đổi nội dung khi ngăn kéo mở: "Đồng hồ đang tạm dừng vì ngăn kéo Prompt đang mở").

### 5.3. Bước 1: tên sản phẩm (artboard 4a)
* Ô "Product name" (44 px) kèm nút nhỏ "Prompt · x.y ▾" ở cạnh nhãn, và nút tích vuông 44 × 44 "✓" (`aria-label="Xác nhận tên sản phẩm"`; khóa khi ô trống).
* Các ô **Keyword, Short description, Content** hiện ở dạng khóa với chữ chờ "Chờ bạn xác nhận tên sản phẩm…"; vùng PDF hiện bên phải.

### 5.4. Bước 2: nội dung, bốn tab
Dải tab: **"Tiếng Việt" | "Thuộc tính và danh mục" | "English (dịch máy)" | "Nội dung khác"**.

**Tab Tiếng Việt (artboard 4b):**
| Trường | Thành phần | Chú thích |
| :--- | :--- | :--- |
| Product name | ô 1 dòng, đã xác nhận (khóa) | Có nút "Prompt · x.y ▾" (nhóm 1) |
| Keyword | ô nhiều dòng + bộ đếm "n / 10 từ khóa" (đỏ khi sai) | Nút "Prompt · x.y ▾" (nhóm 2) |
| Short description | ô nhiều dòng + bộ đếm "n / 480 ký tự" (đỏ khi vượt) | Nút "Prompt · x.y ▾" (nhóm 2) |
| Content | ô nhiều dòng chứa HTML, bảng thông số; công tắc **"Xem trước" / "Mã HTML"** | Nút "Prompt · x.y ▾" (nhóm 2) |

**Tab Thuộc tính và danh mục (artboard 4c):** khối **"Danh mục sản phẩm"** (chú "AI gợi ý từ danh mục bạn đã tạo · kiểm tra lại", nút "Prompt · x.y ▾" nhóm 3) liệt kê các danh mục của người dùng (Máy sấy tay, Bàn thao tác, ...) và "Chưa phân loại" để chọn một, nút "+ Tạo danh mục", chú giải "AI chỉ được chọn trong danh sách này. Không có mục nào phù hợp thì để “Chưa phân loại” để bạn chọn hoặc tạo mới.". Khối **"Thuộc tính"** (chú "AI trích từ tài liệu · sửa được"): mỗi dòng Tên thuộc tính và Giá trị thuộc tính, nút "×" xóa dòng, nút "+ Thêm thuộc tính".

**Tab English (dịch máy) (artboard 4d):** các ô **Product name (EN), Slug (EN), Keyword (EN), Short description (EN), Content (EN)**, **không có nút Prompt**. Đầu tab: "Dịch máy từ bản tiếng Việt lúc hh:mm, không dùng AI. Chỉ dịch phần chữ, giữ nguyên thẻ HTML và số liệu. Đăng lên m2mstore.vn/en/." cùng nút "Dịch lại"; ở ô Keyword có chú "Dịch máy, nên rà lại cho chuẩn từ khóa tìm kiếm tiếng Anh". Khi bản Việt đã sửa sau lần dịch: dải vàng "Bản tiếng Việt đã sửa sau lần dịch này. Bấm “Dịch lại” để cập nhật". Khi dịch tắt: "Dịch tiếng Anh đang tắt" kèm liên kết sang Settings.

**Tab Nội dung khác (artboard 4f):** đầu tab có chú "Chỉ hiện các loại nội dung đang bật. Thêm, sửa, bật hoặc tắt trong Settings → Prompt → nhóm 4."; mỗi prompt nhóm 4 đang bật là một khối: tên (ví dụ "4.1 Câu hỏi thường gặp (ví dụ)"), dòng "Lưu vào: Nội dung" (nơi lưu kết quả), ô kết quả (placeholder "Chưa có kết quả. Bấm “Chạy” để sinh nội dung cho sản phẩm này.", `aria-label="Kết quả"`), nút chính "Chạy" (36 px). Nếu chưa bật mục nào: dòng giải thích và nút "Bật trong Settings → Prompt".

### 5.5. Ngăn kéo Prompt (artboard 4e)
Thay cột PDF, rộng như cột PDF, `aria-label="Ngăn kéo Prompt"`:
* Đầu: tiêu đề nhóm (**"Product name"**, **"Keyword, Short description, Content"**, hoặc **"Danh mục và Thuộc tính"**) và nút "×" (`aria-label="Đóng ngăn kéo"`).
* Danh sách **biến thể** dạng radio (mỗi mục: mã `x.y`, tên, chip "Đang dùng" nếu là biến thể đang dùng).
* Khung **nội dung prompt chỉ đọc** (chữ đơn cách Consolas 13 px, nền `bg-page`).
* Ô tick "Đặt làm biến thể đang dùng cho các sản phẩm sau".
* Liên kết "Sửa, nhân bản, xóa hoặc thêm biến thể trong Settings → Prompt →".
* Chân: nút "Đóng" và nút chính **"Chạy lại cho sản phẩm này"**.

### 5.6. Trạng thái
| Trạng thái | Hiển thị |
| :--- | :--- |
| Hàng đợi rỗng | Thẻ giữa màn hình: "None" (22 px/700), "Không còn sản phẩm nào cần duyệt.", nút "Về danh sách" |
| Chưa xác nhận tên | Đồng hồ "— s", Adjust và Save / Next khóa, chỉ có ô tên |
| Đang đếm | Đồng hồ giảm mỗi giây; thanh tiến độ theo tỉ lệ còn lại |
| Tạm dừng (Adjust) | Đồng hồ đứng yên, nút đổi nhãn |
| Ngăn kéo mở | Đồng hồ đứng yên, PDF ẩn, dòng gợi ý đổi |
| Hết giờ | Tự lưu và chuyển sản phẩm (theo cấu hình), toast kết quả |
| Lỗi AI khi chạy lại | Dải đỏ trong ngăn kéo, nội dung cũ giữ nguyên |

---

## 6. Màn hình Publish (artboard 3)

### 6.1. Bố cục
Đệm 16 px. Từ trên xuống: đầu trang (tên brand "Sunkyung", dòng trạng thái "CMS: m2mstore · phiên đăng nhập hợp lệ", nút chính **"▶ Đăng n sản phẩm sẵn sàng"**); hàng thẻ lọc; vùng bảng (trái) và **panel chạy** (phải).

### 6.2. Hàng thẻ lọc
Năm thẻ có chấm màu, nhãn và số lượng: **Tất cả**, **Sẵn sàng đăng**, **Đang đăng**, **CMS lỗi**, **Đã đăng**. Thẻ đang chọn viền 2 px `primary`; bấm để lọc bảng.

### 6.3. Bảng
Cột: **Model | Product | Trạng thái CMS (VI · EN) | Đăng lúc | Bài viết | Hành động**.
* **Trạng thái CMS:** hai chip cạnh nhau "VI · <trạng thái>" và "EN · <trạng thái>". Trạng thái VI: Sẵn sàng đăng, Đang đăng, CMS lỗi, Đã đăng. Trạng thái EN: "Chờ dịch" (xám, khi chưa tới lượt hoặc chưa có bản dịch), "Đang đăng" (xanh dương), "Đã đăng" (xanh lá).
* **Đăng lúc:** thời điểm ("09:38 hôm nay", "14/09/2026") hoặc "—".
* **Bài viết:** liên kết "#<id> ↗ m2mstore.vn" (bản VI) và "↗ m2mstore.vn/en" (bản EN) khi đã đăng, "—" nếu chưa.
* **Hành động:** "Đăng CMS" (sẵn sàng), "Dừng" (đang đăng, màu đỏ), "Thử lại CMS" (lỗi, màu đỏ), "Xem trên web" (đã đăng). Dòng đang đăng có nền `#F3F7FF`.

### 6.4. Panel chạy (9 bước)
Đầu panel: "Đang đăng <Model> · <tên sản phẩm>" và nút "Dừng"; dòng "Bước n / 9 · <Model> và n sản phẩm khác đang chờ". Danh sách 9 bước, mỗi bước là một dòng có biểu tượng: xong (✓ nền xanh nhạt), đang chạy (• nền xanh `primary`, chữ đậm), chưa tới (vòng tròn trống, chữ xám):
1. Đăng nhập CMS
2. Điền tên, keywords, slug (VI)
3. Chọn danh mục (VI) và thuộc tính
4. Dán mô tả và bảng HTML (VI)
5. Tải ảnh Thumbnail và Gallery
6. Lưu bản tiếng Việt
7. Chuyển sang English (xác nhận rời trang)
8. Điền tên, danh mục, nội dung English
9. Lưu bản English

Dưới danh sách là khung **"Nhật ký"**: mỗi dòng "hh:mm:ss ✓ <việc đã xong>" hoặc "hh:mm:ss … <việc đang làm>", chữ đơn cách, cuộn tự động.

### 6.5. Thẻ lỗi
Nền và viền đỏ nhạt: "<Model> · CMS lỗi", thông báo lỗi cụ thể (ví dụ "Hết thời gian chờ ô “Ảnh đại diện” (30s). Nội dung AI đã lưu nên thử lại không tốn token AI."), nút **"Thử lại CMS"** và liên kết **"Xem log đầy đủ"**. Thẻ nêu rõ bản VI hay EN lỗi và bước nào.

### 6.6. Trạng thái
| Trạng thái | Hiển thị |
| :--- | :--- |
| Chưa có sản phẩm sẵn sàng | Nút đăng báo toast "Chưa có sản phẩm sẵn sàng"; bảng hiển thị dòng gợi ý |
| Đang đăng | Bước hiện tại nền xanh; các nút "Đăng" khác báo "Đang đăng một sản phẩm, vui lòng chờ" |
| Xong | Chip VI và EN xanh lá; toast "<Model> đã đăng cả bản VI và EN" |
| Lỗi | Bước lỗi đỏ; thẻ lỗi hiện |
| Danh mục chưa ghép CMS | Sản phẩm không đăng được; dòng cảnh báo "Danh mục “x” chưa ghép CMS" kèm liên kết "Quản lý danh mục" |
| Danh mục thiếu nhãn English | Chỉ đăng bản VI; chip EN "Thiếu nhãn EN" (xám) |

---

## 7. Màn hình Settings (artboard 2, 2b, 2c)

Bố cục: tiêu đề "Settings" (22 px/700); dải **ba tab**: **"Thông tin tài khoản CMS và API Key" | "Cấu hình Review" | "Prompt"**. Hai tab đầu: khung giữa rộng tối đa 720 px; tab Prompt: bố cục ba cột rộng hết trang.

### 7.1. Tab Thông tin tài khoản CMS và API Key (artboard 2)
* Dải thành công "Lưu thành công" (nền `#D6F2DE`, biểu tượng ✓) sau khi lưu.
* Hàng đôi: **"Nhà cung cấp AI (LLM)"** (thả xuống: Google Gemini, OpenAI, Anthropic Claude, Khác (tương thích OpenAI)) và **"Tên model"**.
* **"API Key của nhà cung cấp đã chọn"** (ô mật khẩu; chú thích "Dùng cho các bước AI (đề xuất tên, sinh nội dung, thuộc tính). Chọn “Khác” để nhập thêm Base URL"); với "Khác" có thêm ô **"Base URL"**.
* **"Tài khoản CMS (email / user)"**, **"Mật khẩu CMS"**.
* (Giai đoạn 2) **"API Key Google Cloud Translation"** (ô mật khẩu; chú thích "Dùng để dịch bản English, không dùng AI").
* Hộp thông tin xanh: "Thông tin được lưu trong file .env trên máy này, không ghi vào database nên có thể chia sẻ file .db an toàn. Sau khi lưu, các ô được che bằng dấu *."
* **Dòng trạng thái UnRAR** (xanh hoặc vàng, FRD-SET-03).
* Hàng nút: **"Sửa thông tin"** (trái) và **"Lưu"** (phải; mờ sau khi lưu thành công).
* Trạng thái đã lưu: các ô là "••••" chỉ đọc nền xám; trạng thái sửa: ô trống nhập được, nút "Lưu" sáng.

### 7.2. Tab Cấu hình Review (artboard 2b)
Một thẻ trắng với các hàng, mỗi hàng nhãn đậm + chú thích nhỏ bên trái, điều khiển bên phải, ngăn cách bằng đường kẻ:
1. **Số từ khóa SEO**: nút "−" (`aria-label="Giảm"`), ô số 64 px, nút "+" (`aria-label="Tăng"`).
2. **Giới hạn ký tự mô tả ngắn**: ô số 88 px + "ký tự".
3. **Đồng hồ đếm (Lasting)**: ô số 88 px + "giây".
4. **Khi đồng hồ về 0**: hai radio (mặc định: "Chỉ chuyển sang sản phẩm kế nếu tên đã được xác nhận"; "Dừng chờ, không tự chuyển").
5. **Dịch nội dung sang tiếng Anh**: ô tick "Bật" (chú thích "Dùng dịch máy (Translate), không dùng AI, không tốn token AI").

Chân thẻ: nút "Khôi phục mặc định" (trái); phải: chữ vàng "● Có thay đổi chưa lưu" (khi có) và nút chính "Lưu".

### 7.3. Tab Prompt (artboard 2c)
Ba cột:
* **Cột trái 320 px: cây prompt.** Bốn thẻ nhóm: "1. Đề xuất tên sản phẩm", "2. Sinh nội dung đầy đủ", "3. Thuộc tính và danh mục", "4. Nội dung khác" (mỗi thẻ có tiêu đề, dòng mô tả, danh sách biến thể và nút nét đứt "+ Thêm biến thể" / "+ Thêm loại nội dung"). Biến thể được chọn: nền `primary-soft`, viền 2 px `primary`. Chip: "Đang dùng" (xanh) cho nhóm 1-3; nhóm 4 chip "Bật" / "Tắt".
* **Cột giữa (giãn): trình soạn.** Đầu: "Prompt x.y", ô tên (sửa được), chip trạng thái. Giữa: ô soạn nội dung (chữ đơn cách Consolas 13 px, cao hết cột). Chân: nút "Đặt làm đang dùng", "Nhân bản", "Xóa" (đỏ), và nút chính "Lưu" bên phải. Với nhóm 4 thêm các lựa chọn **Bật/Tắt**, **Nơi lưu kết quả** (chỉ để xem / nối vào nội dung đăng), **Chế độ chạy** (bấm Chạy ở Review / tự chạy cùng Giai đoạn 1). Có nút "Khôi phục mặc định" cho prompt hệ thống.
* **Cột phải 320 px: trợ giúp.** Thẻ "Biến có thể chèn" (các nút `{product_url}`, `{sku_model}`, `{product_name}`, `{brand_name}`, `{keyword_count}`, `{short_desc_limit}`, `{category_list}`; bấm để chèn vào vị trí con trỏ); thẻ "Dùng ở đâu" (giải thích Settings sửa còn Review chọn); thẻ vàng "Phát hiện từ prompt hiện tại" (gợi ý dùng `{brand_name}` thay tên thương hiệu viết cứng, và `{short_desc_limit}` thay số ký tự viết cứng).

---

## 8. Màn hình Help (artboard 5)

Hai cột:
* **Cột trái: mục lục** với ô **"Tìm trong hướng dẫn"** và các mục: Bắt đầu nhanh, **Quy trình 4 bước** (mục đang xem: nền `primary-soft`, chữ `#1A47B8` đậm), Video hướng dẫn, Ghi chú kinh nghiệm, Xử lý lỗi thường gặp, Câu hỏi thường gặp.
* **Cột phải: nội dung** gồm ba khối:
  1. **"Quy trình 4 bước":** bốn thẻ có số trong vòng tròn xanh, tiêu đề và mô tả: 1 Nhập liệu (thêm brand, nạp catalog PDF, nhập link hoặc Model + số trang, dải ảnh); 2 Chạy Giai đoạn 1; 3 Review; 4 Publish.
  2. **"Video hướng dẫn":** ba ô video nền tối `#1F2430` cao 120 px có nút ▶ và tiêu đề (Video 1: Nhập liệu và chạy Giai đoạn 1; Video 2: Duyệt nội dung ở màn Review; Video 3: Đăng CMS và xử lý lỗi); nút **"+ Thêm video (dán link hoặc chọn file)"**.
  3. **"Ghi chú kinh nghiệm":** mỗi ghi chú là một thẻ có nhãn màu (Nhập liệu xanh dương, Review vàng, Lỗi đỏ, Ảnh tím) và nội dung; nút **"+ Thêm ghi chú"**; mỗi ghi chú có nút "Sửa" (và Xóa).

---

## 9. Hành vi tương tác tổng hợp

| Tình huống | Hành vi |
| :--- | :--- |
| Bấm "Gắn ảnh" khi thiếu ảnh | Không đổi trạng thái; toast cảnh báo; Thư viện mở ở tab Kho ảnh |
| Nạp gói ảnh | Luôn qua bước xem trước; "Hủy" xóa tạm |
| Mở ngăn kéo Prompt | PDF ẩn, đồng hồ đứng; "Đóng" đưa PDF và đồng hồ trở lại |
| "Chạy lại cho sản phẩm này" | Chạy lại đúng nhóm bằng biến thể đã chọn, đặt lại đồng hồ, toast |
| Đổi biến thể "đang dùng" ở ngăn kéo | Chỉ khi tick ô "Đặt làm biến thể đang dùng…"; ngược lại chỉ cho lần chạy này |
| Xóa catalog hoặc gói | Mờ 40% khi không được phép, bấm vẫn hiện lý do |
| Lưu CMS/API | Nút "Lưu" mờ, "Lưu thành công", ký tự thay bằng `*` |
| Thay đổi cấu hình chưa lưu | Chữ vàng "● Có thay đổi chưa lưu"; rời trang thì hỏi xác nhận |
| Đăng CMS | Panel chạy 9 bước; lỗi ở bước nào đánh dấu bước đó |

---

## 10. Bảng đối chiếu artboard và FRD

| Artboard trên canvas | Màn hình | FRD |
| :--- | :--- | :--- |
| 1 · List | List | FRD-LIST-01..07 |
| Find & Replace (dialog) | Tìm và thay thế | FRD-LIST-03 |
| Quản lý danh mục | Danh mục | FRD-CAT-01..03 |
| 6a · Thư viện: Catalog PDF | Thư viện | FRD-LIB-01..03 |
| 6b · Thư viện: Kho ảnh | Thư viện | FRD-LIB-04, 06 |
| 6c · Thư viện: xem trước gói ảnh | Thư viện | FRD-LIB-05 |
| 4a · Review: chờ xác nhận tên | Review | FRD-REV-02 |
| 4b · Review: đang đếm giờ | Review | FRD-REV-03, 08 |
| 4c · Review: thuộc tính và danh mục | Review | FRD-REV-04 |
| 4d · Review: English (dịch máy) | Review | FRD-REV-05 |
| 4e · Review: ngăn kéo Prompt | Review | FRD-REV-07 |
| 4f · Review: Nội dung khác | Review | FRD-REV-06 |
| 3 · Publish | Publish | FRD-PUB-01..05 |
| 2 · Settings (CMS / API Key) | Settings | FRD-SET-01, 03 |
| 2b · Settings: Cấu hình Review | Settings | FRD-SET-02 |
| 2c · Settings: Prompt | Settings | FRD-SET-04, 05 |
| 5 · Help | Help | FRD-HELP-01 |
| PROTOTYPE bấm được | Luồng List → Review → Publish, Settings, Thư viện | tất cả |

## 11. Ghi chú khác biệt giữa mockup và bản làm thật
* Mockup dùng dữ liệu mẫu cố định; bản thật đọc từ SQLite.
* Các trạng thái lỗi của Review, Publish, giải nén và ghép nhãn CMS **chưa được vẽ** thành artboard; bản làm thật dùng quy ước ở mục 1.3 và các kịch bản ngoại lệ trong FRD.
* Hộp thoại "Quản lý danh mục" và "Tìm và thay thế" là artboard tĩnh, chưa nối vào prototype bấm được.
* Cột "Ảnh" (thumbnail) có ở artboard 1 nhưng prototype bấm được bỏ để gọn; bản thật nên có (F-5.3).
