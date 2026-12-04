"""Client gọi Threads API của Meta (httpx trực tiếp).

⚠️ CHƯA TEST bằng JSON thật. Endpoint và tên field dưới đây viết theo hiểu biết về tài liệu
Threads API, chưa đối chiếu. Việc đầu tiên khi có access token: gọi thử `search_posts()` với
1 từ khóa, in JSON thật và đối chiếu với `_parse_threads_post` trong collector/pipeline.py
(đặc biệt: có field `username` không, `reply_count`/`like_count` có không, cách phân trang).

Cần quyền `threads_basic` + `threads_keyword_search` (chưa qua xét duyệt thì chỉ gọi được với
tài khoản có vai trò trong app). Token đặt trong `.env`: THREADS_ACCESS_TOKEN.
"""
from __future__ import annotations

import time
from collections.abc import Iterator
from urllib.parse import urlparse

import httpx

from config.settings import settings

BASE_URL = "https://graph.threads.net/v1.0"
POST_FIELDS = "id,text,timestamp,username,permalink,like_count,reply_count"
_THREADS_HOSTS = {"www.threads.net", "threads.net", "www.threads.com", "threads.com"}


class ThreadsAPIError(RuntimeError):
    """Lỗi khi gọi Threads API (token hết hạn, thiếu quyền, bị giới hạn tốc độ...)."""


def extract_video_id(value: str) -> str:
    """Nhận ID bài (chuỗi số) HOẶC permalink Threads (…/@user/post/<code>) và trả về phần định danh.

    Lưu ý: permalink chứa *shortcode* (VD "C8abcDEF"), không phải ID số mà API cần để lấy reply.
    Dán permalink chỉ dùng được cho việc nhận diện; muốn thu thập reply hãy dùng ID số
    (lấy từ kết quả `search_posts`)."""
    value = value.strip()
    parsed = urlparse(value)
    if not parsed.netloc:
        return parsed.path
    if parsed.netloc in _THREADS_HOSTS:
        parts = [p for p in parsed.path.split("/") if p]
        if "post" in parts and parts.index("post") + 1 < len(parts):
            return parts[parts.index("post") + 1]
    return parsed.path.rstrip("/").rsplit("/", 1)[-1]


def _get(path: str, params: dict, retries: int = 3) -> dict:
    if not settings.threads_access_token:
        raise ThreadsAPIError("Chưa đặt THREADS_ACCESS_TOKEN trong .env")
    params = {**params, "access_token": settings.threads_access_token}
    for attempt in range(retries):
        resp = httpx.get(f"{BASE_URL}/{path}", params=params, timeout=20.0)
        if resp.status_code == 429 and attempt < retries - 1:  # bị giới hạn tốc độ -> chờ rồi thử lại
            time.sleep(2 ** attempt * 5)
            continue
        if resp.status_code != 200:
            raise ThreadsAPIError(f"{path} -> HTTP {resp.status_code}: {resp.text}")
        return resp.json()
    raise ThreadsAPIError(f"{path} -> bị giới hạn tốc độ sau {retries} lần thử")


def _iter_pages(path: str, params: dict, max_pages: int | None) -> Iterator[dict]:
    pages = 0
    while True:
        data = _get(path, params)
        yield from data.get("data", [])
        pages += 1
        after = data.get("paging", {}).get("cursors", {}).get("after")
        if not after or not data.get("paging", {}).get("next") or (max_pages is not None and pages >= max_pages):
            return
        params = {**params, "after": after}


def search_posts(query: str, search_type: str = "RECENT", max_pages: int | None = 1) -> Iterator[dict]:
    """Tìm bài công khai theo từ khóa (keyword_search). search_type: RECENT hoặc TOP."""
    params = {"q": query, "search_type": search_type, "fields": POST_FIELDS}
    yield from _iter_pages("keyword_search", params, max_pages)


def iter_replies(post_id: str, max_pages: int | None = None) -> Iterator[dict]:
    """Các reply (bình luận) của 1 bài."""
    yield from _iter_pages(f"{post_id}/replies", {"fields": POST_FIELDS}, max_pages)
