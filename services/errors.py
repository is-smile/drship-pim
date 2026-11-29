class ServiceError(Exception):
    """Lỗi nghiệp vụ có thông điệp tiếng Việt hiển thị thẳng cho người dùng (toast)."""

    def __init__(self, message: str, *, code: str = "error", open_library: str | None = None):
        super().__init__(message)
        self.message = message
        self.code = code
        # "catalog" | "images": giao diện mở Thư viện ở tab tương ứng
        self.open_library = open_library
