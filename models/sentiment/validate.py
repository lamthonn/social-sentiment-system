"""Đánh giá chung trên miền MXH + cổng kiểm định trước khi một mô hình được chọn (T-34, T-29, QD-12).

Vấn đề: mỗi lần huấn luyện có F1 trên tập test của chính nó (UIT-VSFC hoặc UIT-VSMEC), còn hệ thống
chạy trên bình luận MXH. So F1 giữa các tập test khác nhau, hoặc chọn mô hình theo F1 ngoài miền dùng,
là không công bằng. Vì vậy mọi lần huấn luyện được chấm thêm trên CÙNG một tập MXH có nhãn
(data/datasets/social/test.parquet) -> model_runs.f1_social, và chỉ mô hình qua cổng kiểm định mới được chọn.

Cổng kiểm định (mọi điều kiện phải đạt):
  integrity     - artifact khớp mã băm lưu trong CSDL (security/integrity.py)
  beats_majority- F1-macro trên test của chính nó cao hơn mô hình "đoán lớp đông nhất" ít nhất 0,05
  no_dead_class - không lớp nào có F1 < 0,10 trên test của chính nó (mô hình không bỏ hẳn một nhãn)
  social_beats_majority - trên tập MXH cũng phải hơn mô hình đoán lớp đông nhất
  invariance    - thêm SĐT/email/URL/@mention vào bình luận thì ≥ 90% dự đoán giữ nguyên
                  (thông tin cá nhân đã bị che không được làm đổi nhãn; chặn mô hình học "lối tắt")
Chạy lại cho mọi lần huấn luyện: python -m pipeline assess --all
"""
from __future__ import annotations

import json
import logging
import random

import pandas as pd

from models.sentiment.train import evaluate
from pipeline import DATASETS_DIR
from preprocessing.text import clean_text

logger = logging.getLogger(__name__)
SOCIAL_DIR = DATASETS_DIR / "social"
LABEL_COL = {"sentiment": "sentiment", "emotion": "emotion"}
MIN_MARGIN, MIN_CLASS_F1, MIN_INVARIANCE = 0.05, 0.10, 0.90


def social_split(split: str = "test") -> pd.DataFrame | None:
    path = SOCIAL_DIR / f"{split}.parquet"
    return pd.read_parquet(path) if path.exists() else None


def social_meta() -> dict:
    path = SOCIAL_DIR / "meta.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def majority_f1(labels: list[str], all_labels: list[str]) -> float:
    """F1-macro của mô hình luôn đoán lớp đông nhất."""
    if not labels:
        return 0.0
    top = max(set(labels), key=labels.count)
    return evaluate(labels, [top] * len(labels), all_labels)["f1_macro"]


def _perturb(text: str, rng: random.Random) -> str:
    # chỉ chèn đúng phần định danh/đường dẫn (không kèm từ mang nghĩa như "gọi", "xem thêm")
    extra = rng.choice([" 0987654321", " abc.xyz@gmail.com", " https://example.com/a?b=1", " 0912 345 678"])
    return (rng.choice(["@ai_do ", "@nguoi.dung ", ""]) + text + extra).strip()


def social_eval(pred, task: str) -> dict | None:
    df = social_split("test")
    if df is None:
        return None
    col = LABEL_COL[task]
    df = df.dropna(subset=[col]).reset_index(drop=True)  # tập MXH thật: dòng chỉ có nhãn của task kia
    if df.empty:
        return None
    y = df[col].tolist()
    labels = sorted(set(y))
    out = pred.predict(df["clean_text"].tolist())
    yhat = [lab for lab, _ in out]
    m = evaluate(y, yhat, labels)
    # phân tích lỗi theo loại nhiễu (T-41): accuracy trên từng nhóm bình luận có nhiễu đó
    per_noise = {}
    tags = df["noise"].str.split(",")
    for tag in sorted({t for ts in tags for t in ts}):
        idx = [i for i, ts in enumerate(tags) if tag in ts]
        per_noise[tag] = {"n": len(idx), "accuracy": round(sum(y[i] == yhat[i] for i in idx) / len(idx), 4)}
    return {"accuracy": m["accuracy"], "f1_macro": m["f1_macro"], "per_class": m["per_class"], "confusion": m["confusion"],
            "majority_f1": majority_f1(y, labels), "per_noise": per_noise, "n": len(df),
            "dataset_version": social_meta().get("version"), "synthetic": social_meta().get("synthetic", False)}


def invariance(pred, task: str, n: int = 300, seed: int = 7) -> float | None:
    df = social_split("test")
    if df is None:
        return None
    rng = random.Random(seed)
    raw = df["text"].sample(min(n, len(df)), random_state=seed).tolist()
    a = [lab for lab, _ in pred.predict([clean_text(t).text for t in raw])]
    b = [lab for lab, _ in pred.predict([clean_text(_perturb(t, rng)).text for t in raw])]
    return round(sum(x == y for x, y in zip(a, b)) / len(a), 4)


def assess(run, session=None) -> dict:
    """Chấm một lần huấn luyện (ModelRun) và ghi f1_social + validation vào bản ghi. Không commit."""
    from models.sentiment.predict import Predictor
    from security.integrity import ArtifactTampered

    checks: dict[str, dict] = {}
    try:
        pred = Predictor(run)
        checks["integrity"] = {"ok": True}
    except (ArtifactTampered, FileNotFoundError) as e:
        checks["integrity"] = {"ok": False, "detail": str(e)}
        run.validation = json.dumps({"passed": False, "checks": checks}, ensure_ascii=False)
        return {"passed": False, "checks": checks}

    per_class = json.loads(run.per_class)
    support = {lab: v["support"] for lab, v in per_class.items()}
    total = sum(support.values()) or 1
    p = max(support.values()) / total
    base = (2 * p / (1 + p)) / len(support)  # F1-macro của "đoán lớp đông nhất" trên test của chính nó
    checks["beats_majority"] = {"ok": run.f1_macro >= base + MIN_MARGIN, "f1_macro": round(run.f1_macro, 4), "majority": round(base, 4)}
    worst = min(per_class.items(), key=lambda kv: kv[1]["f1"])
    checks["no_dead_class"] = {"ok": worst[1]["f1"] >= MIN_CLASS_F1, "worst_class": worst[0], "f1": round(worst[1]["f1"], 4)}

    social = social_eval(pred, run.task)
    if social:
        run.f1_social = social["f1_macro"]
        checks["social_beats_majority"] = {"ok": social["f1_macro"] >= social["majority_f1"] + MIN_MARGIN,
                                           "f1_social": round(social["f1_macro"], 4), "majority": round(social["majority_f1"], 4)}
        inv = invariance(pred, run.task)
        checks["invariance"] = {"ok": inv >= MIN_INVARIANCE, "rate": inv, "min": MIN_INVARIANCE}
    passed = all(c["ok"] for c in checks.values())
    result = {"passed": passed, "checks": checks, "social": social}
    run.validation = json.dumps(result, ensure_ascii=False)
    logger.info("[assess] %s: %s, f1_social=%s", run.run_code, "ĐẠT" if passed else "KHÔNG ĐẠT",
                round(run.f1_social, 4) if run.f1_social is not None else None)
    return result


def passed(run) -> bool:
    return bool(run.validation and json.loads(run.validation).get("passed"))
