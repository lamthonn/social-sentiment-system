"""Mô hình kết hợp (ensemble) cho bước gán nhãn tự động: trung bình xác suất của 2-3 mô hình khác họ.

Vì sao: các họ mô hình sai ở chỗ khác nhau (TF-IDF bắt từ khóa/ký tự, ViSoBERT đọc âm tiết MXH,
PhoBERT đọc từ đã tách) -> trung bình xác suất thường ổn định hơn mô hình đơn, nhất là trên câu nhiễu.

Chọn thành viên KHÔNG dùng tập test (tránh rò rỉ khi so sánh):
  1. Ứng viên: các lần huấn luyện qua cổng kiểm định, mỗi họ (tfidf / bilstm / visobert / phobert) lấy 1 lần tốt nhất.
  2. Điểm = trung bình F1-macro trên validation UIT và validation MXH (validation MXH dùng kho mẫu A, đã thấy khi
     huấn luyện với --extra social -> một mình nó quá lạc quan, nên ghép với validation UIT là dữ liệu thật).
  3. Thử mọi tổ hợp 2-3 họ, trọng số bằng nhau; giữ tổ hợp điểm validation cao nhất.
Ensemble được ghi như một lần huấn luyện (model_key="ensemble"), chấm f1_social + cổng kiểm định như mọi mô hình,
và chỉ được chọn nếu thắng theo QD-12. Chạy: python -m pipeline ensemble --task sentiment|emotion
"""
from __future__ import annotations

import itertools
import json
import logging
import time

import numpy as np
import pandas as pd
from sqlalchemy import select

from models.sentiment.predict import Predictor
from models.sentiment.train import _new_run_dir, _record, evaluate, load_split
from models.sentiment.validate import passed, social_split
from storage.database import SessionLocal
from storage.models import ModelRun

logger = logging.getLogger(__name__)
FAMILY = {"tfidf-lr": "tfidf", "tfidf-svm": "tfidf", "bilstm": "bilstm", "visobert": "visobert", "phobert": "phobert"}


def _val_sets(task: str) -> list[tuple[str, list[str], list[str]]]:
    out = [("uit", *(lambda d: (d["clean_text"].tolist(), d["label"].tolist()))(load_split(task, "validation")))]
    soc = social_split("validation")
    if soc is not None:
        soc = soc.dropna(subset=[task])  # tập MXH thật: dòng chỉ có nhãn của task kia
        out.append(("social", soc["clean_text"].tolist(), soc[task].tolist()))
    return out


def _f1_from_proba(labels: list[str], p: np.ndarray, y: list[str]) -> float:
    pred = [labels[i] for i in p.argmax(axis=1)]
    return evaluate(y, pred, sorted(set(y)))["f1_macro"]


def _combine(parts: list[tuple[list[str], np.ndarray]]) -> tuple[list[str], np.ndarray]:
    labels = sorted({lab for labs, _ in parts for lab in labs})
    total = np.zeros((parts[0][1].shape[0], len(labels)))
    for labs, p in parts:
        total[:, [labels.index(lab) for lab in labs]] += p
    return labels, total / len(parts)


def build(task: str, max_members: int = 3) -> dict:
    t0 = time.time()
    vals = _val_sets(task)
    with SessionLocal() as s:
        runs = [r for r in s.scalars(select(ModelRun).where(ModelRun.task == task, ModelRun.model_key != "ensemble")) if passed(r)]
    if len(runs) < 2:
        raise RuntimeError(f"{task}: cần ít nhất 2 lần huấn luyện qua cổng kiểm định để kết hợp")
    cache, single = {}, {}
    for r in runs:  # xác suất của từng ứng viên trên các tập validation (tính 1 lần, dùng lại cho mọi tổ hợp)
        pred = Predictor(r)
        cache[r.run_code] = {name: pred.predict_proba(x) for name, x, _ in vals}
        single[r.run_code] = float(np.mean([_f1_from_proba(*cache[r.run_code][name], y) for name, _, y in vals]))
        logger.info("[ensemble/%s] ứng viên %s: điểm validation %.4f", task, r.run_code, single[r.run_code])
        del pred
    best_per_family = {}
    for r in runs:
        fam = FAMILY.get(r.model_key, r.model_key)
        if fam not in best_per_family or single[r.run_code] > single[best_per_family[fam].run_code]:
            best_per_family[fam] = r
    fams = list(best_per_family.values())
    combos = []
    for k in range(2, min(max_members, len(fams)) + 1):
        for combo in itertools.combinations(fams, k):
            score = float(np.mean([_f1_from_proba(*_combine([cache[r.run_code][name] for r in combo]), y) for name, _, y in vals]))
            combos.append((score, combo))
    score, combo = max(combos, key=lambda c: c[0])
    best_single = max(single.items(), key=lambda kv: kv[1])
    logger.info("[ensemble/%s] chọn %s (điểm validation %.4f; mô hình đơn tốt nhất %s %.4f)", task,
                " + ".join(r.model_key for r in combo), score, best_single[0], best_single[1])

    # đánh giá trên test UIT như mọi lần huấn luyện (để có F1-macro so được với R-xx)
    test = load_split(task, "test")
    members = [Predictor(r) for r in combo]
    labels, p = _combine([m.predict_proba(test["clean_text"].tolist()) for m in members])
    del members
    metrics = evaluate(test["label"].tolist(), [labels[i] for i in p.argmax(axis=1)], sorted(test["label"].unique()))
    run_code, out = _new_run_dir(task, "ensemble")
    spec = {"members": [{"run_code": r.run_code, "model_key": r.model_key, "weight": 1.0} for r in combo],
            "selection": "tổ hợp 2-3 họ mô hình có trung bình F1-macro validation (UIT + MXH) cao nhất; trọng số bằng nhau"}
    (out / "ensemble.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    extra = "social" if any("+social" in r.dataset for r in combo) else None
    params = {"members": [r.run_code for r in combo], "weights": "bằng nhau", "val_score": round(score, 4),
              "val_score_members": {r.run_code: round(single[r.run_code], 4) for r in combo},
              "best_single_val": {"run_code": best_single[0], "score": round(best_single[1], 4)},
              "combos_tried": len(combos), "train_size": 0, "test_size": len(test)}
    name = "Kết hợp: " + " + ".join(r.model_name.split(" (")[0] for r in combo)
    return _record(task, "ensemble", run_code, out, params, metrics, time.time() - t0, extra, model_name=name)


def proba_frame(pred: Predictor, texts: list[str]) -> pd.DataFrame:
    from models.sentiment.predict import margin
    labels, p = pred.predict_proba(texts)
    return pd.DataFrame({"label": [labels[i] for i in p.argmax(axis=1)], "confidence": p.max(axis=1), "margin": margin(p)})
