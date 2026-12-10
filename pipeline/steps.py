"""Các bước pipeline chạy trên dữ liệu thu thập (PL-01, PL-02, PL-07, PL-08). Mỗi bước ghi pipeline_runs."""
from __future__ import annotations

import hashlib
import json
import logging
import math
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy import and_, delete, func, select

from config.settings import settings
from pipeline import DATASETS_DIR, SIM_PLATFORM
from pipeline.runlog import pipeline_run
from preprocessing.text import PIPELINE_VERSION, clean_text, extract_hashtags
from security.crypto import encryption_enabled
from security.detect import ALERT_PREFIX, detect, load_events
from storage import datasets
from storage.database import SessionLocal
from storage.models import ModelRun, PipelineRun, Topic, TopicDaily

logger = logging.getLogger(__name__)
BATCH = 1000


def step_collect(by: str = "cli", dataset: str = "train") -> None:
    """PL-01: chạy 1 lượt thu thập theo cấu hình trên giao diện (code thu thập của collector/) cho bộ `dataset`."""
    RawPost = datasets.get(dataset).RawPost
    with pipeline_run("collect", by) as run:
        run.info["dataset"] = dataset
        if not settings.youtube_api_key and not settings.tiktok_client_key:
            run.status = "skipped"
            run.info["reason"] = "Chưa có YOUTUBE_API_KEY / TIKTOK_CLIENT_KEY trong .env"
            return
        from collector.scheduler import run_once
        with SessionLocal() as s:
            before = s.scalar(select(func.count()).select_from(RawPost)) or 0
        run_once(dataset)
        with SessionLocal() as s:
            after = s.scalar(select(func.count()).select_from(RawPost)) or 0
        run.records_out = after - before
        run.info["total_posts"] = after


def step_clean(by: str = "cli", dataset: str = "train") -> None:
    """PL-02: làm sạch bài mới (chưa có trong clean_posts của bộ `dataset`); đánh dấu ngôn ngữ, spam, trùng lặp."""
    ds = datasets.get(dataset)
    RawPost, CleanPost = ds.RawPost, ds.CleanPost
    with pipeline_run("clean", by) as run, SessionLocal() as s:
        run.info["dataset"] = dataset
        # bản làm sạch của phiên bản cũ bị bỏ để làm lại bằng PIPELINE_VERSION hiện tại (bài thô còn nguyên)
        stale = s.execute(delete(CleanPost).where(CleanPost.pipeline_version != PIPELINE_VERSION)).rowcount
        s.commit()
        # trùng lặp = cùng tác giả (đã băm) đăng cùng nội dung đã làm sạch
        seen = {
            hashlib.sha1(f"{a}|{t}".encode()).hexdigest()
            for a, t in s.execute(select(RawPost.author_hash, CleanPost.clean_text).join(CleanPost, CleanPost.raw_post_id == RawPost.id))
        }
        stats = Counter()
        while True:
            rows = s.execute(
                select(RawPost.id, RawPost.author_hash, RawPost.content)
                .outerjoin(CleanPost, CleanPost.raw_post_id == RawPost.id)
                .where(CleanPost.raw_post_id.is_(None)).order_by(RawPost.id).limit(BATCH)
            ).all()
            if not rows:
                break
            for rid, author, content in rows:
                r = clean_text(content)
                key = hashlib.sha1(f"{author}|{r.text}".encode()).hexdigest()
                dup = key in seen
                seen.add(key)
                tags = extract_hashtags(content)
                stats["with_hashtags"] += bool(tags)
                s.add(CleanPost(raw_post_id=rid, clean_text=r.text, lang=r.lang, is_spam=r.is_spam, is_duplicate=dup,
                                pii_masked=r.pii_masked, hashtags=",".join(tags) or None, pipeline_version=PIPELINE_VERSION))
                stats["spam"] += r.is_spam
                stats["duplicate"] += dup
                stats["pii_masked"] += r.pii_masked
                stats[f"lang_{r.lang}"] += 1
            s.commit()
            run.records_in += len(rows)
        run.records_out = run.records_in - stats["spam"] - stats["duplicate"]
        run.info.update(stats)
        run.info["recleaned_old_version"] = stale


def _usable(q, CleanPost):
    return q.where(CleanPost.lang == "vi", CleanPost.is_spam.is_(False), CleanPost.is_duplicate.is_(False))


