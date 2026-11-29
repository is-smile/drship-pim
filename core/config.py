"""Đường dẫn dự án, đọc/ghi ``.env`` (bí mật chỉ ở đây, không vào database)."""
from __future__ import annotations

import os
import re
from pathlib import Path

# Thư mục gốc dự án; có thể ghi đè (unit test dùng thư mục tạm).
BASE_DIR = Path(os.environ.get("DRSHIP_HOME", Path(__file__).resolve().parent.parent))


def set_base_dir(path: str | Path) -> None:
    global BASE_DIR
    BASE_DIR = Path(path)


def storage_dir(*parts: str) -> Path:
    p = BASE_DIR / "storage"
    for part in parts:
        p = p / part
    return p


def abs_path(rel: str | Path) -> Path:
    """Database chỉ lưu đường dẫn tương đối từ BASE_DIR."""
    p = Path(rel)
    return p if p.is_absolute() else BASE_DIR / p


def rel_path(path: str | Path) -> str:
    p = Path(path)
    try:
        return p.resolve().relative_to(BASE_DIR.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def db_path() -> Path:
    return BASE_DIR / "rpa_store.db"


# ---------------------------------------------------------------- .env
ENV_KEYS = ("LLM_API_KEY", "CMS_EMAIL", "CMS_PASSWORD")
_PLACEHOLDER_RE = re.compile(r"(^your[_\-]|^<|^xxx|your_api_key|your_gemini|example\.com|^changeme$)", re.I)


def env_file() -> Path:
    return BASE_DIR / ".env"


def read_env() -> dict[str, str]:
    data: dict[str, str] = {}
    p = env_file()
    if not p.exists():
        return data
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def is_placeholder(value: str | None) -> bool:
    return (not value) or bool(_PLACEHOLDER_RE.search(value.strip()))


def get_secret(key: str) -> str | None:
    """Đọc từ biến môi trường rồi ``.env``. Giá trị mẫu = chưa cấu hình.

    ``LLM_API_KEY`` rơi về ``GEMINI_API_KEY`` (tương thích bản cũ).
    """
    env = read_env()
    candidates = [key] + (["GEMINI_API_KEY"] if key == "LLM_API_KEY" else [])
    for k in candidates:
        v = os.environ.get(k) or env.get(k)
        if v and not is_placeholder(v):
            return v
    return None


def has_secret(key: str) -> bool:
    return get_secret(key) is not None


def write_env(updates: dict[str, str]) -> None:
    """Ghi/cập nhật các khóa vào ``.env``, giữ nguyên dòng khác. Giá trị rỗng = giữ cũ."""
    updates = {k: v for k, v in updates.items() if v}
    if not updates:
        return
    p = env_file()
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    seen: set[str] = set()
    out: list[str] = []
    for line in lines:
        key = line.split("=", 1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else None
        if key in updates:
            out.append(f"{key}={updates[key]}")
            seen.add(key)
        elif key == "GEMINI_API_KEY" and "LLM_API_KEY" in updates:
            continue  # lần lưu đầu chuyển thành LLM_API_KEY
        else:
            out.append(line)
    for k, v in updates.items():
        if k not in seen:
            out.append(f"{k}={v}")
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    for k, v in updates.items():
        os.environ[k] = v


CMS_LOGIN_URL = os.environ.get("CMS_LOGIN_URL", "https://m2mstore.vn/admin/login")
