"""Che khóa bí mật trong mọi dòng log (đề xuất, Nam).

Vấn đề: httpx ghi log INFO nguyên URL request, mà YouTube Data API nhận khóa qua query
(`...&key=AIza...`), nên API key hiện ra console / file log / log của API (scheduler chạy trong API).

Cách làm: vá `logging.Formatter.format` một lần cho cả tiến trình, nên áp cho MỌI handler và formatter
(kể cả formatter của uvicorn, vì đều kế thừa logging.Formatter), và cho cả traceback (exc_info).
Che 2 lớp:
  1. tham số dạng `key=...`, `access_token=...`, `client_secret=...` trong URL / thông báo;
  2. giá trị bí mật thật đọc từ settings (khóa YouTube, TikTok, JWT, khóa mã hóa...), ở bất cứ đâu.
`install()` được gọi ở cuối config/settings.py, nên mọi tiến trình đọc cấu hình đều được che.
"""
from __future__ import annotations

import logging
import re

MASK = "***"
_NAMES = r"(key|api_?key|access_token|refresh_token|client_secret|client_key|password|secret)"
# URL/query: key=xxx hoặc key%3Dxxx ; JSON/dict: "key": "xxx" hoặc 'key': 'xxx'
_PARAM_RE = re.compile(r"(?i)(?<![A-Za-z0-9_])" + _NAMES + r"(=|%3D)([^&\s'\",}]+)")
_JSON_RE = re.compile(r"(?i)([\"'])" + _NAMES + r"\1(\s*:\s*)([\"'])([^\"']+)\4")
_SECRET_FIELDS = ("youtube_api_key", "tiktok_client_key", "tiktok_client_secret", "jwt_secret",
                  "data_encryption_key", "anonymization_salt", "postgres_password",
                  "threads_access_token", "model_signing_key")
_MIN_LEN = 8  # giá trị ngắn hơn dễ trùng chữ thường -> không che theo giá trị (vẫn che theo tên tham số)

_secrets: list[str] = []
_installed = False


def redact(text: str) -> str:
    """Trả về text đã che khóa bí mật."""
    if not text:
        return text
    for value in _secrets:
        if value in text:
            text = text.replace(value, MASK)
    text = _PARAM_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{MASK}", text)
    return _JSON_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(1)}{m.group(3)}{m.group(4)}{MASK}{m.group(4)}", text)


def add_secrets(*values: str | None) -> None:
    for v in values:
        if v and len(v) >= _MIN_LEN and v not in _secrets:
            _secrets.append(v)
    _secrets.sort(key=len, reverse=True)  # che chuỗi dài trước


def install(settings=None) -> None:
    """Bật che khóa cho toàn tiến trình (gọi nhiều lần vẫn an toàn)."""
    global _installed
    if settings is not None:
        add_secrets(*(getattr(settings, f, None) for f in _SECRET_FIELDS))
    if _installed:
        return
    original = logging.Formatter.format

    def format(self, record):  # noqa: A001 - ghi đè đúng tên phương thức
        return redact(original(self, record))

    logging.Formatter.format = format
    _installed = True