# Nguồn dữ liệu: "real" = mọi nền tảng thu thập thật, "sim" = dữ liệu GIẢ LẬP. Xu hướng và giám sát tính riêng từng
# nguồn: trộn hai nguồn thì cửa sổ thời gian, phân phối nhãn và cảnh báo trôi miền của dữ liệu thật bị che mất.
SOURCES = {"real": "dữ liệu thu thập thật", "sim": "dữ liệu GIẢ LẬP (pipeline/simulate.py)"}


def _only(q, source: str, RawPost):
    """Lọc câu truy vấn (đã có RawPost) theo nguồn dữ liệu."""
    return q.where(RawPost.platform == SIM_PLATFORM) if source == "sim" else q.where(RawPost.platform != SIM_PLATFORM)


def _has_source(s, source: str, RawPost) -> bool:
    return s.scalar(_only(select(RawPost.id), source, RawPost).limit(1)) is not None


_P = datasets.PREDICT  # xu hướng, giám sát, dự đoán chỉ chạy trên bộ dữ liệu DỰ ĐOÁN (menu 2)
RawPost, CleanPost, AnalysisResult = _P.RawPost, _P.CleanPost, _P.AnalysisResult  # dùng cho trends/monitor bên dưới


def latest_trends_run(s, prefer: str = "real") -> PipelineRun | None:
    """Lượt trends thành công mới nhất theo nguồn. prefer="real": dữ liệu thật, không có thì lượt cũ chưa tách nguồn
    ("mixed"), cuối cùng mới tới dữ liệu giả lập. prefer="sim": chỉ lượt trên dữ liệu giả lập."""
    runs = s.scalars(select(PipelineRun).where(PipelineRun.step == "trends", PipelineRun.status == "success")
                     .order_by(PipelineRun.id.desc()).limit(100)).all()
    source = lambda r: json.loads(r.message or "{}").get("source", "mixed")  # noqa: E731
    for want in (("real", "mixed", "sim") if prefer == "real" else (prefer,)):
        for r in runs:
            if source(r) == want:
                return r
    return None


def step_predict(by: str = "cli", dataset: str = "predict", runs: dict[str, str] | None = None) -> None:
    """PL-07: gán nhãn quan điểm (BT-01) và cảm xúc (BT-03) cho bộ `dataset`.
    Mặc định dùng mô hình đang được chọn; `runs` = {task: run_code} để chạy bằng mô hình khác (Nam, T-58, đề xuất)."""
    from models.sentiment.predict import load_run, load_selected

    ds = datasets.get(dataset)
    CleanPost, AnalysisResult = ds.CleanPost, ds.AnalysisResult
    with pipeline_run("predict", by) as run:
        run.info["dataset"] = dataset
        for task in ("sentiment", "emotion"):
            code = (runs or {}).get(task)
            if code and not code.startswith(f"{task}-"):
                raise ValueError(f"{code} không phải mô hình {task}")
            pred = load_run(code) if code else load_selected(task)
            if pred is None:
                run.info[task] = "chưa có mô hình được chọn - chạy: python -m pipeline train"
                continue
            done = 0
            with SessionLocal() as s:
                while True:
                    rows = s.execute(_usable(
                        select(CleanPost.raw_post_id, CleanPost.clean_text)
                        .outerjoin(AnalysisResult, and_(AnalysisResult.raw_post_id == CleanPost.raw_post_id,
                                                        AnalysisResult.task == task, AnalysisResult.model_name == pred.name))
                        .where(AnalysisResult.id.is_(None)), CleanPost
                    ).limit(512)).all()
                    if not rows:
                        break
                    for (rid, _), (label, score) in zip(rows, pred.predict([t for _, t in rows])):
                        s.add(AnalysisResult(raw_post_id=rid, task=task, sentiment_label=label, sentiment_score=score, model_name=pred.name))
                    s.commit()
                    done += len(rows)
            run.records_out += done
            run.info[task] = {"model": pred.run_code, "labeled": done, "default": not code}


def _selected_model_name(s, task: str) -> str | None:
    run = s.scalars(select(ModelRun).where(ModelRun.task == task, ModelRun.selected.is_(True))).first()
    return f"{run.model_key}:{run.run_code}"[:64] if run else None


