"""Đăng bản tiếng Việt lên CMS: 6 bước, ghi log từng bước, ảnh chụp và trace khi lỗi.

``PUBLISH_STEPS`` dùng khóa chữ (``failed_step``) để giai đoạn 2 chèn thêm bước mà không đổi nghĩa dữ liệu cũ.
Một trình duyệt Chrome dùng lại cho cả hàng đợi (``BrowserSession``), đóng khi hàng đợi rỗng.
"""
from __future__ import annotations

import shutil
import threading
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

from sqlmodel import select

from core import config, database
from core.models import (
    Category, OnboardingLog, PackImage, Product, ProductContent, ProductImage, ProductPublication, utcnow,
)
from core.state import log_event, transition
from services import cms_pages
from services.cms_pages import CmsError, CmsPages
from services.errors import ServiceError
from services.task_queue import StopRequested

PUBLISH_STEPS = [
    ("LOGIN_FIND", "Đăng nhập CMS và tìm sản phẩm (theo tên)"),
    ("FILL_BASIC", "Điền tên, keywords, slug"),
    ("CATEGORY", "Chọn danh mục (bỏ qua khi “Chưa phân loại”)"),
    ("FILL_CONTENT", "Dán mô tả và bảng HTML"),
    ("UPLOAD_IMAGES", "Tải ảnh Thumbnail và Gallery"),
    ("SAVE_VI", "Lưu bản tiếng Việt"),
]
STEP_KEYS = [k for k, _ in PUBLISH_STEPS]
ERROR_KEEP_DAYS = 30


# ---------------------------------------------------------------- trạng thái chạy cho giao diện (polling)
@dataclass
class RunState:
    product_id: int | None = None
    title: str = ""
    steps: dict[str, str] = field(default_factory=lambda: {k: "todo" for k in STEP_KEYS})  # todo|running|done|error|skipped
    log: list[str] = field(default_factory=list)
    session_ok: bool = False

    def reset(self, product_id: int, title: str) -> None:
        self.product_id, self.title = product_id, title
        self.steps = {k: "todo" for k in STEP_KEYS}

    def add(self, symbol: str, text: str) -> None:
        self.log.append(f"{datetime.now():%H:%M:%S} {symbol} {text}")
        del self.log[:-300]


RUN = RunState()


# ---------------------------------------------------------------- trình duyệt dùng chung cho hàng đợi
class BrowserSession:
    def __init__(self, headless: bool = False):
        self.headless = headless
        self._pw = self._browser = self._context = None
        self._lock = threading.Lock()

    def context(self):
        with self._lock:
            if self._context is None:
                from playwright.sync_api import sync_playwright
                self._pw = sync_playwright().start()
                # Chrome THẬT (kênh chrome) để giao diện giống máy thật như bot cũ.
                self._browser = self._pw.chromium.launch(
                    headless=self.headless, channel="chrome", args=["--start-maximized"]
                )
                self._context = self._browser.new_context(no_viewport=True)
            return self._context

    def close(self) -> None:
        with self._lock:
            for obj, meth in ((self._context, "close"), (self._browser, "close"), (self._pw, "stop")):
                try:
                    if obj is not None:
                        getattr(obj, meth)()
                except Exception:  # noqa: BLE001
                    pass
            self._pw = self._browser = self._context = None
            RUN.session_ok = False


_browser = BrowserSession()


def close_browser() -> None:
    """Gọi khi hàng đợi đăng rỗng (``TaskQueue.on_cms_idle``)."""
    _browser.close()


def cleanup_old_errors() -> None:
    root = config.storage_dir("errors")
    if not root.exists():
        return
    cutoff = time.time() - ERROR_KEEP_DAYS * 86400
    for product_dir in root.iterdir():
        for run_dir in product_dir.iterdir() if product_dir.is_dir() else []:
            if run_dir.is_dir() and run_dir.stat().st_mtime < cutoff:
                shutil.rmtree(run_dir, ignore_errors=True)


