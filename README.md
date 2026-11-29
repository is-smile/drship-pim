# DrShip PIM (SmartPost RPA giai đoạn 1 — MVP)

Ứng dụng có giao diện (NiceGUI) thay quy trình Excel + script CLI: nhập sản phẩm → lấy dữ liệu thô (cào web hoặc cắt trang catalog PDF) → AI (Gemini) đề xuất tên và sinh nội dung SEO → duyệt → gắn ảnh → đăng **bản tiếng Việt** lên CMS m2mstore.vn. Mọi dữ liệu nằm trong SQLite.

Thiết kế đầy đủ ở [`docs/`](docs/) (bản cắt cho giai đoạn 1 ở [`docs/mvp/`](docs/mvp/)).

## Chạy ứng dụng

```bash
pip install -r requirements.txt
playwright install chromium      # bot CMS dùng Chrome thật (kênh "chrome"), cần cài Google Chrome
python main.py                   # mở http://localhost:8080
```

1. Vào **Settings** nhập API Key Gemini, tài khoản và mật khẩu CMS (lưu vào `.env`, không vào database).
2. Ở **List**: tạo brand, nạp catalog PDF / gói ảnh `.zip` trong **Thư viện**, tạo **Danh mục** (tên = đúng chữ trong ô “Thể Loại” của CMS), thêm sản phẩm hoặc **Import Excel** (cột `Link, Page, Model, Image, Product, Danh mục`).
3. Bấm nút hành động từng dòng: Chạy GĐ1 → Chạy AI → Mở Review → Gắn ảnh → Đăng CMS.

Chuyển dữ liệu từ hệ thống cũ (`d:\lab\rpa`): `python -m scripts.migrate_from_excel --src D:/lab/rpa --dry-run`.

## Cấu trúc

| Thư mục | Nội dung |
| :-- | :-- |
| `core/` | `models.py` (toàn bộ schema), `database.py` (SQLite WAL, seed, sao lưu), `state.py` (máy trạng thái), `prompts.py`, `config.py` (`.env`), `utils.py` |
| `services/` | `source_service` (cắt PDF/cào web), `llm_client`, `ai_service`, `library_service`, `media_service`, `import_service`, `category_service`, `review_service`, `cms_pages` (Page Object), `cms_publisher_service` (6 bước), `task_queue`, `jobs`, `settings_service` |
| `ui/` | `app.py`, `pages/` (List, Review, Publish, Settings, Help), `components/` (Thư viện, Danh mục), `help/*.md` |
| `scripts/` | `migrate_from_excel.py` |
| `tests/` | pytest (đơn vị và tích hợp, không gọi mạng) |

Dữ liệu chạy: `rpa_store.db`, `storage/` (catalogs, raw_extracts, pictures, tmp, errors, backups), `logs/` — đều nằm trong `.gitignore`.

## Kiểm thử

```bash
python -m pytest
```

Test không gọi Gemini hay CMS thật (dùng đối tượng giả). **Bot CMS (`services/cms_pages.py`) chưa được chạy trên CMS thật**: selector lấy từ `docs/mvp/CMS_SELECTORS.md` và `module4_cms.py` cũ, cần thử tay trên một sản phẩm nháp trước khi đăng thật.
