"""Hàm tiện ích thuần (không phụ thuộc DB, dễ unit test)."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path

_RANGE_RE = re.compile(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*$")


def parse_ranges(text: str | None) -> list[int]:
    """Tách dải như "1-3, 5" thành [1, 2, 3, 5] (bỏ trùng, tăng dần).

    Rỗng -> []. Sai cú pháp (``"1-"``, ``"3-1"``, ``"a"``) -> ValueError.
    Dùng chung cho dải trang catalog và dải ảnh.
    """
    if text is None:
        return []
    cleaned = str(text).strip()
    if cleaned.endswith(".0"):  # Excel hay trả 16.0
        cleaned = cleaned[:-2]
    if not cleaned or cleaned.lower() == "nan":
        return []
    numbers: set[int] = set()
    for part in cleaned.split(","):
        m = _RANGE_RE.match(part)
        if not m:
            raise ValueError(f"Dải không hợp lệ: '{part.strip()}'")
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) is not None else start
        if start > end:
            raise ValueError(f"Dải ngược: '{part.strip()}'")
        if start < 1:
            raise ValueError(f"Số phải từ 1: '{part.strip()}'")
        numbers.update(range(start, end + 1))
    return sorted(numbers)


def is_valid_ranges(text: str | None) -> bool:
    try:
        parse_ranges(text)
        return True
    except ValueError:
        return False


def compact_ranges(numbers: list[int]) -> str:
    """[1,2,3,4,6] -> "1-4, 6" (để hiển thị gọn)."""
    nums = sorted(set(numbers))
    if not nums:
        return ""
    out: list[str] = []
    start = prev = nums[0]
    for n in nums[1:]:
        if n == prev + 1:
            prev = n
            continue
        out.append(f"{start}-{prev}" if prev > start else str(start))
        start = prev = n
    out.append(f"{start}-{prev}" if prev > start else str(start))
    return ", ".join(out)


def extract_number(filename: str) -> int | None:
    """Số đầu tiên trong tên file (``Design 5.png`` -> 5); không có -> None."""
    m = re.search(r"\d+", Path(filename).name)
    return int(m.group()) if m else None


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def slugify(text: str) -> str:
    """Chữ thường, bỏ dấu, ``đ`` -> ``d``, nối bằng ``-``."""
    base = strip_accents(text).lower()
    base = re.sub(r"[^a-z0-9]+", "-", base)
    return base.strip("-")


def brand_code(name: str) -> str:
    """Tên bỏ dấu, chữ thường, nối bằng ``_`` (dùng làm tên thư mục)."""
    base = strip_accents(name).lower()
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")
    return base or "brand"


def clean_filename(name: str) -> str:
    """Bỏ ký tự cấm trong tên file Windows (giữ logic ``module3_image.py``)."""
    return re.sub(r'[\/*?:"<>|]', "", name).strip()


def normalize_text(text: str) -> str:
    """So khớp không phân biệt hoa thường, bỏ dấu, gộp khoảng trắng."""
    return re.sub(r"\s+", " ", strip_accents(text)).strip().lower()


def label_equal(a: str, b: str) -> bool:
    """So khớp nhãn CMS: bỏ khoảng trắng thừa, không phân biệt hoa thường (giữ dấu)."""
    return re.sub(r"\s+", " ", a).strip().casefold() == re.sub(r"\s+", " ", b).strip().casefold()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
