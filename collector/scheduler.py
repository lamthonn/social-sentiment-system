"""Lập lịch thu thập định kỳ bằng APScheduler.

Có 2 cách chạy:
1. CLI foreground (`python -m collector schedule` / `make collect-schedule`) - dùng
   `BlockingScheduler`, chạy độc lập trong terminal/tmux riêng (xem `run_forever`).
2. Tích hợp trong tiến trình API (`make api`) - dùng `BackgroundScheduler`, bật/tắt qua
   UI (tab "Cấu hình thu thập"), trạng thái bật/tắt lưu trong bảng `scheduler_state` nên
   không mất khi restart API (xem `init`/`set_enabled`/`status`).

⚠️ Không chạy đồng thời cả 2 cách cho cùng 1 bộ .env/DB - sẽ thu thập trùng lặp lãng phí
quota (dữ liệu không bị lỗi vì đã có chặn trùng theo post_id, chỉ là tốn quota vô ích).

Cả 2 cách đều đọc cấu hình TRỰC TIẾP TỪ DB mỗi lượt chạy (bảng `tracked_videos` +
`search_queries`, quản lý qua UI/API - xem api/main.py) - không phải từ .env. Vì vậy
thêm/sửa/xóa video theo dõi hay từ khóa search qua UI có hiệu lực ngay ở lượt chạy kế
tiếp, không cần restart.

Nguồn video mỗi lượt: video theo dõi cố định (tracked_videos), kênh theo dõi (tracked_channels -
rẻ, ~2 unit + 1 unit/video), video thịnh hành (COLLECTOR_TRENDING_ENABLED, 1 unit) và từ khóa
search (đắt nhất). Mỗi lượt còn lưu thông tin + snapshot số liệu video (video_meta,
video_stats_snapshots) để phân tích xu hướng theo thời gian.

⚠️ Quota YouTube: mỗi từ khóa trong search_queries tốn 100 unit/lượt chạy (bất kể
max_videos). VD interval mặc định 60 phút (24 lượt/ngày) x 1 từ khóa = 2.400 unit/ngày
cho riêng phần search, cộng thêm phần lấy comment (1 unit/video) - vẫn thoải mái trong
hạn mức free 10.000 unit/ngày. Thêm nhiều từ khóa hoặc rút ngắn interval thì tính lại.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import func, select

from collector.pipeline import (
    collect_many,
    collect_youtube_channel,
    collect_youtube_trending,
    discover_and_collect_youtube,
)
from config.settings import settings
from storage import datasets
from storage.database import SessionLocal
from storage.models import SchedulerState, SearchQuery, TrackedChannel, TrackedVideo

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _load_tracked_videos(dataset: str = "train") -> dict[str, list[tuple[str, str | None]]]:
    """{platform: [(video_id, category), ...]} cho các video đang bật theo dõi (enabled=True).

    category lấy từ `label` của video (nếu có) - dùng để lọc dữ liệu theo chủ đề sau này.
    """
    result: dict[str, list[tuple[str, str | None]]] = {}
    with SessionLocal() as session:
        rows = session.execute(select(TrackedVideo).where(TrackedVideo.enabled.is_(True), TrackedVideo.dataset == dataset)).scalars().all()
        for row in rows:
            result.setdefault(row.platform, []).append((row.video_id, row.label))
    return result


def _load_search_queries(dataset: str = "train") -> list[dict]:
    """Danh sách từ khóa đang bật (enabled=True), mỗi từ khóa kèm max_videos/days riêng."""
    with SessionLocal() as session:
        rows = session.execute(select(SearchQuery).where(SearchQuery.enabled.is_(True), SearchQuery.dataset == dataset)).scalars().all()
        return [
            {
                "query": row.query,
                "max_videos": row.max_videos,
                "days": row.published_within_days,
            }
            for row in rows
        ]


def _load_tracked_channels(dataset: str = "train") -> list[dict]:
    """Kênh YouTube đang bật theo dõi: mỗi kênh lấy `max_videos` video mới nhất mỗi lượt."""
    with SessionLocal() as session:
        rows = session.execute(select(TrackedChannel).where(TrackedChannel.enabled.is_(True), TrackedChannel.dataset == dataset)).scalars().all()
        return [
            {"channel_id": row.channel_id, "label": row.label, "max_videos": row.max_videos}
            for row in rows
        ]


def _safe(source: str, fn, *args, **kwargs) -> None:
    """Chạy 1 nguồn thu thập; lỗi (hết quota, mạng...) chỉ ghi log để các nguồn còn lại vẫn chạy tiếp."""
    try:
        results = fn(*args, **kwargs)
        logger.info("[%s] kết quả: %s", source, results)
    except Exception:
        logger.exception("[%s] Lỗi - bỏ qua nguồn này trong lượt hiện tại", source)


def run_once(dataset: str = "train") -> None:
    """Chạy 1 lượt thu thập ngay cho bộ dữ liệu `dataset` ("train" hoặc "predict"), đọc cấu hình (video theo dõi +
    từ khóa search) của bộ đó từ DB tại thời điểm gọi. Dùng chung cho CLI (`run_forever`) lẫn scheduler trong API."""
    with datasets.use(dataset):
        _run_once(dataset)
    _stop_if_target_reached(dataset)


def _run_once(dataset: str) -> None:
    platform_video_ids = _load_tracked_videos(dataset)
    search_queries = _load_search_queries(dataset)
    channels = _load_tracked_channels(dataset)
    # video thịnh hành chỉ cho bộ dự đoán (theo dõi liên tục); bộ train chỉ thu đủ lượng cần để huấn luyện
    trending = settings.collector_trending_enabled and dataset == "predict"

    if not platform_video_ids and not search_queries and not channels and not trending:
        logger.warning("[%s] Chưa có video, kênh hay từ khóa nào được cấu hình (qua UI) - bỏ qua lượt này", dataset)
        return

    # incremental=True: mỗi lượt chỉ lấy comment mới (dừng khi gặp trang không có gì mới) -> tiết kiệm quota
    for platform, video_ids in platform_video_ids.items():
        logger.info("[%s] Bắt đầu thu thập định kỳ cho %d video", platform, len(video_ids))
        _safe(platform, collect_many, platform, video_ids, incremental=True)

    for ch in channels:
        _safe(
            f"youtube-channel {ch['channel_id']}", collect_youtube_channel,
            ch["channel_id"], max_videos=ch["max_videos"], category=ch["label"],
        )

    if trending:
        _safe(
            "youtube-trending", collect_youtube_trending,
            region_code=settings.collector_trending_region, max_videos=settings.collector_trending_max_videos,
        )

    for sq in search_queries:
        logger.info("[youtube-search] Tìm video mới cho từ khóa '%s'", sq["query"])
        _safe(
            f"youtube-search '{sq['query']}'", discover_and_collect_youtube,
            sq["query"], max_videos=sq["max_videos"], published_within_days=sq["days"], incremental=True,
        )


def count_posts(dataset: str) -> int:
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(datasets.get(dataset).RawPost)) or 0


def _stop_if_target_reached(dataset: str) -> None:
    """Job thu thập của bộ train tự tắt khi đủ số bình luận mục tiêu (không để DB phình ra)."""
    if _scheduler is None:
        return  # chạy từ CLI, không có job nền để tắt
    target = _load_state(dataset)["target_posts"]
    if target and count_posts(dataset) >= target:
        logger.info("[%s] Đã đủ %d bình luận mục tiêu - tự tắt job thu thập", dataset, target)
        set_enabled(dataset, False)


def run_forever() -> None:
    """CLI foreground: chạy ngay 1 lần rồi lặp lại mỗi `COLLECTOR_POLL_INTERVAL_MINUTES` phút."""
    logger.info(
        "Scheduler khởi động - chu kỳ %d phút, đọc cấu hình từ DB mỗi lượt chạy",
        settings.collector_poll_interval_minutes,
    )
    run_once()  # chạy ngay 1 lần khi start, không đợi hết interval đầu tiên

    scheduler = BlockingScheduler()
    scheduler.add_job(run_once, "interval", minutes=settings.collector_poll_interval_minutes)
    scheduler.start()


# ===== Scheduler chạy nền trong tiến trình API - bật/tắt qua UI (xem api/main.py) =====

_JOB_ID = "auto_collect"  # job của bộ train; bộ predict là "auto_collect_predict"
_scheduler: BackgroundScheduler | None = None
_lock = threading.Lock()


def _job_id(dataset: str) -> str:
    return _JOB_ID if dataset == "train" else f"{_JOB_ID}_{dataset}"


def _load_state(dataset: str) -> dict:
    sid = datasets.get(dataset).scheduler_id
    with SessionLocal() as session:
        row = session.get(SchedulerState, sid)
        if row is None:
            row = SchedulerState(id=sid, enabled=False)
            session.add(row)
            session.commit()
        return {"enabled": row.enabled, "target_posts": row.target_posts}


def _save_state(dataset: str, enabled: bool, target_posts: int | None = None, set_target: bool = False) -> None:
    sid = datasets.get(dataset).scheduler_id
    with SessionLocal() as session:
        row = session.get(SchedulerState, sid)
        if row is None:
            row = SchedulerState(id=sid, enabled=enabled)
            session.add(row)
        row.enabled = enabled
        if set_target:
            row.target_posts = target_posts
        session.commit()


def init() -> None:
    """Gọi 1 lần lúc API khởi động: tạo scheduler nền (hai job - bộ train và bộ predict - đều tạm dừng) và khôi phục
    đúng trạng thái bật/tắt đã lưu trong DB từ lần chạy trước."""
    with _lock:
        global _scheduler
        if _scheduler is not None:
            return
        _scheduler = BackgroundScheduler()
        _scheduler.start()
        for name in datasets.NAMES:
            _scheduler.add_job(
                run_once, "interval", args=[name], minutes=settings.collector_poll_interval_minutes, id=_job_id(name),
            )
            _scheduler.pause_job(_job_id(name))  # mặc định tạm dừng - bật lại ngay dưới đây nếu DB đang enabled

    for name in datasets.NAMES:
        if _load_state(name)["enabled"]:
            set_enabled(name, True)


def shutdown() -> None:
    """Gọi lúc API tắt (tránh rò rỉ thread nền, đặc biệt khi `uvicorn --reload` tự khởi động lại)."""
    global _scheduler
    with _lock:
        if _scheduler is not None:
            _scheduler.shutdown(wait=False)
            _scheduler = None


def status(dataset: str = "train") -> dict:
    assert _scheduler is not None, "Gọi init() trước khi dùng status()"
    job = _scheduler.get_job(_job_id(dataset))
    enabled = job is not None and job.next_run_time is not None
    return {
        "enabled": enabled,
        "poll_interval_minutes": settings.collector_poll_interval_minutes,
        "next_run_at": job.next_run_time if enabled else None,
        "dataset": dataset,
        "target_posts": _load_state(dataset)["target_posts"],
        "total_posts": count_posts(dataset),
    }


def set_enabled(dataset: str, enabled: bool, target_posts: int | None = None, set_target: bool = False) -> dict:
    """Bật/tắt thu thập tự động của một bộ dữ liệu ngay lập tức (lưu vào DB để nhớ qua lần restart API sau).
    Khi bật: chạy luôn 1 lượt ngay (không đợi hết interval đầu), giống hành vi `run_forever`.
    set_target=True: ghi lại số bình luận mục tiêu (None = không giới hạn)."""
    assert _scheduler is not None, "Gọi init() trước khi dùng set_enabled()"
    job_id = _job_id(dataset)
    with _lock:
        if enabled:
            _scheduler.resume_job(job_id)
            _scheduler.add_job(
                run_once, args=[dataset], id=f"{job_id}_kick", next_run_time=datetime.now(), replace_existing=True,
            )
        else:
            _scheduler.pause_job(job_id)
        _save_state(dataset, enabled, target_posts, set_target)
    return status(dataset)
