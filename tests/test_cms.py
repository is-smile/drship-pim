import pytest
from sqlmodel import select

from core import config, database
from core.models import Category, Product, ProductContent, ProductImage, ProductPublication, ImagePack, PackImage
from services import cms_pages as cp
from services import cms_publisher_service as pub
from services import product_service as ps
from services.cms_pages import CategoryMatchError, Candidate, CmsError
from services.errors import ServiceError
from services.task_queue import StopRequested


# ------------------------------------------------------------------ phần thuần của Page Object
def test_pick_exact_option_unique():
    assert cp.pick_exact_option(["Máy sấy tay", "Máy sấy tóc"], "  máy  sấy tay ") == 0


@pytest.mark.parametrize("options,found", [
    (["Tủ lạnh đứng", "Tủ lạnh nằm"], 0),          # chỉ gần đúng: không đoán
    (["Tủ lạnh", "tủ lạnh"], 2),                   # trùng nhiều kết quả khớp tuyệt đối
    ([], 0),
])
def test_pick_exact_option_refuses_to_guess(options, found):
    with pytest.raises(CategoryMatchError) as e:
        cp.pick_exact_option(options, "Tủ lạnh")
    assert e.value.found == found
    assert e.value.message == f"Không tìm thấy đúng một danh mục “Tủ lạnh” trên CMS (thấy {found} kết quả)"


def test_real_options_drops_select2_notices():
    assert cp.real_options(["No results found", "Searching…", " Máy  sấy tay ", "Không tìm thấy kết quả", ""]) == ["Máy sấy tay"]


def test_exact_name_matches_and_extract_id():
    cands = [Candidate("Máy A SK-1", "https://x/admin/p/12/edit"), Candidate("Máy A SK-10", "https://x/y")]
    assert [c.href for c in cp.exact_name_matches(cands, " máy a  sk-1 ")] == ["https://x/admin/p/12/edit"]
    assert cp.extract_cms_id("https://x/admin/products/edit/123") == "123"
    assert cp.extract_cms_id("https://x/admin/p/12/edit?x=1") == "12"
    assert cp.extract_cms_id("https://x/san-pham/may-a.html") is None


# ------------------------------------------------------------------ luồng 6 bước với CMS giả
class FakeCms:
    log: list[str] = []
    fail_at: str | None = None
    existing: list[Candidate] = []
    stop_after: str | None = None

    def __init__(self, page=None):
        FakeCms.log = []
        self.url = "https://m2mstore.vn/admin/product/77/edit"

    def _maybe_fail(self, step):
        FakeCms.log.append(step)
        if FakeCms.fail_at == step:
            raise CmsError(f"lỗi giả ở {step}")

    def is_logged_in(self):
        return False

    def login(self, e, p):
        self._maybe_fail("login")

    def open_for_edit(self, href):
        self._maybe_fail(f"open_for_edit:{href}")

    def open_product_list(self):
        FakeCms.log.append("list")

    def search_by_name(self, name):
        return FakeCms.existing

    def open_new_product_form(self):
        FakeCms.log.append("new_form")

    def fill_basic(self, *a):
        self._maybe_fail("fill_basic")

    def select_category(self, label):
        self._maybe_fail("category")
        FakeCms.log.append(f"cat={label}")

    def fill_content(self, *a):
        self._maybe_fail("fill_content")

    def upload_images(self, thumb, gallery):
        self._maybe_fail("upload")
        FakeCms.log.append(f"upload:{thumb.name}:{[g.name for g in gallery]}")

    def save(self, creating):
        self._maybe_fail("save")
        FakeCms.log.append(f"save:{'create' if creating else 'update'}")

    def current_url(self):
        return self.url


@pytest.fixture(autouse=True)
def _reset_fake():
    FakeCms.fail_at, FakeCms.existing, FakeCms.log = None, [], []
    yield


