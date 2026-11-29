## Bắt đầu nhanh

1. Mở **Settings** → tab *Thông tin tài khoản CMS và API Key*: nhập API Key Gemini, tài khoản và mật khẩu CMS rồi **Lưu**.
   Thông tin chỉ nằm trong file `.env` trên máy này.
2. Ở **List**, bấm **+** cạnh “Brand” để tạo brand. Nạp catalog PDF và gói ảnh `.zip` trong **Thư viện**.
3. Bấm **Danh mục** để tạo danh mục. Tên phải **đúng chữ** trong ô “Thể Loại” của CMS.
4. Thêm sản phẩm (hoặc **Import Excel** với các cột `Link, Page, Model, Image, Product, Danh mục`), rồi bấm nút hành động ở từng dòng.

> Chạy ứng dụng: `python -m ui.app` rồi mở <http://localhost:8080>.
