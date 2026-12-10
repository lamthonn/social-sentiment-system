"""Endpoint của webapp quản lý: đăng nhập, người dùng, nhật ký, dashboard, dữ liệu đã phân tích,
xu hướng, mô hình, điều khiển pipeline. Quyền truy cập khai báo ở api/security_mw.py (RULES)."""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import aliased

from pipeline import DATA_DIR, ROOT
from preprocessing.text import clean_text
from security.auth import (ROLES, audit, create_token, hash_password, login_blocked, record_login_failure,
                           reset_login_failures, validate_password_strength, verify_password)
from security.detect import redact_for_role
from security.import_check import MAX_BYTES
from storage.database import SessionLocal
from storage import datasets
from storage.models import AuditLog, ModelRun, ModelSelection, PipelineRun, Topic, TopicDaily, User

# (Lâm, T-53) Tổng quan và "Dữ liệu đã phân tích" thuộc menu 2 nên đọc bộ bảng DỰ ĐOÁN (predict_*), không phải bộ train.
RawPost, CleanPost, AnalysisResult = datasets.PREDICT.RawPost, datasets.PREDICT.CleanPost, datasets.PREDICT.AnalysisResult

router = APIRouter()


def _user(request: Request) -> dict:
    return request.state.user or {}


def _ip(request: Request) -> str:
    return request.client.host if request.client else "?"


# ===================== Đăng nhập & tài khoản =====================

