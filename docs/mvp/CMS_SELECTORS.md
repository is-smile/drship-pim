# Selector CMS đã ghi bằng codegen (Phase 0) — nguồn cho `cms_pages.py`

Ghi ngày 29/11/2026. Mật khẩu không lưu ở đây. Đăng nhập: `/admin/login`.

| Bước | Selector / hành động | Nguồn |
| :- | :- | :- |
| Danh sách sản phẩm | URL admin → link "Nội Dung Website" → "Quản Lý Sản Phẩm" → "Tất cả Sản Phẩm" | codegen 2 |
| Tìm sản phẩm | `get_by_placeholder("Nhập từ khóa...").fill(...)` (DataTables `#DataTables_Table_0_filter`), rồi `get_by_role("link", name=<tên>)` | codegen 2 (đã thử theo TÊN) |
| Mở sửa từ trang công khai | `/{danh-mục}/{slug}.html` → `get_by_text("Sửa nội dung")` mở tab mới (popup) | codegen 1 |
| Tên / từ khóa / slug | `input[name="title"]`, `input[name="meta_keyword"]`, `input[name="slug"]` | codegen 1+2, module4_cms.py |
| Thể Loại | Ô chọn MỘT danh mục, bắt buộc `(*)`. Select2: click `input[type="search"]` → `fill(nhãn)` → `press("Enter")` | codegen 2 |
| Mô tả ngắn, "Mã HTML", ảnh | Dùng lại từ module4_cms.py (CKEditor iframe, `a[title='Mã HTML']`, `#lfm_thumbnail`, `#lfm_gallery`) | module4_cms.py |
| Lưu khi TẠO | nút "Lưu" | module4_cms.py |
| Lưu khi SỬA | nút "Cập nhật" | codegen 2 |
| Dấu hiệu lưu xong | Toast "Sản phẩm đã được lưu." (nút "× Close") | codegen 2 |

## Đã xác nhận (29/11/2026)
- CMS **không tìm được theo slug**, chỉ theo tên. Bot: có `cms_url` thì mở thẳng; chưa có thì tìm theo tên VI, khớp hoàn toàn.
- Sau "Cập nhật" trang **không chuyển đi**, sản phẩm **không bị ẩn**; thành công = toast "Sản phẩm đã được lưu.".
- Thể Loại: select2, một lựa chọn. `press("Enter")` chọn kết quả đầu: bot phải đọc danh sách kết quả và chỉ chọn khi đúng 1 kết quả khớp tuyệt đối.