# ---------------------------------------------------------------- dữ liệu đầu vào
@dataclass
class PublishInput:
    product_id: int
    model: str
    name: str
    seo_title: str
    seo_keywords: str
    slug: str
    short_desc: str
    html: str
    category: str | None
    thumbnail: Path | None
    gallery: list[Path]
    published_names: list[str]
    cms_url: str | None
    cms_product_id: str | None
    status: str


def load_input(product_id: int) -> PublishInput:
    with database.session_scope() as s:
        p = s.get(Product, product_id)
        if p is None:
            raise ServiceError("Sản phẩm không tồn tại", code="missing")
        if p.status not in ("IMAGE_SYNCED", "CMS_FAIL"):
            raise ServiceError("Sản phẩm chưa sẵn sàng để đăng (cần ở trạng thái Đã gắn ảnh)", code="bad_state")
        c = s.exec(select(ProductContent).where(ProductContent.product_id == product_id, ProductContent.locale == "vi")).first()
        if c is None:
            raise ServiceError("Sản phẩm chưa có nội dung tiếng Việt", code="no_content")
        cat = s.get(Category, p.category_id) if p.category_id else None
        imgs = s.exec(
            select(ProductImage, PackImage)
            .join(PackImage, PackImage.id == ProductImage.pack_image_id)
            .where(ProductImage.product_id == product_id)
            .order_by(ProductImage.sort_order)
        ).all()
        pub = s.exec(select(ProductPublication).where(ProductPublication.product_id == product_id, ProductPublication.locale == "vi")).first()
        thumb = next((config.abs_path(pk.file_path) for pi, pk in imgs if pi.image_role == "THUMBNAIL"), None)
        gallery = [config.abs_path(pk.file_path) for pi, pk in imgs if pi.image_role == "GALLERY"]
        names = [pi.published_filename or Path(pk.file_path).name for pi, pk in imgs]
        return PublishInput(
            product_id=product_id, model=p.sku_model or f"#{p.id}", name=p.product_name or c.seo_title,
            seo_title=c.seo_title or p.product_name or "", seo_keywords=c.seo_keywords, slug=c.slug,
            short_desc=c.short_desc, html=c.full_content_html, category=cat.name if cat else None,
            thumbnail=thumb, gallery=gallery, published_names=names,
            cms_url=pub.cms_url if pub else None, cms_product_id=pub.cms_product_id if pub else None, status=p.status,
        )


def stage_images_with_published_names(inp: PublishInput) -> tuple[Path | None, list[Path], Path | None]:
    """Chép ảnh sang tên ``published_filename`` (không đổi tên file trong kho)."""
    if not inp.thumbnail and not inp.gallery:
        return None, [], None
    tmp = config.storage_dir("tmp", f"publish_{inp.product_id}")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    files = ([inp.thumbnail] if inp.thumbnail else []) + inp.gallery
    out: list[Path] = []
    for src, name in zip(files, inp.published_names):
        dest = tmp / name
        shutil.copyfile(src, dest)
        out.append(dest)
    thumb = out[0] if inp.thumbnail else None
    return thumb, out[1:] if inp.thumbnail else out, tmp


# ---------------------------------------------------------------- ghi kết quả
def _set_publication(product_id: int, **fields) -> None:
    with database.session_scope() as s:
        pub = s.exec(select(ProductPublication).where(ProductPublication.product_id == product_id, ProductPublication.locale == "vi")).first()
        if pub is None:
            pub = ProductPublication(product_id=product_id, locale="vi")
        for k, v in fields.items():
            setattr(pub, k, v)
        s.add(pub)


def _log_step(product_id: int, status: str, message: str) -> None:
    with database.session_scope() as s:
        log_event(s, product_id, "PHASE_2_CMS", "CMS_PLAYWRIGHT", status, message, locale="vi")


