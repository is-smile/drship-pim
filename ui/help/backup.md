## Sao lưu dữ liệu

- Dữ liệu có cấu trúc nằm trong `rpa_store.db`. Mỗi ngày, lần đầu mở ứng dụng, hệ thống tự sao lưu vào `storage/backups/` (giữ 14 bản).
- Catalog PDF và ảnh nằm trong `storage/` và **không** được sao lưu tự động: hãy tự chép thư mục này định kỳ.
- File `.env` chứa API Key và mật khẩu CMS: không chia sẻ, không đưa lên git.
