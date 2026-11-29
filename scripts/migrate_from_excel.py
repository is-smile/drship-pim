"""Chuyển dữ liệu từ hệ thống cũ (Excel + thư mục) sang SQLite. Chạy một lần, chạy lại được.

Không sửa hay xóa file cũ. Chạy trên BẢN SAO ``rpa_store.db`` trước, kiểm tra ở giao diện, rồi mới chạy thật.

    python -m scripts.migrate_from_excel --src D:/lab/rpa [--db rpa_store.db] [--dry-run]

Cấu trúc cũ (``main.py`` cũ):
    {brand}_danh_sach_san_pham.xlsx   (nguồn web)       {brand}_catalog.xlsx   (nguồn catalog)
    tempdata/{brand}.pdf              (catalog)         picture/{brand} picture/{số}.{đuôi}
    temp_data/{brand}/{tên sp}/data.json, posted.txt, *.pdf

Người dùng phải đổi tên cột trong các file Excel cũ sang Link, Page, Model, Image, Product, Danh mục
trước khi chạy (giống Import Excel). Cột trạng thái cũ ("Trạng thái"/"Tình trạng") chỉ để tham khảo:
chỉ ``posted.txt`` mới đánh dấu đã đăng, vì "Hoàn thành" cũ mơ hồ (vừa là xong GĐ1, vừa là đã đăng).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlmodel import Session, select  # noqa: E402

from core import config, database  # noqa: E402
from core.models import (  # noqa: E402
    Brand, Category, Catalog, PackImage, ImagePack, Product, ProductContent, ProductPublication,
    ProductSource,
)
from core.utils import brand_code, extract_number, is_valid_ranges, sha256_file, slugify  # noqa: E402
from services import category_service, import_service, library_service, product_service  # noqa: E402
from services.errors import ServiceError  # noqa: E402

LIST_SUFFIX = "_danh_sach_san_pham.xlsx"
CATALOG_SUFFIX = "_catalog.xlsx"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def old_folder_name(name: str) -> str:
    """Giống ``clean_filename_for_folder`` của ``main.py`` cũ."""
    return re.sub(r'[\\/*?:"<>|]', "", name)


@dataclass
class MigrationReport:
    brands: int = 0
    catalogs: int = 0
    images_imported: int = 0
    products_by_status: dict[str, int] = field(default_factory=dict)
    skipped: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def bump(self, status: str) -> None:
        self.products_by_status[status] = self.products_by_status.get(status, 0) + 1

    def render(self) -> str:
        lines = [f"Brand: {self.brands} | Catalog: {self.catalogs} | Ảnh nhập: {self.images_imported}", "Sản phẩm theo trạng thái:"]
        lines += [f"  {k}: {v}" for k, v in sorted(self.products_by_status.items())] or ["  (không có)"]
        if self.skipped:
            lines.append(f"Dòng/ảnh bị bỏ qua ({len(self.skipped)}):")
            lines += [f"  - {s}" for s in self.skipped]
        lines += [f"Ghi chú: {n}" for n in self.notes]
        return "\n".join(lines)


def _brand_files(src: Path) -> dict[str, dict[str, Path]]:
    found: dict[str, dict[str, Path]] = {}
    for f in sorted(src.glob("*.xlsx")):
        for suffix, kind in ((LIST_SUFFIX, "list"), (CATALOG_SUFFIX, "catalog")):
            if f.name.lower().endswith(suffix):
                found.setdefault(f.name[: -len(suffix)], {})[kind] = f
    return found


def _find_catalog_pdf(src: Path, safe_brand: str) -> Path | None:
    for folder in ("tempdata", "temp_data"):
        d = src / folder
        if d.is_dir():
            for f in d.iterdir():
                if f.is_file() and f.suffix.lower() == ".pdf" and f.stem.lower() == safe_brand.lower():
                    return f
    return None


def _get_brand(session: Session, safe_brand: str) -> Brand:
    code = brand_code(safe_brand)
    b = session.exec(select(Brand).where(Brand.code == code)).first()
    if b is None:
        b = Brand(code=code, name=safe_brand.replace("_", " ").strip().title() or safe_brand)
        session.add(b)
        session.flush()
    return b


def _import_pictures(session: Session, brand: Brand, src: Path, safe_brand: str, report: MigrationReport) -> None:
    folder = src / "picture" / f"{safe_brand} picture"
    if not folder.is_dir():
        return
    if session.exec(select(ImagePack).where(ImagePack.brand_id == brand.id, ImagePack.name == "Nhập từ thư mục cũ")).first():
        return  # đã nhập ở lần chạy trước
    pack = ImagePack(brand_id=brand.id, name="Nhập từ thư mục cũ", source_file=folder.name, is_active=True)
    has_active = session.exec(select(ImagePack).where(ImagePack.brand_id == brand.id, ImagePack.is_active == True)).first()  # noqa: E712
    if has_active:
        pack.is_active = False
    session.add(pack)
    session.flush()
    dest = config.storage_dir("pictures", brand.code, str(pack.id))
    dest.mkdir(parents=True, exist_ok=True)
    seen: set[int] = set()
    for f in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if not f.is_file() or f.suffix.lower() not in IMAGE_EXTS:
            continue
        n = extract_number(f.name)
        if n is None:
            report.skipped.append(f"Ảnh không có số: {f.name}")
            continue
        if n in seen:
            report.skipped.append(f"Ảnh trùng số {n}: {f.name}")
            continue
        seen.add(n)
        target = dest / f"{n}{f.suffix.lower()}"
        shutil.copyfile(f, target)
        session.add(PackImage(pack_id=pack.id, original_index=n, original_filename=f.name,
                              file_path=config.rel_path(target), sha256=sha256_file(target)))
        report.images_imported += 1


def _import_rows(session: Session, brand: Brand, xlsx: Path, kind: str, src: Path, safe_brand: str, report: MigrationReport) -> None:
    try:
        header, rows = import_service.read_rows(xlsx)
    except Exception as e:  # noqa: BLE001
        report.skipped.append(f"{xlsx.name}: không đọc được ({e})")
        return
    present = {h.casefold() for h in header if h}
    missing = [c for c in import_service.REQUIRED if c.casefold() not in present]
    if missing:
        report.skipped.append(f"{xlsx.name}: thiếu cột {', '.join(missing)} (hãy đổi tên cột theo tên mới rồi chạy lại)")
        return
    lower = {h.casefold(): h for h in header if h}

    def cell(row: dict, name: str) -> str:
        key = lower.get(name.casefold())
        return row.get(key, "") if key else ""

    brand_dir = src / "temp_data" / safe_brand
    catalog = library_service.default_catalog(session, brand.id)
    for lineno, row in rows:
        link, page, model, image = cell(row, "Link"), cell(row, "Page"), cell(row, "Model"), cell(row, "Image")
        name, cat_name = cell(row, "Product"), cell(row, "Danh mục")
        if not any((link, page, model, image, name)):
            continue
        if not link and not (model and page):
            report.skipped.append(f"{xlsx.name} dòng {lineno}: thiếu Link hoặc Model + Page")
            continue
        # chạy lại được: bỏ qua dòng đã có theo brand + Model, hoặc brand + Link
        dup = None
        if model:
            dup = session.exec(select(Product).where(Product.brand_id == brand.id, Product.sku_model == model)).first()
        elif link:
            dup = session.exec(
                select(Product).join(ProductSource, ProductSource.product_id == Product.id)
                .where(Product.brand_id == brand.id, ProductSource.source_url == link)
            ).first()
        if dup:
            report.skipped.append(f"{xlsx.name} dòng {lineno}: đã có ({model or link})")
            continue
        if page and not is_valid_ranges(page):
            report.skipped.append(f"{xlsx.name} dòng {lineno}: Page sai cú pháp, để trống")
            page = ""
        if image and not is_valid_ranges(image):
            report.skipped.append(f"{xlsx.name} dòng {lineno}: Image sai cú pháp, để trống")
            image = ""
        cat_id = None
        if cat_name:
            cat = category_service.find_by_name(session, cat_name)
            if cat is None:
                try:
                    cat = category_service.create_category(session, cat_name)
                    report.notes.append(f"Đã tạo danh mục “{cat_name}” (kiểm tra đúng chữ với ô Thể Loại trên CMS)")
                except ServiceError:
                    cat = None
            cat_id = cat.id if cat else None
        product = product_service.add_product(session, brand.id, link=link, model=model, page=page, image=image, name=name, category_id=cat_id)
        status = _attach_old_data(session, product, brand_dir, name, catalog, report)
        report.bump(status)


def _attach_old_data(session: Session, product: Product, brand_dir: Path, name: str, catalog: Catalog | None,
                     report: MigrationReport) -> str:
    """Có ``data.json`` -> AI_GENERATED (kèm nội dung); có ``posted.txt`` -> PUBLISHED; không có gì -> PENDING."""
    folder = brand_dir / old_folder_name(name) if name else None
    if not (folder and folder.is_dir()):
        return product.status
    data_file = folder / "data.json"
    if not data_file.exists():
        return product.status
    try:
        data = json.loads(data_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        report.skipped.append(f"{data_file}: data.json hỏng, giữ PENDING")
        return product.status
    kw = data.get("seo_keywords") or ""
    if isinstance(kw, list):
        kw = ", ".join(str(k) for k in kw)
    session.add(ProductContent(
        product_id=product.id, locale="vi", seo_title=data.get("seo_title") or name,
        seo_keywords=kw, slug=data.get("slug") or slugify(name), short_desc=data.get("short_desc") or "",
        full_content_html=data.get("full_content") or data.get("full_content_html") or "", source="AI",
    ))
    src_row = session.exec(select(ProductSource).where(ProductSource.product_id == product.id)).one()
    pdfs = sorted(folder.glob("*.pdf"))
    if pdfs:
        raw_dir = config.storage_dir("raw_extracts", str(product.id))
        raw_dir.mkdir(parents=True, exist_ok=True)
        dst = raw_dir / pdfs[0].name
        shutil.copyfile(pdfs[0], dst)
        src_row.raw_pdf_path = config.rel_path(dst)
        if catalog is not None and product.source_type == "CATALOG_PDF":
            src_row.catalog_id = catalog.id
    session.add(src_row)
    product.status = "AI_GENERATED"
    if (folder / "posted.txt").exists():
        product.status = "PUBLISHED"
        session.add(ProductPublication(product_id=product.id, locale="vi", status="PUBLISHED"))
    session.add(product)
    session.flush()
    return product.status


def migrate(src: str | Path, session: Session) -> MigrationReport:
    src = Path(src)
    report = MigrationReport()
    files = _brand_files(src)
    if not files:
        report.notes.append(f"Không thấy file *{LIST_SUFFIX} hoặc *{CATALOG_SUFFIX} trong {src}")
    for safe_brand, kinds in files.items():
        brand = _get_brand(session, safe_brand)
        report.brands += 1
        pdf = _find_catalog_pdf(src, safe_brand)
        if pdf:
            try:
                library_service.add_catalog(session, brand.id, pdf, title=pdf.stem)
                report.catalogs += 1
            except ServiceError as e:
                if e.code != "duplicate":
                    report.skipped.append(f"{pdf.name}: {e.message}")
        elif "catalog" in kinds:
            report.notes.append(f"Brand {safe_brand}: không thấy catalog PDF trong tempdata/")
        _import_pictures(session, brand, src, safe_brand, report)
        for kind in ("list", "catalog"):
            if kind in kinds:
                _import_rows(session, brand, kinds[kind], kind, src, safe_brand, report)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, help="thư mục dự án cũ (chứa các file Excel)")
    ap.add_argument("--db", help="đường dẫn rpa_store.db đích (mặc định: ở thư mục dự án mới)")
    ap.add_argument("--dry-run", action="store_true", help="chạy thử trên bộ nhớ rồi hủy, không ghi gì")
    args = ap.parse_args()
    if args.dry_run:
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="drship_dry_"))
        config.set_base_dir(tmp)
        database.configure(tmp / "rpa_store.db")
    else:
        database.configure(args.db) if args.db else database.configure()
    database.init_db()
    with database.session_scope() as s:
        report = migrate(args.src, s)
    print(report.render())
    if args.dry_run:
        print("\n(chạy thử: không có gì được ghi vào dự án thật)")


if __name__ == "__main__":
    main()