def consecutive_failures(product_id: int) -> int:
    """Số lần lỗi liên tiếp (đếm từ log, không thêm cột)."""
    with database.session_scope() as s:
        rows = s.exec(
            select(OnboardingLog).where(
                OnboardingLog.product_id == product_id, OnboardingLog.stage == "PHASE_2_CMS",
                OnboardingLog.action == "CMS_PLAYWRIGHT", OnboardingLog.status.in_(["ERROR", "SUCCESS"]),  # type: ignore[attr-defined]
            ).order_by(OnboardingLog.id.desc())
        ).all()
    n = 0
    for r in rows:
        if r.status == "SUCCESS" and (r.message or "").startswith("SAVE_VI"):
            break  # lần đăng thành công gần nhất
        if r.status == "ERROR":
            n += 1
    return n


def _save_failure_artifacts(page, context, product_id: int) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = config.storage_dir("errors", str(product_id), stamp)
    folder.mkdir(parents=True, exist_ok=True)
    try:
        if page is not None:
            page.screenshot(path=str(folder / "screenshot.png"), full_page=True)
    except Exception:  # noqa: BLE001
        pass
    try:
        context.tracing.stop(path=str(folder / "trace.zip"))
    except Exception:  # noqa: BLE001
        pass
    return folder


# ---------------------------------------------------------------- luồng đăng
def publish_product(
    product_id: int, *, stop_check: Callable[[], bool] = lambda: False,
    session: BrowserSession | None = None, pages_factory=None,
) -> None:
    """Chạy 6 bước cho một sản phẩm. Lỗi -> ``CMS_FAIL`` + ảnh chụp/trace; Dừng -> ``StopRequested``.

    ``pages_factory(page) -> CmsPages`` cho phép unit test thay bằng đối tượng giả.
    """
    inp = load_input(product_id)
    email, password = config.get_secret("CMS_EMAIL"), config.get_secret("CMS_PASSWORD")
    if not email or not password:
        raise ServiceError("Chưa cấu hình tài khoản CMS, kiểm tra Settings", code="no_cms_account")
    browser = session or _browser
    context = browser.context() if pages_factory is None else None
    RUN.reset(product_id, f"{inp.model} · {inp.name}")
    RUN.add("…", f"Bắt đầu đăng {inp.model}")
    _set_publication(product_id, status="PENDING", failed_step=None, last_error=None)

    page = None
    current = STEP_KEYS[0]
    thumb = gallery = tmp_dir = None
    try:
        if context is not None:
            context.tracing.start(screenshots=True, snapshots=True)
            page = context.pages[0] if context.pages else context.new_page()
        cms = pages_factory(page) if pages_factory else CmsPages(page, config.CMS_LOGIN_URL)

        def begin(key: str, text: str) -> None:
            nonlocal current
            current = key
            if stop_check():
                raise StopRequested()
            RUN.steps[key] = "running"
            RUN.add("…", text)

        def done(key: str, text: str) -> None:
            RUN.steps[key] = "done"
            RUN.add("✓", text)
            _log_step(product_id, "SUCCESS", f"{key}: {text}")

        # 1. đăng nhập và tìm
        begin("LOGIN_FIND", "Đăng nhập CMS")
        if not (RUN.session_ok and cms.is_logged_in()):
            cms.login(email, password)
            RUN.session_ok = True
        creating = True
        target = inp.cms_url
        if target:
            cms.open_for_edit(target)
            creating = False
            RUN.add("…", "Mở sản phẩm đã lưu để cập nhật")
        else:
            cms.open_product_list()
            matches = cms_pages.exact_name_matches(cms.search_by_name(inp.name), inp.name)
            if len(matches) > 1:
                raise CmsError(f"Có {len(matches)} sản phẩm trùng tên trên CMS, cần xử lý tay")
            if matches:
                cms.open_for_edit(matches[0].href)
                creating = False
                _set_publication(product_id, cms_product_id=cms_pages.extract_cms_id(matches[0].href))
                RUN.add("…", "Tìm thấy sản phẩm cùng tên, mở để cập nhật")
            else:
                cms.open_new_product_form()
        done("LOGIN_FIND", "Đã vào form sản phẩm (" + ("tạo mới" if creating else "cập nhật") + ")")

        # 2. thông tin cơ bản
        begin("FILL_BASIC", "Điền tên, keywords, slug")
        cms.fill_basic(inp.seo_title, inp.seo_keywords, inp.slug)
        done("FILL_BASIC", "Đã điền tên, keywords, slug")

        # 3. danh mục
        begin("CATEGORY", "Chọn danh mục")
        if inp.category:
            cms.select_category(inp.category)
            done("CATEGORY", f"Đã chọn danh mục “{inp.category}”")
        else:
            RUN.steps["CATEGORY"] = "skipped"
            RUN.add("⚠", "Sản phẩm chưa phân loại, bỏ qua chọn danh mục")
            _log_step(product_id, "WARNING", "CATEGORY: Sản phẩm chưa phân loại, bỏ qua chọn danh mục")

        # 4. nội dung
        begin("FILL_CONTENT", "Dán mô tả và bảng HTML")
        cms.fill_content(inp.short_desc, inp.html)
        done("FILL_CONTENT", "Đã dán mô tả và nội dung HTML")

        # 5. ảnh
        begin("UPLOAD_IMAGES", "Tải ảnh")
        thumb, gallery, tmp_dir = stage_images_with_published_names(inp)
        if thumb or gallery:
            cms.upload_images(thumb, gallery)
        done("UPLOAD_IMAGES", f"Đã tải {(1 if thumb else 0) + len(gallery or [])} ảnh")

        # 6. lưu
        begin("SAVE_VI", "Lưu bản tiếng Việt")
        cms.save(creating=creating)
        ref_url, ref_id = cms.current_url(), cms_pages.extract_cms_id(cms.current_url())
        try:  # tìm lại theo tên để có liên kết ổn định của sản phẩm vừa lưu
            cms.open_product_list()
            found = cms_pages.exact_name_matches(cms.search_by_name(inp.name), inp.name)
            if len(found) == 1:
                ref_url, ref_id = found[0].href, cms_pages.extract_cms_id(found[0].href) or ref_id
        except Exception:  # noqa: BLE001  đã lưu thành công, không để bước tra cứu làm hỏng kết quả
            RUN.add("⚠", "Đã lưu nhưng chưa tra lại được liên kết, dùng địa chỉ trang hiện tại")
        _set_publication(
            product_id, status="PUBLISHED", cms_url=ref_url, cms_product_id=ref_id,
            failed_step=None, last_error=None, published_at=utcnow(),
        )
        with database.session_scope() as s:
            transition(s, product_id, "PUBLISHED", stage="PHASE_2_CMS", action="STATE", message="Đã đăng bản tiếng Việt")
        done("SAVE_VI", "Đã lưu bản tiếng Việt")
        if context is not None:
            context.tracing.stop()  # thành công: bỏ trace
    except StopRequested:
        if context is not None:
            try:
                context.tracing.stop()
            except Exception:  # noqa: BLE001
                pass
        RUN.add("⚠", "Đã dừng theo yêu cầu")
        _set_publication(product_id, status="PENDING")
        raise
    except Exception as e:  # noqa: BLE001
        message = e.message if isinstance(e, (CmsError, ServiceError)) else _friendly(e)
        folder = _save_failure_artifacts(page, context, product_id) if context is not None else None
        RUN.steps[current] = "error"
        RUN.add("!", f"Lỗi bước {current}: {message}")
        _log_step(product_id, "ERROR", f"{current}: {message}" + (f" (log: {config.rel_path(folder)})" if folder else ""))
        _set_publication(product_id, status="FAILED", failed_step=current, last_error=message[:500])
        with database.session_scope() as s:
            transition(s, product_id, "CMS_FAIL", stage="PHASE_2_CMS", action="STATE",
                       message=f"{current}: {message}", log_status="ERROR")
        raise CmsError(message) from e
    finally:
        if tmp_dir is not None:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def _friendly(e: Exception) -> str:
    name = type(e).__name__
    text = str(e).strip().splitlines()[0][:300] if str(e).strip() else name
    if "Timeout" in name:
        return f"Hết thời gian chờ (30s): {text}"
    return text
