"""Kiểm thử collector Threads: parse, thu thập reply, tìm theo từ khóa, client.

Dùng SQLite trong bộ nhớ và client Threads giả - không cần DB hay access token.
Dữ liệu mẫu viết theo hiểu biết về tài liệu API, CHƯA đối chiếu JSON thật.
"""
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from collector import pipeline, threads_client
from security.anonymize import hash_identifier
from storage.database import Base
from storage.models import RawPost


@pytest.fixture()
def db(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(pipeline, "SessionLocal", factory)
    return factory


def _post(pid: str, username: str | None = "nguoi_a", replies: int = 0) -> dict:
    item = {"id": pid, "text": f"bài {pid}", "timestamp": "2026-12-01T10:00:00+0000",
            "like_count": 3, "reply_count": replies}
    if username:
        item["username"] = username
    return item


def test_parse_post_va_reply():
    root = pipeline._parse_threads_post(_post("100"))
    assert root["post_id"] == "100" and root["video_id"] == "100" and root["parent_id"] is None
    assert root["posted_at"].year == 2026

    reply = pipeline._parse_threads_post({**_post("101"), "_root_id": "100"})
    assert reply["video_id"] == "100" and reply["parent_id"] == "100"


def test_parse_thieu_username_dung_unknown():
    assert pipeline._parse_threads_post(_post("100", username=None))["author_identifier"] == "unknown:100"


def test_collect_reply_an_danh_va_bo_trung(db, monkeypatch):
    monkeypatch.setattr(threads_client, "iter_replies", lambda pid, max_pages=None: iter([_post("101"), _post("102", "nguoi_b")]))
    assert pipeline.collect_threads_post("100", category="giá vàng") == 2
    assert pipeline.collect_threads_post("100", category="giá vàng") == 0  # chạy lại không thêm trùng

    with db() as s:
        rows = s.execute(select(RawPost).order_by(RawPost.post_id)).scalars().all()
    assert [r.platform for r in rows] == ["threads", "threads"]
    assert rows[0].author_hash == hash_identifier("nguoi_a")
    assert "nguoi_a" not in rows[0].author_hash
    assert rows[0].video_id == "100" and rows[0].parent_id == "100" and rows[0].category == "giá vàng"


def test_discover_luu_bai_goc_va_reply(db, monkeypatch):
    monkeypatch.setattr(threads_client, "search_posts", lambda q, search_type="RECENT", max_pages=1: iter([_post("100", replies=1), _post("200")]))
    monkeypatch.setattr(threads_client, "iter_replies", lambda pid, max_pages=None: iter([_post("101", "nguoi_b")]))

    result = pipeline.discover_and_collect_threads("giá vàng")
    assert result["100"]["inserted"] == 2 and result["200"]["inserted"] == 1  # chỉ bài có reply mới gọi iter_replies
    with db() as s:
        assert {r.category for r in s.execute(select(RawPost)).scalars()} == {"giá vàng"}
        assert s.execute(select(RawPost).where(RawPost.post_id == "100")).scalar_one().parent_id is None


def test_extract_video_id():
    assert threads_client.extract_video_id("17890123456") == "17890123456"
    assert threads_client.extract_video_id("https://www.threads.net/@user/post/C8abcDEF") == "C8abcDEF"
    assert threads_client.extract_video_id("https://www.threads.com/@user/post/C8abcDEF?xmt=x") == "C8abcDEF"


def test_thieu_token_bao_loi_ro(monkeypatch):
    monkeypatch.setattr(threads_client.settings, "threads_access_token", "")
    with pytest.raises(threads_client.ThreadsAPIError, match="THREADS_ACCESS_TOKEN"):
        list(threads_client.search_posts("giá vàng"))


def test_phan_trang(monkeypatch):
    pages = [
        {"data": [{"id": "1"}], "paging": {"cursors": {"after": "c1"}, "next": "u"}},
        {"data": [{"id": "2"}], "paging": {"cursors": {"after": "c2"}}},
    ]
    calls = []

    def fake_get(path, params, retries=3):
        calls.append(params.get("after"))
        return pages[len(calls) - 1]

    monkeypatch.setattr(threads_client, "_get", fake_get)
    assert [p["id"] for p in threads_client.search_posts("x", max_pages=None)] == ["1", "2"]
    assert calls == [None, "c1"]
