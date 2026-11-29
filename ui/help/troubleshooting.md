## Xử lý lỗi thường gặp

- **“Chưa có API Key, kiểm tra Settings”** — nhập API Key Gemini ở Settings.
- **“Brand chưa có catalog PDF”** — nạp catalog trong Thư viện → Catalog PDF.
- **“Catalog chỉ có N trang”** — sửa cột Page cho đúng số trang của catalog.
- **AI lỗi** — bấm *Thử lại AI*. Kiểm tra hạn mức API nếu lỗi 429/503 lặp lại.
- **CMS lỗi** — xem thẻ lỗi ở tab Publish (bước nào, vì sao), sửa nguyên nhân rồi *Thử lại CMS*.
  Ảnh chụp màn hình và trace nằm ở `storage/errors/<id sản phẩm>/<thời điểm>/` (giữ 30 ngày).
- **“Không tìm thấy đúng một danh mục … trên CMS”** — sửa tên danh mục cho đúng chữ trong ô “Thể Loại” rồi thử lại.
- **“CMS yêu cầu xác minh”** — bot không né captcha; đăng thủ công hoặc thử lại sau.
- Lỗi lặp lại 3 lần: xem log hoặc đăng thủ công.