def make_ready(category="Máy sấy tay", pattern="1-2"):
    config.write_env({"CMS_EMAIL": "a@b.vn", "CMS_PASSWORD": "pw-test"})
    with database.session_scope() as s:
        b = ps.create_brand(s, "Sunkyung")
        cat = Category(name=category) if category else None
        if cat:
            s.add(cat)
            s.flush()
        p = ps.add_product(s, b.id, model="SK-1", page="1", image=pattern, name="Máy sấy tay SK-1",
                           category_id=cat.id if cat else None)
        p.status = "IMAGE_SYNCED"
        s.add(p)
        s.add(ProductContent(product_id=p.id, seo_title="Máy sấy tay SK-1", seo_keywords="a, b", slug="may-say-tay-sk-1",
                             short_desc="mô tả", full_content_html="<table></table>"))
        pack = ImagePack(brand_id=b.id, name="P", is_active=True)
        s.add(pack)
        s.flush()
        for n in (1, 2):
            f = config.storage_dir("pictures", "t", str(pack.id), f"{n}.png")
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"img")
            pi = PackImage(pack_id=pack.id, original_index=n, original_filename=f"{n}.png", file_path=config.rel_path(f), sha256=str(n))
            s.add(pi)
            s.flush()
            s.add(ProductImage(product_id=p.id, pack_image_id=pi.id, image_role="THUMBNAIL" if n == 1 else "GALLERY",
                               sort_order=n, published_filename=f"Máy sấy tay SK-1 {n}.png"))
        return p.id


def get(pid):
    with database.session_scope() as s:
        p = s.get(Product, pid)
        pb = s.exec(select(ProductPublication).where(ProductPublication.product_id == pid)).first()
        return p.status, pb


def run(pid, **kw):
    pub.publish_product(pid, pages_factory=lambda page: FakeCms(page), **kw)


def test_publish_success_creates_and_records(env):
    pid = make_ready()
    run(pid)
    status, pb = get(pid)
    assert status == "PUBLISHED" and pb.status == "PUBLISHED"
    assert pb.cms_url and pb.cms_product_id == "77" and pb.published_at
    assert "new_form" in FakeCms.log and "save:create" in FakeCms.log and "cat=Máy sấy tay" in FakeCms.log
    assert FakeCms.log[-4:-1].count("upload:Máy sấy tay SK-1 1.png:['Máy sấy tay SK-1 2.png']") == 1  # tên theo published_filename
    assert list(pub.RUN.steps.values()) == ["done"] * 6


def test_uncategorised_skips_category_with_warning(env):
    pid = make_ready(category=None)
    run(pid)
    assert get(pid)[0] == "PUBLISHED"
    assert not any(l.startswith("cat=") for l in FakeCms.log)
    assert pub.RUN.steps["CATEGORY"] == "skipped"
    assert any("chưa phân loại" in l for l in pub.RUN.log)


def test_existing_product_by_name_is_updated_not_duplicated(env):
    pid = make_ready()
    FakeCms.existing = [Candidate("Máy sấy tay SK-1", "https://m2mstore.vn/admin/product/55/edit")]
    run(pid)
    assert "new_form" not in FakeCms.log and "save:update" in FakeCms.log
    assert any(l.startswith("open_for_edit:https://m2mstore.vn/admin/product/55/edit") for l in FakeCms.log)


def test_saved_cms_url_is_opened_directly_on_retry(env):
    pid = make_ready()
    with database.session_scope() as s:
        s.add(ProductPublication(product_id=pid, locale="vi", status="FAILED", cms_url="https://m2mstore.vn/admin/product/9/edit"))
        s.get(Product, pid).status = "CMS_FAIL"
    run(pid)
    assert FakeCms.log.count("list") <= 1 and "new_form" not in FakeCms.log
    assert get(pid)[0] == "PUBLISHED"


