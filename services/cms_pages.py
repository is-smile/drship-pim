"""Page Object của CMS m2mstore.vn: MỌI selector và thao tác mức thấp nằm ở file này.

Nguồn selector: ``docs/mvp/CMS_SELECTORS.md`` (codegen 29/11/2026) và ``module4_cms.py`` cũ.
Không có ``wait_for_timeout`` cố định: chờ có điều kiện, tối đa ``STEP_TIMEOUT_MS`` mỗi bước.
Phần thuần (không cần trình duyệt) tách ra để unit test: ``pick_exact_option``,
``exact_name_matches``, ``extract_cms_id``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin

from core.utils import label_equal

STEP_TIMEOUT_MS = 30_000
SAVE_AS_DRAFT_ON_CREATE = True  # như bot cũ: bỏ chọn "Hiện" khi TẠO mới; khi CẬP NHẬT không đụng tới

_NO_RESULT_HINTS = (
    "no results", "searching", "loading", "không tìm thấy", "đang tìm", "đang tải", "please enter", "vui lòng nhập",
)


class CmsError(Exception):
    """Lỗi ở một bước đăng; ``message`` hiển thị cho người dùng."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class CategoryMatchError(CmsError):
    def __init__(self, label: str, found: int):
        super().__init__(f"Không tìm thấy đúng một danh mục “{label}” trên CMS (thấy {found} kết quả)")
        self.found = found


@dataclass
class Candidate:
    text: str
    href: str


# ---------------------------------------------------------------- phần thuần
def real_options(texts: list[str]) -> list[str]:
    """Bỏ dòng thông báo của select2 ("No results found", "Searching…")."""
    out = []
    for t in texts:
        t = " ".join((t or "").split())
        if t and not any(h in t.lower() for h in _NO_RESULT_HINTS):
            out.append(t)
    return out


def pick_exact_option(options: list[str], label: str) -> int:
    """Chỉ chọn khi có ĐÚNG MỘT kết quả trùng khớp nguyên văn (bỏ khoảng trắng thừa, không phân biệt
    hoa thường). Trả chỉ số trong ``options``; ngược lại ném ``CategoryMatchError`` (bot không đoán)."""
    hits = [i for i, o in enumerate(options) if label_equal(o, label)]
    if len(hits) != 1:
        raise CategoryMatchError(label, len(hits))
    return hits[0]


def exact_name_matches(candidates: list[Candidate], name: str) -> list[Candidate]:
    """Link có chữ khớp hoàn toàn tên sản phẩm (CMS chỉ tìm được theo tên, không theo slug)."""
    return [c for c in candidates if label_equal(c.text, name)]


def extract_cms_id(url: str) -> str | None:
    """Lấy id số cuối cùng trong đường dẫn (``/admin/product/edit/123`` -> ``123``)."""
    nums = re.findall(r"/(\d+)(?:[/?#]|$)", url)
    return nums[-1] if nums else None


