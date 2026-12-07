"""Pydantic schema cho response của API (tách khỏi model ORM ở storage/models.py)."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RawPostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    platform: str
    post_id: str
    author_hash: str
    content: str
    category: str | None
    posted_at: datetime | None
    collected_at: datetime


class PostListResponse(BaseModel):
    items: list[RawPostOut]
    total: int
    page: int
    page_size: int


class StatsResponse(BaseModel):
    total_posts: int
    analyzed: int


class SearchQueryIn(BaseModel):
    platform: str = "youtube"
    query: str
    max_videos: int = 10
    published_within_days: int = 7
    enabled: bool = True
    dataset: Literal["train", "predict"] = "train"  # T-53: cấu hình này thuộc bộ dữ liệu nào


class SearchQueryOut(SearchQueryIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class TrackedVideoIn(BaseModel):
    platform: str
    video_id: str  # chấp nhận ID thuần hoặc URL đầy đủ - server tự trích ID
    label: str | None = None
    enabled: bool = True
    dataset: Literal["train", "predict"] = "train"


class TrackedVideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    platform: str
    video_id: str
    label: str | None
    enabled: bool
    created_at: datetime
    dataset: str = "train"


class TrackedChannelIn(BaseModel):
    channel_id: str  # chấp nhận UCxxxx, URL kênh hoặc @handle - server tự đổi sang UCxxxx
    label: str | None = None
    max_videos: int = 10
    enabled: bool = True
    dataset: Literal["train", "predict"] = "train"


class TrackedChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    platform: str
    channel_id: str
    label: str | None
    max_videos: int
    enabled: bool
    created_at: datetime
    dataset: str = "train"


class CleanPostOut(BaseModel):
    """Một bài đã làm sạch (T-53): chỉ clean_text đã che PII, không trả nội dung gốc."""
    id: int
    platform: str
    category: str | None
    clean_text: str
    lang: str
    is_spam: bool
    is_duplicate: bool
    processed_at: datetime


class CleanPostListResponse(BaseModel):
    items: list[CleanPostOut]
    total: int
    page: int
    page_size: int


class SchedulerStatusOut(BaseModel):
    enabled: bool
    poll_interval_minutes: int
    next_run_at: datetime | None
    dataset: str = "train"
    target_posts: int | None = None  # số bình luận mục tiêu; job tự tắt khi đạt (NULL = không giới hạn)
    total_posts: int = 0  # số bình luận đang có trong bộ dữ liệu


class SchedulerToggleIn(BaseModel):
    enabled: bool
    dataset: Literal["train", "predict"] = "train"
    target_posts: int | None = Field(None, ge=1)  # chỉ gửi khi muốn đổi mục tiêu; bỏ trống = giữ nguyên


# ===== Lâm: xem video đã thu thập và số liệu theo thời gian =====
class VideoOut(BaseModel):
    platform: str
    video_id: str
    title: str
    channel_title: str | None
    published_at: datetime | None
    view_count: int | None  # lần chụp số liệu gần nhất; None nếu chưa có hoặc nền tảng ẩn
    like_count: int | None
    comment_count: int | None
    captured_at: datetime | None
    collected_comments: int  # số bình luận đã lưu trong raw_posts


class VideoListResponse(BaseModel):
    items: list[VideoOut]
    total: int
    page: int
    page_size: int


class VideoSnapshotOut(BaseModel):
    captured_at: datetime
    view_count: int | None
    like_count: int | None
    comment_count: int | None


class VideoTopCommentOut(BaseModel):
    post_id: str
    text: str | None  # clean_text (đã che PII); None nếu bình luận chưa qua bước làm sạch
    like_count: int | None
    reply_count: int | None
    is_reply: bool


class VideoDetailOut(BaseModel):
    video: VideoOut
    description: str | None
    tags: list[str]
    snapshots: list[VideoSnapshotOut]
    top_comments: list[VideoTopCommentOut]
