"""T-16 + T-34: gán nhãn tối ưu hơn - (1) kết hợp mô hình, (2) ngưỡng tin cậy cho nhãn tự động, (3) gán nhãn chủ động.

1. So mô hình kết hợp (ensemble) với mô hình đơn tốt nhất trên tập MXH chung.
2. Ngưỡng tin cậy: chỉ nhận nhãn tự động khi độ tin cậy ≥ τ, còn lại chuyển người gán. Đo độ phủ và
   accuracy phần được nhận theo từng τ (mô hình đang được chọn).
3. Mô phỏng gán nhãn chủ động: bắt đầu từ mô hình chỉ học UIT, mỗi vòng "thuê người" gán thêm 200 câu MXH
   (kho train MXH làm kho chưa nhãn), huấn luyện lại TF-IDF + SVM, đo F1 trên test MXH.
   So 2 cách chọn câu: ngẫu nhiên (trung bình 3 seed) và phân vân nhất (biên độ nhỏ nhất).
Chạy: python -m experiments.labeling_eval
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sqlalchemy import select

from experiments import r4, save_result
from models.sentiment.predict import Predictor, margin
from models.sentiment.train import _baseline_pipeline, _features, evaluate, load_split
from models.sentiment.validate import social_meta, social_split
from storage.database import SessionLocal
from storage.models import ModelRun

TASK_TITLE = {"sentiment": "Quan điểm 3 lớp", "emotion": "Cảm xúc 7 nhãn"}
THRESHOLDS = (0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
BATCH, ROUNDS, SEEDS = 200, 5, (0, 1, 2)


def _ensemble_vs_single(s) -> tuple[list, list[str]]:
    rows, findings = [], []
    for task in ("sentiment", "emotion"):
        runs = [r for r in s.scalars(select(ModelRun).where(ModelRun.task == task)) if r.f1_social is not None]
        ens = [r for r in runs if r.model_key == "ensemble"]
        single = [r for r in runs if r.model_key != "ensemble" and r.validation and json.loads(r.validation).get("passed")]
        if not ens or not single:
            continue
        e = max(ens, key=lambda r: r.id)
        b = max(single, key=lambda r: r.f1_social)
        for r, kind in ((b, "Mô hình đơn tốt nhất"), (e, "Kết hợp")):
            rows.append([TASK_TITLE[task], kind, r.model_name, r4(r.f1_macro), r4(r.f1_social), "✔" if r.selected else ""])
        d = e.f1_social - b.f1_social
        findings.append(f"{TASK_TITLE[task]}: kết hợp ({e.model_name}) F1 MXH {e.f1_social:.3f} so với mô hình đơn tốt nhất "
                        f"{b.model_name} {b.f1_social:.3f} ({'+' if d >= 0 else ''}{d:.3f}); F1 test UIT {e.f1_macro:.3f} vs {b.f1_macro:.3f}.")
    return rows, findings


def _thresholds(s) -> tuple[list, list[str]]:
    rows, findings = [], []
    test = social_split("test")
    for task in ("sentiment", "emotion"):
        run = s.scalars(select(ModelRun).where(ModelRun.task == task, ModelRun.selected.is_(True))).first()
        if run is None or test is None:
            continue
        labels, p = Predictor(run).predict_proba(test["clean_text"].tolist())
        conf = p.max(axis=1)
        pred = np.array([labels[i] for i in p.argmax(axis=1)])
        y = test[task].to_numpy()
        best = None
        for t in THRESHOLDS:
            keep = conf >= t
            acc = float((pred[keep] == y[keep]).mean()) if keep.any() else None
            rows.append([TASK_TITLE[task], run.model_name, t, r4(keep.mean()), r4(acc) if acc is not None else None,
                         int((~keep).sum())])
            if acc is not None and acc >= 0.95 and best is None:
                best = (t, keep.mean(), acc)
        if best:
            findings.append(f"{TASK_TITLE[task]}: với ngưỡng tin cậy {best[0]} hệ thống tự gán {best[1]:.0%} bình luận với accuracy "
                            f"{best[2]:.3f}; {1 - best[1]:.0%} còn lại (phân vân) chuyển người gán.")
        else:
            findings.append(f"{TASK_TITLE[task]}: không ngưỡng nào đạt accuracy ≥ 0,95 trên phần tự gán.")
    return rows, findings


def _active_learning() -> tuple[list, list[str]]:
    rows, findings = [], []
    pool_all, test = social_split("train"), social_split("test")
    if pool_all is None:
        return rows, ["Chưa có tập MXH."]
    for task in ("sentiment", "emotion"):
        uit = load_split(task, "train")
        base_x, base_y = uit["clean_text"].tolist(), uit["label"].tolist()
        pool_x, pool_y = pool_all["clean_text"].tolist(), pool_all[task].tolist()
        tx, ty = _features(test["clean_text"]), test[task].tolist()
        labels = sorted(set(ty))

        def fit_eval(idx):
            m = _baseline_pipeline("tfidf-svm", 0.5).fit(_features(base_x + [pool_x[i] for i in idx]), base_y + [pool_y[i] for i in idx])
            return m, evaluate(ty, m.predict(tx).tolist(), labels)["f1_macro"]

        curves = {"Phân vân nhất": [], "Ngẫu nhiên": []}
        chosen: list[int] = []
        model, f1 = fit_eval(chosen)
        curves["Phân vân nhất"].append(f1)
        for _ in range(ROUNDS):
            taken = set(chosen)
            rest = [i for i in range(len(pool_x)) if i not in taken]
            d = model.decision_function(_features([pool_x[i] for i in rest]))
            e = np.exp(d - d.max(axis=1, keepdims=True))
            mg = margin(e / e.sum(axis=1, keepdims=True))
            chosen += [rest[i] for i in np.argsort(mg)[:BATCH]]
            model, f1 = fit_eval(chosen)
            curves["Phân vân nhất"].append(f1)
        rand = np.zeros(ROUNDS + 1)
        for seed in SEEDS:
            order = np.random.default_rng(seed).permutation(len(pool_x)).tolist()
            for k in range(ROUNDS + 1):
                rand[k] += fit_eval(order[:k * BATCH])[1] / len(SEEDS)
        curves["Ngẫu nhiên"] = rand.tolist()
        for k in range(ROUNDS + 1):
            rows.append([TASK_TITLE[task], k * BATCH, r4(curves["Ngẫu nhiên"][k]), r4(curves["Phân vân nhất"][k]),
                         r4(curves["Phân vân nhất"][k] - curves["Ngẫu nhiên"][k])])
        target = curves["Ngẫu nhiên"][-1]
        need = next((k * BATCH for k, v in enumerate(curves["Phân vân nhất"]) if v >= target), None)
        findings.append(f"{TASK_TITLE[task]}: sau {ROUNDS * BATCH} nhãn, chọn ngẫu nhiên đạt F1 MXH {target:.3f}; "
                        + (f"chọn câu phân vân nhất đạt mức đó chỉ với {need} nhãn (tiết kiệm {1 - need / (ROUNDS * BATCH):.0%} công gán)."
                           if need is not None else f"chọn câu phân vân nhất đạt {curves['Phân vân nhất'][-1]:.3f}."))
    return rows, findings


def run() -> None:
    with SessionLocal() as s:
        ens_rows, f1 = _ensemble_vs_single(s)
        th_rows, f2 = _thresholds(s)
    al_rows, f3 = _active_learning()
    findings = f1 + f2 + f3
    if social_meta().get("synthetic"):
        findings.append("LƯU Ý: tập MXH là dữ liệu GIẢ LẬP; tỉ lệ tiết kiệm và ngưỡng tin cậy phải đo lại khi có nhãn thật (T-16).")
    save_result(
        "labeling_eval",
        "Gán nhãn tối ưu hơn: kết hợp mô hình, ngưỡng tin cậy, gán nhãn chủ động",
        "Làm sao gán nhãn bình luận MXH chính xác hơn và tốn ít công người gán hơn?",
        "Ensemble = trung bình xác suất 2-3 họ mô hình chọn trên validation (models/sentiment/ensemble.py). Ngưỡng tin cậy đo trên test MXH. "
        f"Gán nhãn chủ động: TF-IDF + SVM, kho chưa nhãn = train MXH, mỗi vòng {BATCH} nhãn, {ROUNDS} vòng; ngẫu nhiên lấy trung bình {len(SEEDS)} seed.",
        [
            {"title": "Kết hợp mô hình so với mô hình đơn tốt nhất",
             "columns": ["Bài toán", "Loại", "Mô hình", "F1 test UIT", "F1 MXH", "Đang chọn"], "rows": ens_rows},
            {"title": "Ngưỡng tin cậy cho nhãn tự động (mô hình đang chọn)",
             "columns": ["Bài toán", "Mô hình", "Ngưỡng", "Tỉ lệ tự gán", "Accuracy phần tự gán", "Số câu chuyển người gán"], "rows": th_rows},
            {"title": "Gán nhãn chủ động: F1 MXH theo số nhãn người gán thêm",
             "columns": ["Bài toán", "Số nhãn MXH đã gán", "Ngẫu nhiên", "Phân vân nhất", "Chênh lệch"], "rows": al_rows},
        ],
        findings,
    )


if __name__ == "__main__":
    run()
