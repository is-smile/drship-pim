"""Hàng đợi tác vụ nền hai làn.

* Làn chung (SOURCE, AI): tối đa 2 tác vụ song song.
* Làn CMS (PUBLISH): đúng 1 tác vụ tại một thời điểm (một trình duyệt dùng lại cho cả hàng đợi,
  đóng khi hàng đợi rỗng).
* Không nhận job trùng cho cùng sản phẩm đang chờ hoặc đang chạy trong cùng làn.
* Hàng đợi chỉ nằm trong bộ nhớ; trạng thái sản phẩm trong database vẫn đúng khi tắt ứng dụng.
"""
from __future__ import annotations

import logging
import queue
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable

log = logging.getLogger("drship.queue")

GENERAL_KINDS = {"SOURCE", "AI"}
CMS_KINDS = {"PUBLISH"}


@dataclass
class Event:
    kind: str
    product_id: int
    phase: str  # queued | started | finished | failed | stopped
    message: str = ""
    position: int = 0


class StopRequested(Exception):
    """Người dùng bấm "Dừng": không phải lỗi, sản phẩm giữ trạng thái trước bước CMS."""


class TaskQueue:
    def __init__(self, general_workers: int = 2):
        self._pool = ThreadPoolExecutor(max_workers=general_workers, thread_name_prefix="general")
        self._lock = threading.RLock()
        self._general_active: dict[int, str] = {}  # product_id -> kind (chờ hoặc đang chạy)
        self._cms_q: "queue.Queue[tuple[int, Callable[[], None]]]" = queue.Queue()
        self._cms_pending: list[int] = []
        self._cms_running: int | None = None
        self._cms_thread: threading.Thread | None = None
        self._stop: set[int] = set()
        self._listeners: list[Callable[[Event], None]] = []
        self.on_cms_idle: Callable[[], None] | None = None

    # ------------------------------------------------------------ nghe sự kiện
    def subscribe(self, fn: Callable[[Event], None]) -> Callable[[], None]:
        self._listeners.append(fn)
        return lambda: self._listeners.remove(fn) if fn in self._listeners else None

    def _emit(self, ev: Event) -> None:
        for fn in list(self._listeners):
            try:
                fn(ev)
            except Exception:  # noqa: BLE001 listener hỏng không được làm sập worker
                log.exception("listener lỗi")

    # ------------------------------------------------------------ truy vấn
    def is_busy(self, product_id: int) -> bool:
        with self._lock:
            return product_id in self._general_active or product_id in self._cms_pending or self._cms_running == product_id

    def busy_ids(self) -> set[int]:
        with self._lock:
            ids = set(self._general_active) | set(self._cms_pending)
            if self._cms_running is not None:
                ids.add(self._cms_running)
            return ids

    def cms_running(self) -> int | None:
        return self._cms_running

    def cms_pending(self) -> list[int]:
        with self._lock:
            return list(self._cms_pending)

    def stop_requested(self, product_id: int) -> bool:
        return product_id in self._stop

    def request_stop(self, product_id: int) -> None:
        """Đặt cờ; bot kiểm tra giữa các bước, không cắt ngang một bước."""
        with self._lock:
            self._stop.add(product_id)

    # ------------------------------------------------------------ gửi job
    def submit_general(self, kind: str, product_id: int, fn: Callable[[], None]) -> bool:
        if kind not in GENERAL_KINDS:
            raise ValueError(kind)
        with self._lock:
            if product_id in self._general_active:
                return False
            self._general_active[product_id] = kind
        self._emit(Event(kind, product_id, "queued"))
        self._pool.submit(self._run_general, kind, product_id, fn)
        return True

    def _run_general(self, kind: str, product_id: int, fn: Callable[[], None]) -> None:
        self._emit(Event(kind, product_id, "started"))
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            self._finish_general(product_id)
            self._emit(Event(kind, product_id, "failed", getattr(e, "message", None) or str(e)))
            return
        self._finish_general(product_id)
        self._emit(Event(kind, product_id, "finished"))

    def _finish_general(self, product_id: int) -> None:
        with self._lock:
            self._general_active.pop(product_id, None)

    def submit_publish(self, product_id: int, fn: Callable[[], None]) -> int | None:
        """Thêm vào hàng đợi đăng. Trả vị trí (1 = chạy ngay/đang chạy) hoặc None nếu trùng."""
        with self._lock:
            if product_id in self._cms_pending or self._cms_running == product_id:
                return None
            self._stop.discard(product_id)
            self._cms_pending.append(product_id)
            position = len(self._cms_pending) + (1 if self._cms_running is not None else 0)
            self._cms_q.put((product_id, fn))
            if self._cms_thread is None or not self._cms_thread.is_alive():
                self._cms_thread = threading.Thread(target=self._cms_loop, name="cms", daemon=True)
                self._cms_thread.start()
        self._emit(Event("PUBLISH", product_id, "queued", position=position))
        return position

    def _cms_loop(self) -> None:
        while True:
            try:
                product_id, fn = self._cms_q.get(timeout=0.5)
            except queue.Empty:
                with self._lock:
                    if self._cms_q.empty():
                        self._cms_thread = None
                        break
                continue
            with self._lock:
                if product_id in self._cms_pending:
                    self._cms_pending.remove(product_id)
                self._cms_running = product_id
            self._emit(Event("PUBLISH", product_id, "started"))
            try:
                fn()
                phase, msg = "finished", ""
            except StopRequested:
                phase, msg = "stopped", "Đã dừng"
            except Exception as e:  # noqa: BLE001
                phase, msg = "failed", getattr(e, "message", None) or str(e)
            with self._lock:
                self._cms_running = None
                self._stop.discard(product_id)
            self._emit(Event("PUBLISH", product_id, phase, msg))
        if self.on_cms_idle:
            try:
                self.on_cms_idle()  # đóng trình duyệt khi hàng đợi rỗng
            except Exception:  # noqa: BLE001
                log.exception("đóng trình duyệt lỗi")

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)


_queue: TaskQueue | None = None


def get_queue() -> TaskQueue:
    global _queue
    if _queue is None:
        _queue = TaskQueue()
    return _queue
