"""Toàn bộ SQLModel theo docs/DATABASE_SCHEMA.md (tạo đủ schema từ MVP)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from pydantic import NaiveDatetime
from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, Integer, Text, UniqueConstraint, text
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


STATUSES = (
    "PENDING", "RAW_EXTRACTED", "AI_FAIL", "AI_GENERATED",
    "REVIEWED", "IMAGE_SYNCED", "CMS_FAIL", "PUBLISHED",
)


def _fk(target: str, ondelete: str):
    return Field(default=None, sa_column=Column(Integer, ForeignKey(target, ondelete=ondelete), nullable=True))


def _fk_required(target: str, ondelete: str = "CASCADE"):
    return Field(sa_column=Column(Integer, ForeignKey(target, ondelete=ondelete), nullable=False))


class Brand(SQLModel, table=True):
    __tablename__ = "brands"
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(sa_column=Column(Text, nullable=False, unique=True))
    name: str
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class Catalog(SQLModel, table=True):
    __tablename__ = "catalogs"
    __table_args__ = (
        UniqueConstraint("brand_id", "sha256"),
        Index("uq_catalog_default", "brand_id", unique=True, sqlite_where=text("is_default = 1")),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_id: int = _fk_required("brands.id")
    title: str
    file_path: str
    sha256: str
    page_count: int
    is_default: bool = False
    uploaded_at: NaiveDatetime = Field(default_factory=utcnow)


class ImagePack(SQLModel, table=True):
    __tablename__ = "image_packs"
    __table_args__ = (
        UniqueConstraint("brand_id", "name"),
        Index("uq_pack_active", "brand_id", unique=True, sqlite_where=text("is_active = 1")),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_id: int = _fk_required("brands.id")
    name: str
    source_file: Optional[str] = None
    is_active: bool = False
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class PackImage(SQLModel, table=True):
    __tablename__ = "pack_images"
    __table_args__ = (UniqueConstraint("pack_id", "original_index"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    pack_id: int = _fk_required("image_packs.id")
    original_index: int
    original_filename: str
    file_path: str
    sha256: str


class Category(SQLModel, table=True):
    __tablename__ = "categories"
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(sa_column=Column(Text(collation="NOCASE"), nullable=False, unique=True))
    cms_label_vi: Optional[str] = None  # giai đoạn 2
    cms_label_en: Optional[str] = None  # giai đoạn 2
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class Product(SQLModel, table=True):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("source_type IN ('WEB_SCRAPE','CATALOG_PDF')", name="ck_products_source"),
        CheckConstraint(
            "status IN ('PENDING','RAW_EXTRACTED','AI_FAIL','AI_GENERATED',"
            "'REVIEWED','IMAGE_SYNCED','CMS_FAIL','PUBLISHED')",
            name="ck_products_status",
        ),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    brand_id: int = _fk_required("brands.id")
    category_id: Optional[int] = _fk("categories.id", "SET NULL")
    image_pack_id: Optional[int] = _fk("image_packs.id", "SET NULL")
    sku_model: Optional[str] = None
    product_name: Optional[str] = None
    source_type: str = "CATALOG_PDF"
    image_pattern: Optional[str] = None
    status: str = "PENDING"
    created_at: NaiveDatetime = Field(default_factory=utcnow)
    updated_at: NaiveDatetime = Field(default_factory=utcnow)


class ProductSource(SQLModel, table=True):
    __tablename__ = "product_sources"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(
        sa_column=Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, unique=True)
    )
    catalog_id: Optional[int] = _fk("catalogs.id", "RESTRICT")
    source_url: Optional[str] = None
    catalog_pages: Optional[str] = None
    raw_pdf_path: Optional[str] = None
    raw_text_path: Optional[str] = None


class ProductContent(SQLModel, table=True):
    __tablename__ = "product_contents"
    __table_args__ = (
        UniqueConstraint("product_id", "locale"),
        CheckConstraint("locale IN ('vi','en')", name="ck_content_locale"),
        CheckConstraint("source IN ('AI','MACHINE_TRANSLATE','MANUAL')", name="ck_content_source"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = _fk_required("products.id")
    locale: str = "vi"
    seo_title: str = ""
    seo_keywords: str = ""
    slug: str = ""
    short_desc: str = ""
    full_content_html: str = ""
    origin_country: Optional[str] = None
    source: str = "AI"
    source_hash: Optional[str] = None  # giai đoạn 2
    generated_at: NaiveDatetime = Field(default_factory=utcnow)
    reviewed_at: Optional[NaiveDatetime] = None


class ProductAttribute(SQLModel, table=True):  # giai đoạn 2
    __tablename__ = "product_attributes"
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = _fk_required("products.id")
    locale: str = "vi"
    name: str
    value: str
    sort_order: int = 1
    source: str = "AI"


class PromptTemplate(SQLModel, table=True):
    __tablename__ = "prompt_templates"
    __table_args__ = (
        UniqueConstraint("group_no", "variant_no"),
        CheckConstraint("group_no BETWEEN 1 AND 4", name="ck_prompt_group"),
        Index("uq_prompt_active", "group_no", unique=True, sqlite_where=text("is_active = 1 AND group_no <= 3")),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    group_no: int
    variant_no: int
    title: str
    body: str
    is_active: bool = False
    is_system: bool = False
    output_target: Optional[str] = None
    run_mode: Optional[str] = None
    updated_at: NaiveDatetime = Field(default_factory=utcnow)


class ProductExtraContent(SQLModel, table=True):  # giai đoạn 3
    __tablename__ = "product_extra_contents"
    __table_args__ = (UniqueConstraint("product_id", "prompt_id", "locale"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = _fk_required("products.id")
    prompt_id: int = _fk_required("prompt_templates.id")
    locale: str = "vi"
    content: str = ""
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class ProductImage(SQLModel, table=True):
    __tablename__ = "product_images"
    __table_args__ = (
        UniqueConstraint("product_id", "pack_image_id"),
        CheckConstraint("image_role IN ('THUMBNAIL','GALLERY')", name="ck_image_role"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = _fk_required("products.id")
    pack_image_id: int = _fk_required("pack_images.id", "RESTRICT")
    image_role: str = "GALLERY"
    sort_order: int = 1
    published_filename: Optional[str] = None


class ProductPublication(SQLModel, table=True):
    __tablename__ = "product_publications"
    __table_args__ = (
        UniqueConstraint("product_id", "locale"),
        CheckConstraint("status IN ('PENDING','PUBLISHED','FAILED')", name="ck_pub_status"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = _fk_required("products.id")
    locale: str = "vi"
    status: str = "PENDING"
    cms_product_id: Optional[str] = None
    cms_url: Optional[str] = None
    failed_step: Optional[str] = None
    last_error: Optional[str] = None
    published_at: Optional[NaiveDatetime] = None


class AppSettings(SQLModel, table=True):
    __tablename__ = "app_settings"
    __table_args__ = (CheckConstraint("id = 1", name="ck_settings_single"),)
    id: int = Field(default=1, primary_key=True)
    keyword_count: int = 10
    short_desc_limit: int = 480
    review_timer_seconds: int = 60
    on_timeout: str = "AUTO_NEXT_IF_NAME_CONFIRMED"
    translate_enabled: bool = False  # không dùng ở MVP
    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.5-flash"
    llm_base_url: Optional[str] = None  # không dùng ở MVP
    unrar_path: Optional[str] = None  # không dùng ở MVP


class OnboardingLog(SQLModel, table=True):
    __tablename__ = "onboarding_logs"
    __table_args__ = (CheckConstraint("status IN ('SUCCESS','WARNING','ERROR')", name="ck_log_status"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = _fk_required("products.id")
    prompt_template_id: Optional[int] = _fk("prompt_templates.id", "SET NULL")
    locale: Optional[str] = None
    stage: str
    action: str
    status: str = "SUCCESS"
    message: Optional[str] = None
    created_at: NaiveDatetime = Field(default_factory=utcnow)


class HelpNote(SQLModel, table=True):  # giai đoạn 3
    __tablename__ = "help_notes"
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    body: str = ""
    sort_order: int = 1


class HelpVideo(SQLModel, table=True):  # giai đoạn 3
    __tablename__ = "help_videos"
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    url: str
    sort_order: int = 1