def step_trends(by: str = "cli", days: int = 60) -> None:
    """PL-07: phát hiện chủ đề và phân loại xu hướng trên dữ liệu `days` ngày gần nhất.
    Mỗi nguồn (thật / giả lập) một lượt chạy riêng, ghi `source` trong pipeline_runs.message."""
    with SessionLocal() as s:
        sources = [src for src in SOURCES if _has_source(s, src, RawPost)] or ["real"]
    for source in sources:
        _trends_for(by, days, source)


def _trends_for(by: str, days: int, source: str) -> None:
    from models.trend.trends import analyze, hashtag_trends

    with pipeline_run("trends", by) as run, SessionLocal() as s:
        run.info["source"], run.info["source_label"] = source, SOURCES[source]
        since = datetime.utcnow() - timedelta(days=days)
        sent_model = _selected_model_name(s, "sentiment")
        when = func.coalesce(RawPost.posted_at, RawPost.collected_at)
        tag_rows = s.execute(_only(_usable(select(CleanPost.hashtags, when, RawPost.category).join(RawPost, RawPost.id == CleanPost.raw_post_id)
                                           .where(when >= since, CleanPost.hashtags.is_not(None)), CleanPost), source, RawPost)).all()
        run.info["hashtags"] = hashtag_trends([(h.split(","), d.date(), c) for h, d, c in tag_rows])
        q = _only(_usable(
            select(CleanPost.clean_text, when, RawPost.category, AnalysisResult.sentiment_label)
            .join(RawPost, RawPost.id == CleanPost.raw_post_id)
            .outerjoin(AnalysisResult, and_(AnalysisResult.raw_post_id == CleanPost.raw_post_id,
                                            AnalysisResult.task == "sentiment", AnalysisResult.model_name == (sent_model or "")))
            .where(when >= since), CleanPost
        ), source, RawPost)
        posts = [{"text": t, "day": d.date(), "category": c, "sentiment": lab} for t, d, c, lab in s.execute(q)]
        run.records_in = len(posts)
        topics = analyze(posts)
        for t in topics:
            row = Topic(trend_run_id=run.id, **{k: v for k, v in t.items() if k != "daily"})
            s.add(row)
            s.flush()
            for d in t["daily"]:
                s.add(TopicDaily(topic_id=row.id, day=datetime.combine(d["day"], datetime.min.time()),
                                 count=d["count"], positive=d["positive"], negative=d["negative"]))
        s.commit()
        run.records_out = len(topics)
        run.info["trend_labels"] = dict(Counter(t["trend_label"] for t in topics))
        if not topics:
            run.info["note"] = f"Chưa có nhóm nào đủ {20} bài trong {days} ngày gần nhất"


def _js_distance(p: dict, q: dict) -> float:
    keys = set(p) | set(q)
    sp, sq = sum(p.values()) or 1, sum(q.values()) or 1
    P = {k: p.get(k, 0) / sp for k in keys}
    Q = {k: q.get(k, 0) / sq for k in keys}
    M = {k: (P[k] + Q[k]) / 2 for k in keys}
    kl = lambda a: sum(a[k] * math.log2(a[k] / M[k]) for k in keys if a[k] > 0)  # noqa: E731
    return math.sqrt(max(0.0, (kl(P) + kl(Q)) / 2))


