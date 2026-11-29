"""Trang Help tĩnh: nội dung từ ``ui/help/*.md`` (sửa bằng cách sửa file)."""
from __future__ import annotations

from pathlib import Path

from nicegui import ui

from ui import theme

HELP_DIR = Path(__file__).resolve().parent.parent / "help"
SECTIONS = (
    ("quick-start", "Bắt đầu nhanh"),
    ("workflow", "Quy trình 4 bước"),
    ("troubleshooting", "Xử lý lỗi thường gặp"),
    ("backup", "Sao lưu dữ liệu"),
)
STEPS = (
    ("Nhập liệu", "Thêm brand, nạp catalog PDF, nhập Link hoặc Model + Page, dải ảnh."),
    ("Chạy GĐ1 và AI", "Lấy dữ liệu thô (cào web / cắt PDF) rồi để AI đề xuất tên và nội dung."),
    ("Review", "Xác nhận tên, đối chiếu PDF, sửa nội dung rồi Save / Next."),
    ("Gắn ảnh và Publish", "Gắn ảnh theo dải rồi đăng bản tiếng Việt lên CMS."),
)


def register() -> None:
    @ui.page("/help")
    def help_page(section: str = "quick-start"):
        if section not in dict(SECTIONS):
            section = "quick-start"
        with theme.frame("Help"):
            ui.label("Help").classes("page-title")
            with ui.row().classes("w-full no-wrap gap-4 items-start"):
                with ui.column().classes("gap-1").style("width:260px"):
                    for key, title in SECTIONS:
                        cur = key == section
                        ui.link(title, f"/help?section={key}").classes("px-3 py-2 w-full").style(
                            "border-radius:8px;text-decoration:none;font-weight:600;"
                            + ("background:var(--primary-soft);color:var(--primary-dark)" if cur else "color:var(--text)")
                        )
                with ui.column().classes("grow card p-5 gap-3"):
                    if section == "workflow":
                        with ui.row().classes("w-full gap-3 no-wrap"):
                            for i, (title, text) in enumerate(STEPS, 1):
                                with ui.card().classes("card grow p-3 gap-1"):
                                    ui.label(str(i)).style("width:28px;height:28px;border-radius:50%;background:var(--primary);color:#fff;text-align:center;line-height:28px;font-weight:700")
                                    ui.label(title).classes("font-bold")
                                    ui.label(text).classes("text-xs muted")
                    path = HELP_DIR / f"{section}.md"
                    ui.markdown(path.read_text(encoding="utf-8") if path.exists() else "_Chưa có nội dung._")
