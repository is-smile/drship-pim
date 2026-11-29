"""Giao diện gọi LLM. MVP chỉ có Gemini; giai đoạn 3 thêm nhà cung cấp khác không sửa nơi gọi."""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from pathlib import Path

from core import config
from services.errors import ServiceError

RETRY_WAITS = (2, 4, 8)  # giây, tối đa 3 lần thử (NFR-03)
REQUEST_TIMEOUT_MS = 60_000


class LLMError(ServiceError):
    """Lỗi gọi AI (quá tải, hết quota, sai key...)."""


class LLMClient(ABC):
    @abstractmethod
    def generate(
        self, prompt: str, file_path: str | Path | None = None, text: str | None = None,
        json_schema: dict | None = None,
    ) -> str:
        """Trả văn bản thô. ``file_path`` (PDF/text) được tải lên; ``text`` ghép vào prompt."""


def _is_transient(err: Exception) -> bool:
    s = str(err)
    return any(k in s for k in ("429", "503", "UNAVAILABLE", "RESOURCE_EXHAUSTED", "DEADLINE", "timed out", "Timeout"))


class GeminiClient(LLMClient):
    def __init__(self, api_key: str | None = None, model: str = "gemini-2.5-flash", sleep=time.sleep):
        self.api_key = api_key or config.get_secret("LLM_API_KEY")
        if not self.api_key:
            raise LLMError("Chưa có API Key, kiểm tra Settings", code="no_key")
        self.model = model
        self._sleep = sleep

    def generate(self, prompt, file_path=None, text=None, json_schema=None) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
        contents: list = []
        try:
            if file_path and Path(file_path).exists():
                contents.append(client.files.upload(file=str(file_path)))
            if text:
                contents.append(text)
            contents.append(prompt)
            cfg = None
            if json_schema is not None:
                cfg = types.GenerateContentConfig(response_mime_type="application/json")
            last: Exception | None = None
            for attempt, wait in enumerate((0,) + RETRY_WAITS[:-1]):
                if wait:
                    self._sleep(wait)
                try:
                    resp = client.models.generate_content(model=self.model, contents=contents, config=cfg)
                    return resp.text or ""
                except Exception as e:  # noqa: BLE001
                    last = e
                    if not _is_transient(e):
                        break
            raise LLMError(f"Lỗi gọi AI: {_short(last)}", code="llm") from last
        except LLMError:
            raise
        except Exception as e:  # noqa: BLE001 (lỗi upload, mạng)
            raise LLMError(f"Lỗi gọi AI: {_short(e)}", code="llm") from e


def _short(e: Exception | None) -> str:
    s = str(e or "")
    return s[:300]  # không bao giờ chứa API Key (không in client/config)


def get_default_client(model: str | None = None) -> LLMClient:
    return GeminiClient(model=model or "gemini-2.5-flash")
