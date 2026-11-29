"""T-16: hàng đợi gán nhãn chủ động (active learning) - người gán nhãn làm trước những bình luận mô hình phân vân nhất.

Gán nhãn ngẫu nhiên tốn công vào câu mô hình đã chắc chắn. Xếp theo biên độ (xác suất nhãn cao nhất - nhãn nhì,
nhỏ = phân vân) thì mỗi nhãn người gán mang nhiều thông tin hơn; experiments/labeling_eval.py đo mức tiết kiệm.

Bảo mật: file chỉ có clean_text (đã che SĐT/email/@mention) và raw_post_id, không có nội dung gốc hay author_hash.
Ghi vào data/datasets/labeling/ (git-ignore) - không commit dữ liệu thu thập.
Chạy: python -m pipeline label-queue --task sentiment --n 200
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime

import pandas as pd
from sqlalchemy import select

from pipeline import DATASETS_DIR
from storage.database import SessionLocal
from storage.models import CleanPost, RawPost

LABEL_DIR = DATASETS_DIR / "labeling"
MAX_CATEGORY_SHARE = 0.4  # một chủ đề không chiếm quá 40% hàng đợi (tránh lệch chủ đề)


def _already_labeled(task: str) -> set[int]:
    done = set()
    for f in LABEL_DIR.glob(f"labeled-{task}*.csv"):
        df = pd.read_csv(f)
        done |= set(df.loc[df["label"].notna(), "raw_post_id"].astype(int))
    return done


def export_queue(task: str, n: int = 200) -> tuple[str, dict]:
    from models.sentiment.predict import load_selected, margin

    pred = load_selected(task)
    if pred is None:
        raise RuntimeError(f"Chưa có mô hình được chọn cho {task}")
    with SessionLocal() as s:
        rows = s.execute(select(CleanPost.raw_post_id, RawPost.category, CleanPost.clean_text)
                         .join(RawPost, RawPost.id == CleanPost.raw_post_id)
                         .where(CleanPost.lang == "vi", CleanPost.is_spam.is_(False), CleanPost.is_duplicate.is_(False))).all()
    done = _already_labeled(task)
    df = pd.DataFrame(rows, columns=["raw_post_id", "category", "clean_text"])
    df = df[~df["raw_post_id"].isin(done)].drop_duplicates("clean_text")
    if df.empty:
        raise RuntimeError("Không còn bình luận hợp lệ chưa gán nhãn")
    labels, p = pred.predict_proba(df["clean_text"].tolist())
    df["model_label"] = [labels[i] for i in p.argmax(axis=1)]
    df["confidence"] = p.max(axis=1).round(4)
    df["margin"] = margin(p).round(4)
    df = df.sort_values("margin")
    cap, taken, picked = max(1, int(n * MAX_CATEGORY_SHARE)), Counter(), []
    for row in df.itertuples():
        if taken[row.category] < cap:
            picked.append(row.Index)
            taken[row.category] += 1
        if len(picked) >= n:
            break
    out = df.loc[picked, ["raw_post_id", "category", "clean_text", "model_label", "confidence", "margin"]].copy()
    out["label"] = ""  # người gán điền nhãn vào đây (dùng đúng tên nhãn tiếng Việt của task)
    LABEL_DIR.mkdir(parents=True, exist_ok=True)
    path = LABEL_DIR / f"queue-{task}-{datetime.now():%Y%m%d-%H%M}.csv"
    out.to_csv(path, index=False, encoding="utf-8-sig")  # utf-8-sig: Excel mở đúng tiếng Việt
    info = {"task": task, "model": pred.run_code, "candidates": len(df), "exported": len(out), "already_labeled": len(done),
            "median_margin_queue": float(out["margin"].median()), "median_margin_all": float(df["margin"].median()),
            "by_category": dict(taken)}
    return str(path), info