# ---------------------------------------------------------------- Page Object
class CmsPages:
    def __init__(self, page, login_url: str):
        self.page = page
        self.login_url = login_url
        self.base = re.match(r"^(https?://[^/]+)", login_url).group(1)
        self.page.set_default_timeout(STEP_TIMEOUT_MS)
        # Tự nhấn OK cho mọi hộp thoại native của trình duyệt (vd "Đã lưu thay đổi!").
        self.page.on("dialog", lambda d: d.accept())

    # ---- đăng nhập
    def login(self, email: str, password: str) -> None:
        from playwright.sync_api import expect
        p = self.page
        p.goto(self.login_url)
        self._raise_if_challenge()
        p.get_by_role("textbox", name="Email").fill(email)
        p.get_by_role("textbox", name="Mật khẩu").fill(password)
        p.get_by_role("button", name=re.compile("Đăng nhập")).click()
        p.wait_for_load_state("networkidle")
        self._raise_if_challenge()
        if "login" in p.url.lower():
            raise CmsError("Sai tài khoản hoặc mật khẩu CMS, kiểm tra Settings")
        if "admin" not in p.url:
            p.goto(f"{self.base}/admin")
        expect(p.locator("body")).to_be_visible()

    def _raise_if_challenge(self) -> None:
        p = self.page
        if p.locator("iframe[src*='recaptcha'], iframe[src*='hcaptcha'], .g-recaptcha, #cf-challenge-running").count():
            raise CmsError("CMS yêu cầu xác minh, hãy đăng thủ công hoặc thử lại sau")

    def is_logged_in(self) -> bool:
        try:
            return "login" not in self.page.url.lower() and "/admin" in self.page.url
        except Exception:  # noqa: BLE001
            return False

    # ---- danh sách và tìm theo tên
    def open_product_list(self) -> None:
        from playwright.sync_api import expect
        p = self.page
        p.get_by_role("link", name="Nội Dung Website").first.click()
        p.get_by_role("link", name="Quản Lý Sản Phẩm").first.click()
        p.get_by_role("link", name="Tất cả Sản Phẩm").first.click()
        expect(p.get_by_placeholder("Nhập từ khóa...")).to_be_visible()

    def search_by_name(self, name: str) -> list[Candidate]:
        p = self.page
        box = p.get_by_placeholder("Nhập từ khóa...")
        box.fill(name)
        p.wait_for_load_state("networkidle")
        p.locator("#DataTables_Table_0_processing").wait_for(state="hidden")
        links = p.locator("#DataTables_Table_0 tbody tr a")
        out: list[Candidate] = []
        for i in range(links.count()):
            a = links.nth(i)
            out.append(Candidate(text=(a.inner_text() or "").strip(), href=urljoin(p.url, a.get_attribute("href") or "")))
        return out

    def open_new_product_form(self) -> None:
        from playwright.sync_api import expect
        self.page.get_by_role("button", name="Tạo sản phẩm").click()
        expect(self.page.locator('input[name="title"]')).to_be_visible()

    def open_for_edit(self, href: str) -> None:
        """Mở thẳng một sản phẩm có sẵn để cập nhật (theo ``cms_url`` đã lưu hoặc link tìm được)."""
        from playwright.sync_api import expect
        p = self.page
        p.goto(href)
        if p.locator('input[name="title"]').count() == 0 and p.get_by_text("Sửa nội dung").count():
            with p.context.expect_page() as popup:  # trang công khai: "Sửa nội dung" mở tab mới
                p.get_by_text("Sửa nội dung").first.click()
            self.page = popup.value
            self.page.set_default_timeout(STEP_TIMEOUT_MS)
            self.page.on("dialog", lambda d: d.accept())
            self.page.wait_for_load_state()
        expect(self.page.locator('input[name="title"]')).to_be_visible()

    # ---- điền form
    def fill_basic(self, title: str, keywords: str, slug: str) -> None:
        p = self.page
        p.locator('input[name="title"]').fill(title)  # điền tên trước: CMS có thể tự copy sang từ khóa
        p.locator('input[name="meta_keyword"]').fill(keywords)  # rồi ghi đè bằng danh sách đầy đủ
        if slug:
            slug_box = p.locator('input[name="slug"]')
            if slug_box.count():
                slug_box.click()
                slug_box.fill(slug)

    def select_category(self, label: str) -> None:
        """Select2 "Thể Loại" (một lựa chọn): gõ nhãn, đọc danh sách kết quả, chỉ chọn khi có đúng một khớp."""
        from playwright.sync_api import expect
        p = self.page
        group = p.locator("div.form-group, div.mb-3, div.row", has_text="Thể Loại").last
        selection = group.locator(".select2-selection").first
        selection.scroll_into_view_if_needed()
        current = (selection.inner_text() or "").replace("×", "").strip() if selection.count() else ""
        if current and label_equal(current, label):
            return  # đã đúng danh mục: giữ nguyên
        selection.click()
        search = group.locator('input[type="search"]').first
        if not search.count() or not search.is_visible():
            search = p.locator("input.select2-search__field").last  # ô tìm kiếm nằm trong dropdown
        expect(search).to_be_visible()
        search.fill(label)
        results = p.locator("li.select2-results__option")
        results.first.wait_for(state="visible")
        p.wait_for_load_state("networkidle")  # select2 tải kết quả bằng ajax
        texts = real_options([results.nth(i).inner_text() for i in range(results.count())])
        idx = pick_exact_option(texts, label)
        # chọn đúng phần tử đã khớp (không dùng Enter vì Enter chọn kết quả ĐẦU TIÊN)
        real = [results.nth(i) for i in range(results.count())
                if real_options([results.nth(i).inner_text()])]
        real[idx].click()

    def fill_content(self, short_desc: str, html: str) -> None:
        p = self.page
        frames = p.locator("iframe[title*='Bộ soạn thảo văn bản có định dạng']")
        frames.first.wait_for()
        count = frames.count()
        if count < 1:
            raise CmsError("Không thấy khung soạn thảo mô tả trên CMS")
        frames.nth(0).content_frame.locator("body").fill(short_desc)
        buttons = p.locator("a[title='Mã HTML']")
        if count > 1 and buttons.count():
            (buttons.nth(1) if buttons.count() > 1 else buttons.first).click()
            area = p.locator("textarea.cke_source")
            area.last.wait_for(state="visible")
            area.last.fill(html)
        elif count > 1:
            frames.nth(1).content_frame.locator("body").fill(html)  # dự phòng khi không có nút Mã HTML
        else:
            raise CmsError("Không thấy khung soạn thảo nội dung trên CMS")

    def upload_images(self, thumbnail: Path | None, gallery: list[Path]) -> None:
        p = self.page
        drop = "Kéo thả files vào đây hoặc nh"

        def open_chooser_and_set(files):
            with p.expect_file_chooser() as fc:
                try:
                    p.locator("form").filter(has_text=drop).click(timeout=3000)
                except Exception:  # noqa: BLE001
                    p.locator("#mlib-upload-tab div").filter(has_text=drop).click()
            fc.value.set_files(files)

        def wait_library(min_items: int) -> None:
            p.locator("#mlib-media-li").click()
            p.locator(".mlib-thumbs").nth(min_items - 1).wait_for(state="visible")

        def insert() -> None:
            btn = p.locator("text=/Chèn [Ff]ile/i").last
            btn.click()
            btn.wait_for(state="hidden")

        if thumbnail:
            p.locator("#lfm_thumbnail").click()
            open_chooser_and_set(str(thumbnail))
            wait_library(1)
            p.locator(".mlib-thumbs").first.click()
            insert()
        if gallery or thumbnail:
            p.locator("#lfm_gallery").click()
            if gallery:
                open_chooser_and_set([str(g) for g in gallery])
            total = len(gallery) + (1 if thumbnail else 0)
            wait_library(max(total, 1))
            for i in range(total):
                p.locator(".mlib-thumbs").nth(i).click(modifiers=["ControlOrMeta"])
            insert()

    # ---- lưu
    def save(self, *, creating: bool) -> None:
        from playwright.sync_api import expect
        p = self.page
        if creating and SAVE_AS_DRAFT_ON_CREATE:
            show = p.get_by_role("checkbox", name=" Hiện")
            if show.count():
                show.uncheck()
        p.get_by_role("button", name="Lưu" if creating else "Cập nhật").click()
        expect(p.get_by_text("Sản phẩm đã được lưu.").first).to_be_visible()

    def current_url(self) -> str:
        return self.page.url