def test_multiple_same_name_is_error(env):
    pid = make_ready()
    FakeCms.existing = [Candidate("Máy sấy tay SK-1", "https://x/1"), Candidate("Máy sấy tay SK-1", "https://x/2")]
    with pytest.raises(CmsError) as e:
        run(pid)
    assert e.value.message == "Có 2 sản phẩm trùng tên trên CMS, cần xử lý tay"
    status, pb = get(pid)
    assert status == "CMS_FAIL" and pb.failed_step == "LOGIN_FIND"


@pytest.mark.parametrize("step,key", [("fill_basic", "FILL_BASIC"), ("category", "CATEGORY"),
                                      ("fill_content", "FILL_CONTENT"), ("upload", "UPLOAD_IMAGES"), ("save", "SAVE_VI")])
def test_failure_records_step_and_status(env, step, key):
    pid = make_ready()
    FakeCms.fail_at = step
    with pytest.raises(CmsError):
        run(pid)
    status, pb = get(pid)
    assert status == "CMS_FAIL" and pb.status == "FAILED" and pb.failed_step == key
    assert f"lỗi giả ở {step}" in pb.last_error
    assert pub.RUN.steps[key] == "error"


def test_category_mismatch_message_and_cms_fail(env):
    pid = make_ready()

    class Mismatch(FakeCms):
        def select_category(self, label):
            raise CategoryMatchError(label, 3)

    with pytest.raises(CmsError):
        pub.publish_product(pid, pages_factory=lambda p: Mismatch(p))
    status, pb = get(pid)
    assert status == "CMS_FAIL" and pb.failed_step == "CATEGORY"
    assert pb.last_error == "Không tìm thấy đúng một danh mục “Máy sấy tay” trên CMS (thấy 3 kết quả)"


def test_retry_after_failure_succeeds_from_cms_fail(env):
    pid = make_ready()
    FakeCms.fail_at = "upload"
    with pytest.raises(CmsError):
        run(pid)
    FakeCms.fail_at = None
    run(pid)
    status, pb = get(pid)
    assert status == "PUBLISHED" and pb.failed_step is None and pb.last_error is None


def test_consecutive_failures_counter(env):
    pid = make_ready()
    FakeCms.fail_at = "fill_content"
    for _ in range(3):
        with pytest.raises(CmsError):
            run(pid)
    assert pub.consecutive_failures(pid) == 3
    FakeCms.fail_at = None
    run(pid)
    assert pub.consecutive_failures(pid) == 0


def test_stop_between_steps_leaves_status(env):
    pid = make_ready()
    calls = {"n": 0}

    def stop():
        calls["n"] += 1
        return calls["n"] > 2  # cho qua 2 bước đầu rồi dừng

    with pytest.raises(StopRequested):
        run(pid, stop_check=stop)
    status, pb = get(pid)
    assert status == "IMAGE_SYNCED" and pb.status == "PENDING"
    assert "save:create" not in FakeCms.log


def test_preconditions(env):
    with database.session_scope() as s:
        b = ps.create_brand(s, "B")
        pid = ps.add_product(s, b.id, model="M", page="1").id  # PENDING
    with pytest.raises(ServiceError) as e:
        run(pid)
    assert e.value.code == "bad_state"
    pid2 = make_ready()
    (config.BASE_DIR / ".env").write_text("", encoding="utf-8")
    import os
    os.environ.pop("CMS_EMAIL", None)
    os.environ.pop("CMS_PASSWORD", None)
    with pytest.raises(ServiceError) as e:
        run(pid2)
    assert e.value.message == "Chưa cấu hình tài khoản CMS, kiểm tra Settings"
    assert get(pid2)[0] == "IMAGE_SYNCED"  # không đổi trạng thái


def test_staged_images_use_published_names_and_cleanup(env):
    pid = make_ready()
    inp = pub.load_input(pid)
    thumb, gallery, tmp = pub.stage_images_with_published_names(inp)
    assert thumb.name == "Máy sấy tay SK-1 1.png" and [g.name for g in gallery] == ["Máy sấy tay SK-1 2.png"]
    assert thumb.read_bytes() == b"img" and inp.thumbnail.name == "1.png"  # file gốc trong kho không bị đổi tên