def _health(s, source: str, now: datetime) -> tuple[dict, list[str]]:
    """Sức khỏe dữ liệu + trôi phân phối nhãn của MỘT nguồn (thật / giả lập)."""
    week = now - timedelta(days=7)
    info, alerts = {}, []
    info["posts_24h"] = s.scalar(_only(select(func.count()).select_from(RawPost).where(RawPost.collected_at >= now - timedelta(days=1)), source, RawPost)) or 0
    info["posts_7d"] = s.scalar(_only(select(func.count()).select_from(RawPost).where(RawPost.collected_at >= week), source, RawPost)) or 0
    cleaned = s.execute(_only(select(CleanPost.lang, CleanPost.is_spam, CleanPost.is_duplicate)
                              .join(RawPost, RawPost.id == CleanPost.raw_post_id).where(CleanPost.processed_at >= week), source, RawPost)).all()
    if cleaned:
        info["spam_ratio_7d"] = round(sum(c.is_spam for c in cleaned) / len(cleaned), 4)
        info["non_vi_ratio_7d"] = round(sum(c.lang != "vi" for c in cleaned) / len(cleaned), 4)
        if info["spam_ratio_7d"] > 0.3:
            alerts.append(f"Tỉ lệ spam 7 ngày cao: {info['spam_ratio_7d']:.0%}")
    for task, ds in (("sentiment", "vsfc"), ("emotion", "vsmec")):
        name = _selected_model_name(s, task)
        if not name:
            continue
        rows = s.execute(_only(select(AnalysisResult.sentiment_label, AnalysisResult.sentiment_score)
                               .join(RawPost, RawPost.id == AnalysisResult.raw_post_id)
                               .where(AnalysisResult.task == task, AnalysisResult.model_name == name, AnalysisResult.analyzed_at >= week), source, RawPost)).all()
        if not rows:
            continue
        pred_dist = Counter(r[0] for r in rows)
        meta = json.loads((DATASETS_DIR / ds / "meta.json").read_text(encoding="utf-8"))
        train_dist = Counter(meta["splits"]["train"]["labels"])
        sel = s.scalars(select(ModelRun).where(ModelRun.task == task, ModelRun.selected.is_(True))).first()
        social_meta = DATASETS_DIR / "social" / "meta.json"
        if sel and "+social" in sel.dataset and social_meta.exists():  # mô hình học trên UIT + MXH -> so với phân phối tập ghép
            sm = json.loads(social_meta.read_text(encoding="utf-8"))["splits"]["train"]
            train_dist.update(sm.get("sentiment_labels" if task == "sentiment" else "labels") or {})
        train_dist = dict(train_dist)
        jsd = round(_js_distance(pred_dist, train_dist), 4)
        low_conf = round(sum(r[1] < 0.5 for r in rows) / len(rows), 4)
        info[task] = {"predicted_7d": dict(pred_dist), "train_distribution": train_dist, "js_distance": jsd, "low_confidence_ratio": low_conf}
        if jsd > 0.3:
            alerts.append(f"{task}: phân phối nhãn dự đoán lệch xa dữ liệu huấn luyện (JS={jsd}) - có thể trôi miền dữ liệu")
        if low_conf > 0.4:
            alerts.append(f"{task}: {low_conf:.0%} dự đoán có độ tin cậy < 0.5")
    return info, alerts


def step_monitor(by: str = "cli") -> None:
    """PL-08: số liệu sức khỏe dữ liệu + trôi phân phối nhãn so với dữ liệu huấn luyện + lượt chạy lỗi.
    Số liệu chính và cảnh báo chỉ tính trên dữ liệu thật; dữ liệu giả lập (nếu có) báo riêng ở info["sim"], không sinh cảnh báo."""
    with pipeline_run("monitor", by) as run, SessionLocal() as s:
        now = datetime.utcnow()
        week = now - timedelta(days=7)
        info, alerts = _health(s, "real", now)
        info["source"] = "real"
        if _has_source(s, "sim", RawPost):
            info["sim"] = _health(s, "sim", now)[0]
            info["sim"]["note"] = "Dữ liệu GIẢ LẬP (platform='sim'), không tính vào số liệu và cảnh báo ở trên; xóa: python -m pipeline simulate --purge"
        failed = s.scalar(select(func.count()).select_from(PipelineRun).where(PipelineRun.status == "failed", PipelineRun.started_at >= week)) or 0
        info["failed_runs_7d"] = failed
        if failed:
            alerts.append(f"{failed} lượt chạy pipeline lỗi trong 7 ngày")
        if not encryption_enabled():
            alerts.append("Chưa đặt DATA_ENCRYPTION_KEY: nội dung gốc đang lưu dạng rõ (xem security/crypto.py)")
        sec = detect(load_events(s, now - timedelta(days=1)))
        info["security_alerts_24h"] = [{"kind": a.kind, "key": a.key, "at": a.first_at.isoformat(timespec="seconds"), "count": a.count} for a in sec]
        alerts += [f"{ALERT_PREFIX}{a.message} (lúc {a.first_at:%Y-%m-%d %H:%M})" for a in sec]
        info["alerts"] = alerts
        run.info.update(info)
        run.records_in = info["posts_7d"]
        run.records_out = len(alerts)