class LoginIn(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def login(body: LoginIn, request: Request):
    ip, name = _ip(request), body.username.strip().lower()
    if login_blocked(ip, name):
        audit(name, "login", "bị chặn tạm thời do sai nhiều lần", ip, success=False)
        raise HTTPException(429, "Sai mật khẩu quá nhiều lần - thử lại sau 10 phút")
    with SessionLocal() as s:
        user = s.scalars(select(User).where(User.username == name)).first()
        ok = bool(user and user.is_active and verify_password(body.password, user.password_hash))
    if not ok:
        record_login_failure(ip, name)
        audit(name, "login", "sai tên đăng nhập hoặc mật khẩu", ip, success=False)
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")
    reset_login_failures(ip, name)
    audit(name, "login", None, ip)
    return {"token": create_token(user.username, user.role), "user": {"username": user.username, "role": user.role}}


@router.get("/auth/me")
def me(request: Request):
    return _user(request)


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str


@router.post("/auth/change-password")
def change_password(body: ChangePasswordIn, request: Request):
    u = _user(request)
    with SessionLocal() as s:
        user = s.scalars(select(User).where(User.username == u["username"])).first()
        if not verify_password(body.old_password, user.password_hash):
            raise HTTPException(400, "Mật khẩu cũ không đúng")
        try:
            validate_password_strength(body.new_password)
        except ValueError as e:
            raise HTTPException(400, str(e)) from e
        user.password_hash = hash_password(body.new_password)
        s.commit()
    audit(u["username"], "change-password", None, _ip(request))
    return {"ok": True}


class UserIn(BaseModel):
    username: str | None = None
    password: str | None = None
    role: str | None = None
    is_active: bool | None = None


def _user_out(u: User) -> dict:
    return {"id": u.id, "username": u.username, "role": u.role, "is_active": u.is_active, "created_at": u.created_at}


@router.get("/users")
def list_users():
    with SessionLocal() as s:
        return [_user_out(u) for u in s.scalars(select(User).order_by(User.id))]


@router.post("/users", status_code=201)
def create_user(body: UserIn):
    if not body.username or not body.password or body.role not in ROLES:
        raise HTTPException(400, "Cần tên đăng nhập, mật khẩu và vai trò hợp lệ")
    try:
        validate_password_strength(body.password)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    with SessionLocal() as s:
        name = body.username.strip().lower()
        if s.scalars(select(User).where(User.username == name)).first():
            raise HTTPException(409, "Tên đăng nhập đã tồn tại")
        u = User(username=name, password_hash=hash_password(body.password), role=body.role)
        s.add(u)
        s.commit()
        return _user_out(u)


@router.put("/users/{user_id}")
def update_user(user_id: int, body: UserIn, request: Request):
    with SessionLocal() as s:
        u = s.get(User, user_id)
        if not u:
            raise HTTPException(404, "Không tìm thấy tài khoản")
        if u.username == _user(request)["username"] and (body.is_active is False or (body.role and body.role != "admin")):
            raise HTTPException(400, "Không tự khóa hay tự hạ quyền tài khoản đang đăng nhập")
        if body.role:
            if body.role not in ROLES:
                raise HTTPException(400, "Vai trò không hợp lệ")
            u.role = body.role
        if body.is_active is not None:
            u.is_active = body.is_active
        if body.password:
            try:
                validate_password_strength(body.password)
            except ValueError as e:
                raise HTTPException(400, str(e)) from e
            u.password_hash = hash_password(body.password)
        s.commit()
        return _user_out(u)


@router.get("/audit")
def list_audit(page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200), username: str | None = None,
               action: str | None = None, failed_only: bool = False):
    with SessionLocal() as s:
        q = select(AuditLog)
        if username:
            q = q.where(AuditLog.username == username)
        if action:
            q = q.where(AuditLog.action.ilike(f"%{action}%"))
        if failed_only:
            q = q.where(AuditLog.success.is_(False))
        total = s.scalar(select(func.count()).select_from(q.subquery()))
        rows = s.scalars(q.order_by(AuditLog.at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
        return {"total": total, "items": [{"id": r.id, "at": r.at, "username": r.username, "action": r.action,
                                           "detail": r.detail, "ip": r.ip, "success": r.success} for r in rows]}


# ===================== Dashboard =====================

def _selected(s, task: str) -> ModelRun | None:
    return s.scalars(select(ModelRun).where(ModelRun.task == task, ModelRun.selected.is_(True))).first()


def _view_run(s, task: str, run_code: str | None) -> ModelRun | None:
    """(Nam, T-58) Mô hình để xem kết quả: run_code chỉ định (đã chạy dự đoán bằng mô hình đó) hoặc mô hình đang dùng."""
    if not run_code:
        return _selected(s, task)
    run = s.scalars(select(ModelRun).where(ModelRun.run_code == run_code, ModelRun.task == task)).first()
    if run is None:
        raise HTTPException(404, f"Không có mô hình {task} {run_code}")
    return run


def _model_name(run: ModelRun | None) -> str:
    return f"{run.model_key}:{run.run_code}"[:64] if run else "-"


def _usable(q):
    return q.where(CleanPost.lang == "vi", CleanPost.is_spam.is_(False), CleanPost.is_duplicate.is_(False))


@router.get("/dashboard/summary")
def dashboard(request: Request, days: int = Query(30, ge=1, le=365), category: str | None = None,
              source: str = Query("real", pattern="^(real|sim|all)$"),
              sentiment_run: str | None = None, emotion_run: str | None = None):
    # source: real = chỉ dữ liệu thu thập thật (mặc định), sim = chỉ dữ liệu giả lập, all = cả hai
    from pipeline import SIM_PLATFORM
    with SessionLocal() as s:
        when = func.coalesce(RawPost.posted_at, RawPost.collected_at)
        since = datetime.utcnow() - timedelta(days=days)
        sel = {"sentiment": _view_run(s, "sentiment", sentiment_run), "emotion": _view_run(s, "emotion", emotion_run)}

        def by_source(q):
            if source == "real":
                return q.where(RawPost.platform != SIM_PLATFORM)
            return q.where(RawPost.platform == SIM_PLATFORM) if source == "sim" else q

        def scoped(q):
            q = by_source(q.where(when >= since))
            return q.where(RawPost.category == category) if category else q

        totals = {
            "raw": s.scalar(scoped(select(func.count()).select_from(RawPost))) or 0,
            "clean": s.scalar(scoped(select(func.count()).select_from(CleanPost).join(RawPost, RawPost.id == CleanPost.raw_post_id))) or 0,
            "usable": s.scalar(scoped(_usable(select(func.count()).select_from(CleanPost).join(RawPost, RawPost.id == CleanPost.raw_post_id)))) or 0,
        }
        dist, series = {}, {}
        for task, run in sel.items():
            base = (select(AnalysisResult.sentiment_label, func.count())
                    .join(RawPost, RawPost.id == AnalysisResult.raw_post_id)
                    .where(AnalysisResult.task == task, AnalysisResult.model_name == _model_name(run)))
            dist[task] = dict(s.execute(scoped(base).group_by(AnalysisResult.sentiment_label)).all())
            totals[f"analyzed_{task}"] = sum(dist[task].values())
            day = func.date_trunc("day", when)
            rows = s.execute(scoped(select(day, AnalysisResult.sentiment_label, func.count())
                                    .join(RawPost, RawPost.id == AnalysisResult.raw_post_id)
                                    .where(AnalysisResult.task == task, AnalysisResult.model_name == _model_name(run)))
                             .group_by(day, AnalysisResult.sentiment_label).order_by(day)).all()
            series[task] = [{"day": d.date().isoformat(), "label": lab, "count": c} for d, lab, c in rows]
        by_cat = s.execute(scoped(select(RawPost.category, AnalysisResult.sentiment_label, func.count())
                                  .join(RawPost, RawPost.id == AnalysisResult.raw_post_id)
                                  .where(AnalysisResult.task == "sentiment", AnalysisResult.model_name == _model_name(sel["sentiment"])))
                           .group_by(RawPost.category, AnalysisResult.sentiment_label)).all()
        monitor = s.scalars(select(PipelineRun).where(PipelineRun.step == "monitor", PipelineRun.status == "success")
                            .order_by(PipelineRun.id.desc())).first()
        categories = s.scalars(by_source(select(RawPost.category).where(RawPost.category.is_not(None))).distinct().order_by(RawPost.category)).all()
        sim_posts = s.scalar(select(func.count()).select_from(RawPost).where(RawPost.platform == SIM_PLATFORM)) or 0
        return {
            "source": source, "sim_posts": sim_posts,
            "totals": totals, "distribution": dist, "series": series,
            "by_category": [{"category": c or "(không gắn)", "label": lab, "count": n} for c, lab, n in by_cat],
            "models": {t: ({"run_code": r.run_code, "model_name": r.model_name, "f1_macro": r.f1_macro} if r else None) for t, r in sel.items()},
            "monitor": {"at": monitor.finished_at, **redact_for_role(json.loads(monitor.message or "{}"), _user(request).get("role"))} if monitor else None,
            "categories": categories,
        }


@router.get("/dashboard/models")
def predicted_models():
    """(Nam, T-58) Các mô hình đã có kết quả dự đoán trên bộ dữ liệu dự đoán (để chọn xem kết quả theo mô hình)."""
    with SessionLocal() as s:
        counts = dict(s.execute(select(AnalysisResult.model_name, func.count()).group_by(AnalysisResult.model_name)).all())
        out = []
        for r in s.scalars(select(ModelRun).order_by(ModelRun.task, ModelRun.created_at.desc())):
            n = counts.get(_model_name(r))
            if n or r.selected:
                out.append({"run_code": r.run_code, "task": r.task, "model_name": r.model_name, "version": r.version,
                            "selected": r.selected, "predicted": n or 0})
        return out


# ===================== Dữ liệu đã phân tích =====================

@router.get("/analysis/posts")
def analysis_posts(request: Request, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                   q: str | None = None, category: str | None = None, platform: str | None = None,
                   sentiment: str | None = None, emotion: str | None = None, include_spam: bool = False,
                   sentiment_run: str | None = None, emotion_run: str | None = None):
    is_admin = _user(request).get("role") == "admin"
    with SessionLocal() as s:
        sel = {"sentiment": _model_name(_view_run(s, "sentiment", sentiment_run)),
               "emotion": _model_name(_view_run(s, "emotion", emotion_run))}
        sa, ea = aliased(AnalysisResult), aliased(AnalysisResult)
        query = (select(RawPost, CleanPost, sa.sentiment_label, sa.sentiment_score, ea.sentiment_label, ea.sentiment_score)
                 .outerjoin(CleanPost, CleanPost.raw_post_id == RawPost.id)
                 .outerjoin(sa, and_(sa.raw_post_id == RawPost.id, sa.task == "sentiment", sa.model_name == sel["sentiment"]))
                 .outerjoin(ea, and_(ea.raw_post_id == RawPost.id, ea.task == "emotion", ea.model_name == sel["emotion"])))
        if q:
            # chỉ tìm trên văn bản đã làm sạch: nội dung gốc được mã hóa khi lưu (T-28) nên SQL không đọc được
            needle = clean_text(q).text or q.lower()
            query = query.where(CleanPost.clean_text.ilike(f"%{needle}%"))
        if category:
            query = query.where(RawPost.category == category)
        if platform:
            query = query.where(RawPost.platform == platform)
        if sentiment:
            query = query.where(sa.sentiment_label == sentiment)
        if emotion:
            query = query.where(ea.sentiment_label == emotion)
        if not include_spam:
            query = query.where(or_(CleanPost.raw_post_id.is_(None), and_(CleanPost.is_spam.is_(False), CleanPost.is_duplicate.is_(False))))
        total = s.scalar(select(func.count()).select_from(query.subquery()))
        rows = s.execute(query.order_by(RawPost.collected_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
        items = []
        for raw, clean, sl, ss, el, es in rows:
            items.append({
                "id": raw.id, "platform": raw.platform, "category": raw.category, "author_hash": raw.author_hash[:12],
                "posted_at": raw.posted_at, "collected_at": raw.collected_at,
                # Phân tích viên chỉ thấy văn bản đã che SĐT/email (NV-09); nội dung gốc chỉ admin xem được
                "text": clean.clean_text if clean else None, "content": raw.content if is_admin else None,
                "lang": clean.lang if clean else None, "is_spam": clean.is_spam if clean else None,
                "sentiment": sl, "sentiment_score": ss, "emotion": el, "emotion_score": es,
            })
        return {"total": total, "items": items, "page": page, "page_size": page_size}


# ===================== Xu hướng =====================

@router.get("/topics/latest")
def latest_topics(category: str | None = None):
    with SessionLocal() as s:
        # ưu tiên lượt chạy trên dữ liệu thật; message có "source" (real / sim / thiếu = lượt cũ trộn nguồn)
        from pipeline.steps import latest_trends_run
        run = latest_trends_run(s, "real")
        if not run:
            return {"run": None, "topics": []}
        q = select(Topic).where(Topic.trend_run_id == run.id)
        if category:
            q = q.where(Topic.category == category)
        topics = s.scalars(q.order_by(Topic.size.desc())).all()
        daily = {}
        for d in s.scalars(select(TopicDaily).where(TopicDaily.topic_id.in_([t.id for t in topics])).order_by(TopicDaily.day)):
            daily.setdefault(d.topic_id, []).append({"day": d.day.date().isoformat(), "count": d.count, "positive": d.positive, "negative": d.negative})
        return {
            "run": {"id": run.id, "finished_at": run.finished_at, "source": "mixed", **json.loads(run.message or "{}")},
            "topics": [{"id": t.id, "category": t.category, "keywords": t.keywords, "size": t.size, "trend_label": t.trend_label,
                        "growth": t.growth, "sentiment_shift": t.sentiment_shift, "positive_share": t.positive_share,
                        "negative_share": t.negative_share, "neutral_share": t.neutral_share, "daily": daily.get(t.id, [])} for t in topics],
        }


# ===================== Mô hình =====================

def _run_out(r: ModelRun) -> dict:
    return {"id": r.id, "run_code": r.run_code, "task": r.task, "model_key": r.model_key, "model_name": r.model_name,
            "dataset": r.dataset, "dataset_version": r.dataset_version, "params": json.loads(r.params),
            "accuracy": r.accuracy, "f1_macro": r.f1_macro, "precision_macro": r.precision_macro, "recall_macro": r.recall_macro,
            "per_class": json.loads(r.per_class), "confusion": json.loads(r.confusion), "train_seconds": r.train_seconds,
            "selected": r.selected, "selected_by": r.selected_by, "created_at": r.created_at,
            # T-34/T-29: F1 trên tập MXH chung + kết quả cổng kiểm định (bỏ chi tiết ma trận MXH cho gọn)
            "f1_social": r.f1_social, "validation": _validation_out(r.validation), "sealed": bool(r.artifact_digest),
            "version": r.version}


def _validation_out(raw: str | None) -> dict | None:
    if not raw:
        return None
    v = json.loads(raw)
    soc = v.get("social") or {}
    return {"passed": v.get("passed"), "checks": v.get("checks"),
            "social": {k: soc.get(k) for k in ("accuracy", "f1_macro", "majority_f1", "per_noise", "n", "synthetic")} if soc else None}


@router.get("/models/runs")
def model_runs(task: str | None = None):
    with SessionLocal() as s:
        q = select(ModelRun).order_by(ModelRun.task, ModelRun.f1_macro.desc())
        if task:
            q = q.where(ModelRun.task == task)
        return [_run_out(r) for r in s.scalars(q)]


@router.post("/models/{run_id}/select")
def select_model(run_id: int, request: Request):
    from models.sentiment.train import select_run
    with SessionLocal() as s:
        run = s.get(ModelRun, run_id)
        if not run:
            raise HTTPException(404, "Không tìm thấy lần huấn luyện")
        from models.sentiment.validate import passed
        if not passed(run):  # T-29: không đưa vào dùng mô hình chưa qua cổng kiểm định (artifact lạ, mô hình hỏng...)
            raise HTTPException(409, "Lần huấn luyện này chưa qua cổng kiểm định - chạy: python -m pipeline assess")
        select_run(run_id, s, by=_user(request)["username"])
        return _run_out(s.get(ModelRun, run_id))


class AutoSelectIn(BaseModel):
    task: str


@router.post("/models/auto")
def auto_select(body: AutoSelectIn):
    """(Nam, T-34) Bỏ ghim tay: chọn lại theo QD-12 và để các lần huấn luyện sau tự thay nếu tốt hơn."""
    from models.sentiment.train import select_best
    if body.task not in ("sentiment", "emotion"):
        raise HTTPException(400, "task phải là sentiment hoặc emotion")
    with SessionLocal() as s:
        code = select_best(body.task, s)
        if code is None:
            raise HTTPException(409, "Chưa có lần huấn luyện nào qua cổng kiểm định cho task này")
        return _run_out(_selected(s, body.task))


@router.post("/models/import", status_code=202)
async def import_model(request: Request, select_after: bool = False):
    """(Nam, T-56) Tải lên gói mô hình đã ký (.sssmodel, tạo bằng `python -m models.sentiment.bundle export`).
    Thân request là nội dung file (application/octet-stream), không dùng multipart. Chữ ký HMAC được kiểm ngay;
    phần nhập (giải nén, kiểm định, nạp thử - có thể vài phút trên CPU) chạy nền, theo dõi ở /pipeline/runs?step=model-import."""
    import uuid

    from models.sentiment.bundle import MAX_TOTAL_BYTES
    declared = int(request.headers.get("content-length") or 0)
    if declared > MAX_TOTAL_BYTES:
        raise HTTPException(413, "Gói quá lớn")
    incoming = DATA_DIR / "models" / ".incoming"
    incoming.mkdir(parents=True, exist_ok=True)
    path = incoming / f"{uuid.uuid4().hex}.sssmodel"
    size = 0
    try:
        with path.open("wb") as f:
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_TOTAL_BYTES:
                    raise HTTPException(413, "Gói quá lớn")
                f.write(chunk)
        if size == 0:
            raise HTTPException(400, "Chưa có nội dung file")
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return _start_import(request, path, size, select_after)


def _start_import(request: Request, path, size: int, select_after: bool) -> dict:
    """Kiểm chữ ký gói đã nằm trên đĩa rồi chạy nhập nền. Lỗi thì xóa file."""
    from models.sentiment.bundle import BundleError, read_verified
    user = _user(request)
    try:
        meta = read_verified(path)  # chữ ký + cấu trúc; sai thì không bao giờ giải nén
    except BundleError as e:
        path.unlink(missing_ok=True)
        raise HTTPException(400, str(e)) from e
    args = [sys.executable, "-m", "models.sentiment.bundle", "import", str(path), "--by", user["username"], "--delete-after"]
    if select_after:
        args.append("--select")
    with _lock:
        p = _procs.get("train")  # dùng chung khóa với huấn luyện/assess: không nhập khi đang chấm mô hình
        if p and p.poll() is None:
            path.unlink(missing_ok=True)
            raise HTTPException(409, "Đang huấn luyện/chấm mô hình - thử lại sau")
        logs = DATA_DIR / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        log = open(logs / f"{datetime.now():%Y%m%d-%H%M%S}-model-import.log", "w", encoding="utf-8")  # noqa: SIM115
        _procs["train"] = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                           env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    audit(user["username"], "model-import", f"{size} byte: {', '.join(r['run_code'] for r in meta['runs'])}",
          request.client.host if request.client else None)
    return {"started": True, "runs": [r["run_code"] for r in meta["runs"]], "bytes": size,
            "source_versions": meta.get("versions")}


# ----- (Nam, T-57) Tải gói lên theo từng phần: vượt giới hạn kích thước request của proxy, chạy song song, đứt mạng thì tải tiếp -----
# Mỗi phiên tải lên là 1 thư mục data/models/.uploads/<id>/ gồm data.bin (cấp sẵn đủ kích thước, ghi đúng vị trí offset)
# và parts/<offset>-<len> (đánh dấu phần đã ghi xong). Không cần ghép file nên chỉ tốn 1 lần dung lượng; nhiều worker ghi song song an toàn.
UPLOADS_DIR = DATA_DIR / "models" / ".uploads"
UPLOAD_TTL = timedelta(hours=24)
CHUNK_MAX = 64 * 1024**2  # server nhận tối đa 64 MB/phần; kích thước gợi ý lấy từ settings.model_upload_chunk_mb


class UploadIn(BaseModel):
    name: str = Field(max_length=255)
    size: int = Field(gt=0)


def _upload_dir(upload_id: str):
    import re
    if not re.fullmatch(r"[0-9a-f]{32}", upload_id):
        raise HTTPException(400, "Mã phiên tải lên không hợp lệ")
    d = UPLOADS_DIR / upload_id
    if not (d / "meta.json").exists():
        raise HTTPException(404, "Không có phiên tải lên này (có thể đã hết hạn sau 24 giờ) - tải lại từ đầu")
    return d


def _received(d) -> list[list[int]]:
    """Các đoạn đã ghi xong, đã gộp: [[start, end), ...]."""
    parts = sorted(tuple(map(int, p.name.split("-"))) for p in (d / "parts").iterdir() if not p.name.startswith("."))
    out: list[list[int]] = []
    for off, n in parts:
        if out and off <= out[-1][1]:
            out[-1][1] = max(out[-1][1], off + n)
        else:
            out.append([off, off + n])
    return out


def _purge_stale_uploads() -> None:
    import shutil
    if not UPLOADS_DIR.exists():
        return
    cutoff = datetime.now().timestamp() - UPLOAD_TTL.total_seconds()
    for d in UPLOADS_DIR.iterdir():
        if d.is_dir() and d.stat().st_mtime < cutoff:
            shutil.rmtree(d, ignore_errors=True)


@router.post("/models/import/uploads", status_code=201)
def upload_create(body: UploadIn, request: Request):
    """(Nam, T-57) Mở phiên tải lên. Trả mã phiên + kích thước phần gợi ý."""
    import shutil
    import uuid

    from config.settings import settings
    from models.sentiment.bundle import MAX_TOTAL_BYTES
    if body.size > MAX_TOTAL_BYTES:
        raise HTTPException(413, "Gói quá lớn")
    _purge_stale_uploads()
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(UPLOADS_DIR).free
    if free < body.size * 2.5:  # file tải lên + giải nén + dư
        raise HTTPException(507, f"Server không đủ dung lượng trống ({free / 1024**3:.1f} GB) cho gói {body.size / 1024**3:.2f} GB")
    upload_id = uuid.uuid4().hex
    d = UPLOADS_DIR / upload_id
    (d / "parts").mkdir(parents=True)
    with (d / "data.bin").open("wb") as f:
        f.truncate(body.size)  # file thưa, chưa chiếm đĩa thật
    (d / "meta.json").write_text(json.dumps({"name": body.name, "size": body.size, "by": _user(request)["username"],
                                             "created_at": datetime.now().isoformat()}), encoding="utf-8")
    chunk = max(1, min(settings.model_upload_chunk_mb, CHUNK_MAX // 1024**2)) * 1024**2
    return {"upload_id": upload_id, "size": body.size, "chunk_size": chunk, "received": []}


@router.get("/models/import/uploads/{upload_id}")
def upload_status(upload_id: str):
    """(Nam, T-57) Trạng thái phiên tải lên - dùng để tải tiếp sau khi đứt mạng."""
    d = _upload_dir(upload_id)
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    return {"upload_id": upload_id, "size": meta["size"], "name": meta["name"], "received": _received(d)}


@router.put("/models/import/uploads/{upload_id}")
async def upload_chunk(upload_id: str, request: Request, offset: int = Query(ge=0)):
    """(Nam, T-57) Ghi 1 phần vào đúng vị trí offset. Gửi lại cùng phần thì ghi đè (an toàn khi thử lại).
    Header X-Chunk-Sha256 (nếu có) được kiểm để phát hiện phần bị hỏng trên đường truyền."""
    import asyncio
    import hashlib
    import os
    d = _upload_dir(upload_id)
    size = json.loads((d / "meta.json").read_text(encoding="utf-8"))["size"]
    if int(request.headers.get("content-length") or 0) > CHUNK_MAX:
        raise HTTPException(413, "Phần quá lớn")
    buf = bytearray()
    async for c in request.stream():
        buf += c
        if len(buf) > CHUNK_MAX:
            raise HTTPException(413, "Phần quá lớn")
    if not buf:
        raise HTTPException(400, "Phần rỗng")
    if offset + len(buf) > size:
        raise HTTPException(400, "Phần vượt quá kích thước gói")
    want = request.headers.get("x-chunk-sha256")
    if want and hashlib.sha256(buf).hexdigest() != want.lower():
        raise HTTPException(422, "Phần bị hỏng trên đường truyền (sai SHA-256) - gửi lại")

    def write() -> None:
        with (d / "data.bin").open("r+b") as f:
            f.seek(offset)
            f.write(buf)
            f.flush()
            os.fsync(f.fileno())
        tmp = d / "parts" / f".{offset}-{len(buf)}.tmp"
        tmp.touch()
        tmp.replace(d / "parts" / f"{offset}-{len(buf)}")  # đánh dấu sau khi dữ liệu đã xuống đĩa

    await asyncio.to_thread(write)
    return {"offset": offset, "length": len(buf)}


@router.post("/models/import/uploads/{upload_id}/finish", status_code=202)
def upload_finish(upload_id: str, request: Request, select_after: bool = False):
    """(Nam, T-57) Đủ các phần thì kiểm chữ ký và nhập nền như /models/import."""
    import shutil
    d = _upload_dir(upload_id)
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    got = _received(d)
    if got != [[0, meta["size"]]]:
        missing = meta["size"] - sum(e - s for s, e in got)
        raise HTTPException(409, f"Chưa nhận đủ gói (thiếu {missing} byte) - tải tiếp các phần còn thiếu")
    with _lock:
        p = _procs.get("train")
        if p and p.poll() is None:  # giữ nguyên phần đã tải, client gọi finish lại sau
            raise HTTPException(423, "Server đang nhập gói khác hoặc đang huấn luyện - gói đã nhận đủ, thử kết thúc lại sau")
    incoming = DATA_DIR / "models" / ".incoming"
    incoming.mkdir(parents=True, exist_ok=True)
    path = incoming / f"{upload_id}.sssmodel"
    (d / "data.bin").replace(path)
    shutil.rmtree(d, ignore_errors=True)
    return _start_import(request, path, meta["size"], select_after)


@router.delete("/models/import/uploads/{upload_id}")
def upload_cancel(upload_id: str):
    """(Nam, T-57) Hủy phiên tải lên, xóa phần đã nhận."""
    import shutil
    shutil.rmtree(_upload_dir(upload_id), ignore_errors=True)
    return {"deleted": upload_id}


# ----- (Nam, T-58) Đóng gói mô hình thành .sssmodel từ webapp (như `bundle export`), tải gói về để đẩy lên server khác -----

EXPORTS_DIR = DATA_DIR / "exports"
EXPORT_NAME_RE = r"^[A-Za-z0-9._-]{1,120}\.sssmodel$"
_export_lock = threading.Lock()


class ExportIn(BaseModel):
    run_codes: list[str] = Field(default_factory=list, max_length=50)
    selected: bool = False  # true = gộp mọi mô hình đang dùng (như --selected)


def _export_out(f) -> dict:
    st = f.stat()
    return {"name": f.name, "size": st.st_size, "created_at": datetime.utcfromtimestamp(st.st_mtime).isoformat(timespec="seconds")}


def _export_file(name: str):
    import re
    if not re.match(EXPORT_NAME_RE, name):
        raise HTTPException(400, "Tên gói không hợp lệ")
    f = EXPORTS_DIR / name
    if not f.is_file():
        raise HTTPException(404, "Không có gói này")
    return f


@router.get("/models/exports")
def list_exports():
    """(Nam, T-58) Các gói đã đóng trong data/exports/, mới nhất trước."""
    if not EXPORTS_DIR.is_dir():
        return []
    files = sorted(EXPORTS_DIR.glob("*.sssmodel"), key=lambda f: f.stat().st_mtime, reverse=True)
    return [_export_out(f) for f in files]


@router.post("/models/exports", status_code=201)
async def create_export(body: ExportIn, request: Request):
    """(Nam, T-58) Đóng gói các mô hình chọn (ensemble tự kéo theo thành viên), ký bằng MODEL_SIGNING_KEY."""
    import asyncio

    from models.sentiment.bundle import RUN_CODE_RE, BundleError, export, read_verified
    codes = list(dict.fromkeys(body.run_codes))
    if body.selected:
        with SessionLocal() as s:
            codes += [c for c in s.scalars(select(ModelRun.run_code).where(ModelRun.selected.is_(True)).order_by(ModelRun.task))
                      if c not in codes]
    if not codes:
        raise HTTPException(400, "Chưa chọn mô hình nào để đóng gói")
    bad = [c for c in codes if not RUN_CODE_RE.match(c)]
    if bad:
        raise HTTPException(400, f"Mã lần huấn luyện không hợp lệ: {bad[:3]}")
    if not _export_lock.acquire(blocking=False):
        raise HTTPException(409, "Đang đóng gói một gói khác - thử lại sau")
    try:
        path = await asyncio.to_thread(export, codes)  # vài chục giây với gói ~1 GB (băm SHA-256 + ghi zip)
        meta = read_verified(path)
    except BundleError as e:
        raise HTTPException(400, str(e)) from e
    finally:
        _export_lock.release()
    audit(_user(request)["username"], "model-export", f"{path.name}: {', '.join(codes)}", _ip(request))
    return {**_export_out(path), "primary": meta.get("primary"), "runs": [r["run_code"] for r in meta["runs"]]}


@router.get("/models/exports/{name}")
def download_export(name: str, request: Request):
    """(Nam, T-58) Tải gói về máy (ghi nhật ký vì gói chứa toàn bộ mô hình)."""
    from fastapi.responses import FileResponse
    f = _export_file(name)
    audit(_user(request)["username"], "model-export-download", f.name, _ip(request))
    return FileResponse(f, media_type="application/octet-stream", filename=f.name)


@router.get("/models/exports/{name}/info")
def export_info(name: str):
    """(Nam, T-58) Nội dung một gói: các mô hình bên trong (đọc bundle.json sau khi kiểm chữ ký, không giải nén)."""
    import zipfile

    from models.sentiment.bundle import BundleError, read_verified
    f = _export_file(name)
    try:
        meta = read_verified(f)
    except BundleError as e:
        raise HTTPException(400, str(e)) from e
    with zipfile.ZipFile(f) as z:
        sizes: dict[str, int] = {}
        for i in z.infolist():
            parts = i.filename.split("/")
            if len(parts) == 3 and parts[0] == "runs":
                sizes[parts[1]] = sizes.get(parts[1], 0) + i.file_size
    primary = set(meta.get("primary") or [])
    members = {m for r in meta["runs"] if r.get("model_key") == "ensemble"
               for m in (json.loads(r["params"]) if isinstance(r.get("params"), str) else r.get("params") or {}).get("members", [])}
    with SessionLocal() as s:
        here = {r.run_code: r.artifact_digest for r in s.scalars(select(ModelRun).where(ModelRun.run_code.in_([x["run_code"] for x in meta["runs"]])))}
    runs = [{"run_code": r["run_code"], "task": r.get("task"), "model_key": r.get("model_key"), "model_name": r.get("model_name"),
             "version": r.get("version"), "dataset": r.get("dataset"), "accuracy": r.get("accuracy"), "f1_macro": r.get("f1_macro"),
             "f1_social": r.get("f1_social"), "created_at": r.get("created_at"), "files": len(r.get("files") or {}),
             "size": sizes.get(r["run_code"], 0), "primary": r["run_code"] in primary if primary else r["run_code"] not in members,
             "member": r["run_code"] in members,
             # máy này đã có đúng bản này chưa (nhập lại sẽ bỏ qua) / có cùng mã nhưng khác nội dung (nhập sẽ báo lỗi)
             "here": "same" if here.get(r["run_code"]) == r.get("artifact_digest") else ("conflict" if r["run_code"] in here else "new")}
            for r in meta["runs"]]
    return {**_export_out(f), "exported_at": meta.get("exported_at"), "versions": meta.get("versions"), "runs": runs}


@router.delete("/models/exports/{name}")
def delete_export(name: str, request: Request):
    """(Nam, T-58) Xóa gói đã đóng (không ảnh hưởng mô hình)."""
    _export_file(name).unlink()
    audit(_user(request)["username"], "model-export-delete", name, _ip(request))
    return {"deleted": name}


@router.get("/models/selections")
def model_selections(task: str | None = None, limit: int = Query(50, ge=1, le=200)):
    """(Nam, T-34) Lịch sử đổi mô hình đang dùng (mới nhất trước)."""
    with SessionLocal() as s:
        q = select(ModelSelection).order_by(ModelSelection.created_at.desc(), ModelSelection.id.desc()).limit(limit)
        if task:
            q = q.where(ModelSelection.task == task)
        rows = list(s.scalars(q))
        runs = {r.id: r for r in s.scalars(select(ModelRun).where(ModelRun.id.in_({x.run_id for x in rows})))} if rows else {}
        return [{"id": x.id, "task": x.task, "run_id": x.run_id, "run_code": x.run_code, "previous_run_code": x.previous_run_code,
                 "mode": x.mode, "by": x.by, "reason": x.reason, "created_at": x.created_at,
                 "model_name": runs[x.run_id].model_name if x.run_id in runs else None,
                 "f1_social": runs[x.run_id].f1_social if x.run_id in runs else None,
                 "still_valid": bool(runs.get(x.run_id) and runs[x.run_id].validation and json.loads(runs[x.run_id].validation).get("passed"))}
                for x in rows]


@router.get("/experiments")
def experiments():
    """Kết quả thực nghiệm bổ sung (data/experiments/*.json, do python -m experiments.<tên> tạo)."""
    out = []
    for f in sorted((DATA_DIR / "experiments").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        out.append({k: d.get(k) for k in ("name", "title", "question", "description", "tables", "findings", "created_at", "env")})
    return out


# ===================== Pipeline =====================

STEPS = {  # bước -> vai trò tối thiểu
    "collect": "analyst", "clean": "analyst", "predict": "analyst", "trends": "analyst", "monitor": "analyst", "run": "analyst",
    "datasets": "admin", "train": "admin",
    "ensemble": "admin", "assess": "admin",  # (Nam, T-34/M-22) nạp mô hình lên GPU -> chung khóa với train
}
_procs: dict[str, subprocess.Popen] = {}
_lock = threading.Lock()


class RunIn(BaseModel):
    step: str
    task: str | None = None
    model: str | None = None
    epochs: int | None = None
    extra: str | None = None  # (Nam, T-34) "social" = ghép tập MXH vào train (--extra social)
    all: bool | None = None  # (Nam, T-34) assess --all
    dataset: Literal["train", "predict"] | None = None  # (Lâm, T-53) bộ dữ liệu cho collect/clean/predict
    sentiment_run: str | None = Field(None, max_length=64)  # (Nam, T-58) predict/run bằng mô hình khác mô hình đang dùng
    emotion_run: str | None = Field(None, max_length=64)


@router.get("/pipeline/runs")
def pipeline_runs(request: Request, page: int = Query(1, ge=1), page_size: int = Query(30, ge=1, le=100), step: str | None = None,
                  dataset: Literal["train", "predict"] | None = None):
    with SessionLocal() as s:
        q = select(PipelineRun)
        if step:
            q = q.where(PipelineRun.step.like(f"{step}%"))
        if dataset == "predict":  # (Lâm, T-53) lượt chạy ghi dataset trong info; lượt cũ không có = bộ train
            q = q.where(PipelineRun.message.like('%"dataset": "predict"%'))
        elif dataset == "train":
            q = q.where(PipelineRun.message.is_(None) | ~PipelineRun.message.like('%"dataset": "predict"%'))
        total = s.scalar(select(func.count()).select_from(q.subquery()))
        rows = s.scalars(q.order_by(PipelineRun.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
        role = _user(request).get("role")
        return {"total": total, "running": sorted(k for k, p in _procs.items() if p.poll() is None),
                "items": [{"id": r.id, "step": r.step, "status": r.status, "started_at": r.started_at, "finished_at": r.finished_at,
                           "records_in": r.records_in, "records_out": r.records_out, "triggered_by": r.triggered_by,
                           "info": redact_for_role(json.loads(r.message), role) if r.message and r.message.startswith("{") else r.message} for r in rows]}


@router.post("/pipeline/run", status_code=202)
def run_step(body: RunIn, request: Request):
    """Chạy một bước pipeline trong tiến trình riêng. Chỉ chạy các lệnh cố định của `python -m pipeline`."""
    from security.auth import role_at_least

    user = _user(request)
    if body.step not in STEPS:
        raise HTTPException(400, "Bước không hợp lệ")
    if not role_at_least(user["role"], STEPS[body.step]):
        raise HTTPException(403, "Bước này chỉ quản trị được chạy")
    args = [sys.executable, "-m", "pipeline", body.step, "--by", user["username"]]
    key = body.step
    if body.dataset and body.step in ("collect", "clean", "predict"):
        args += ["--dataset", body.dataset]
        key = f"{body.step}:{body.dataset}"  # hai bộ dữ liệu chạy song song được
    if body.step == "train":
        if body.task not in ("sentiment", "emotion") or body.model not in ("tfidf-lr", "tfidf-svm", "bilstm", "visobert", "phobert"):
            raise HTTPException(400, "Cần task (sentiment/emotion) và model (tfidf-lr/tfidf-svm/bilstm/visobert/phobert)")
        args += ["--task", body.task, "--model", body.model, "--epochs", str(max(1, min(body.epochs or 4, 10)))]
        if body.extra is not None:
            if body.extra != "social":
                raise HTTPException(400, "extra chỉ nhận 'social'")
            args += ["--extra", "social"]
        key = "train"  # một lần huấn luyện tại một thời điểm (GPU 4GB)
    elif body.step == "ensemble":
        if body.task not in ("sentiment", "emotion"):
            raise HTTPException(400, "Cần task (sentiment/emotion)")
        args += ["--task", body.task]
        key = "train"
    elif body.step == "assess":
        if body.all:
            args.append("--all")
        key = "train"
    if body.step in ("predict", "run"):  # (Nam, T-58) chọn mô hình cho lượt dự đoán; không chọn = mô hình đang dùng
        with SessionLocal() as s:
            for task, code in (("sentiment", body.sentiment_run), ("emotion", body.emotion_run)):
                if not code:
                    continue
                if s.scalars(select(ModelRun.id).where(ModelRun.run_code == code, ModelRun.task == task)).first() is None:
                    raise HTTPException(400, f"Không có mô hình {task} {code}")
                args += [f"--{task}-run", code]
    with _lock:
        p = _procs.get(key)
        if p and p.poll() is None:
            raise HTTPException(409, f"Bước {key} đang chạy")
        logs = DATA_DIR / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        log = open(logs / f"{datetime.now():%Y%m%d-%H%M%S}-{body.step}.log", "w", encoding="utf-8")  # noqa: SIM115
        _procs[key] = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                       env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    return {"started": body.step, "args": args[3:]}


# ===================== Gán nhãn (Nam, T-16) =====================
# Người gán (analyst trở lên) chỉ thấy clean_text đã che PII, không thấy nhãn của mô hình hay của người khác.
# Tạo đợt, nhập CSV, dựng tập vàng: chỉ quản trị (khai báo ở api/security_mw.py RULES).

Task = Literal["sentiment", "emotion"]


def _uid(s, request: Request) -> int:
    user = s.scalars(select(User).where(User.username == _user(request).get("username"))).first()
    if user is None:
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ")
    return user.id


def _labeling_error(e: Exception) -> HTTPException:
    if isinstance(e, PermissionError):
        return HTTPException(403, str(e))
    if isinstance(e, LookupError):
        return HTTPException(404, str(e))
    return HTTPException(400, str(e))


@router.get("/labeling/next")
def labeling_next(request: Request, task: Task):
    from pipeline.labeling import next_item
    with SessionLocal() as s:
        return next_item(s, task, _uid(s, request))


class LabelIn(BaseModel):
    label: str = Field(max_length=32)


@router.post("/labeling/items/{item_id}/label")
def labeling_submit(item_id: int, body: LabelIn, request: Request):
    from pipeline.labeling import submit
    with SessionLocal() as s:
        try:
            submit(s, item_id, _uid(s, request), body.label)
        except (ValueError, PermissionError, LookupError) as e:
            raise _labeling_error(e) from e
    return {"ok": True}


@router.get("/labeling/history")
def labeling_history(request: Request, task: Task, limit: int = Query(20, ge=1, le=100)):
    from pipeline.labeling import history
    with SessionLocal() as s:
        return history(s, task, _uid(s, request), limit)


@router.get("/labeling/stats")
def labeling_stats(task: Task):
    from pipeline.labeling import stats
    with SessionLocal() as s:
        return stats(s, task)


class BatchIn(BaseModel):
    task: Task
    mode: Literal["random", "active"]
    n: int = Field(ge=1, le=2000)
    shared: int = Field(0, ge=0, le=2000)
    annotators: list[str] = Field(default_factory=list, max_length=20)


@router.post("/labeling/batches", status_code=201)
def labeling_batch(body: BatchIn, request: Request):
    from pipeline.labeling import create_batch
    with SessionLocal() as s:
        names = sorted({a.strip().lower() for a in body.annotators if a.strip()})
        users = s.scalars(select(User).where(User.username.in_(names))).all()
        bad = sorted(set(names) - {u.username for u in users if u.is_active and u.role in ("analyst", "admin")})
        if bad:
            raise HTTPException(400, f"Người gán phải là tài khoản phân tích viên/quản trị đang hoạt động: {', '.join(bad)}")
        try:
            return create_batch(s, body.task, body.n, body.mode, min(body.shared, body.n), [u.id for u in users],
                                by=_user(request)["username"])
        except (ValueError, RuntimeError) as e:
            raise HTTPException(400, str(e)) from e


class ImportIn(BaseModel):
    task: Task
    username: str = Field(max_length=64)
    csv: str = Field(max_length=MAX_BYTES)


@router.post("/labeling/import")
def labeling_import(body: ImportIn, request: Request):
    from pipeline.labeling import import_csv
    with SessionLocal() as s:
        user = s.scalars(select(User).where(User.username == body.username.strip().lower())).first()
        if user is None or not user.is_active or user.role not in ("analyst", "admin"):
            raise HTTPException(400, "Người gán phải là tài khoản phân tích viên/quản trị đang hoạt động")
        report = import_csv(s, body.task, body.csv, user.id, by=_user(request)["username"])
    if report["errors"]:
        raise HTTPException(400, "File không hợp lệ: " + "; ".join(report["errors"]))
    return report


class GoldIn(BaseModel):
    install: bool = False


@router.post("/labeling/gold")
def labeling_gold(body: GoldIn):
    from pipeline.labeling import build_gold
    with SessionLocal() as s:
        try:
            meta = build_gold(s, install=body.install)
        except RuntimeError as e:
            raise HTTPException(400, str(e)) from e
    return {k: meta.get(k) for k in ("version", "splits", "agreement", "warnings", "installed")}

