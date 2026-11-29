"""T-34 + T-41: so sánh mọi lần huấn luyện trên CÙNG một tập MXH, đo độ lệch miền và lỗi theo loại nhiễu.

Đọc kết quả do `python -m pipeline assess` ghi vào model_runs (f1_social, validation). Chạy:
  python -m pipeline assess && python -m experiments.domain_eval
"""
from __future__ import annotations

import json

from sqlalchemy import select

from experiments import r4, save_result
from models.sentiment.validate import social_meta
from storage.database import SessionLocal
from storage.models import ModelRun

TASK_TITLE = {"sentiment": "Quan điểm 3 lớp", "emotion": "Cảm xúc 7 nhãn"}
NOISE_TITLE = {"clean": "Không nhiễu", "teencode": "Teencode (có trong từ điển)", "teencode_hard": "Teencode ngoài từ điển",
               "no_diacritics": "Không dấu", "emoji": "Có emoji", "repeat": "Kéo dài ký tự", "caps": "Viết hoa",
               "mention": "@mention", "pii": "Có SĐT/email", "sarcasm": "Mỉa mai", "label_noise": "Nhãn nhiễu (gán sai)"}


def run() -> None:
    meta = social_meta()
    with SessionLocal() as s:
        runs = s.scalars(select(ModelRun).order_by(ModelRun.task, ModelRun.id)).all()
        rows, noise_rows, gate_rows, findings = [], [], [], []
        best = {}
        for r in runs:
            v = json.loads(r.validation) if r.validation else {}
            soc = v.get("social") or {}
            extra = json.loads(r.params).get("extra_data") or ""
            rows.append([TASK_TITLE[r.task], r.model_name, "UIT + MXH" if extra else "UIT", r4(r.f1_macro),
                         r4(r.f1_social) if r.f1_social is not None else None,
                         r4(r.f1_macro - r.f1_social) if r.f1_social is not None else None,
                         r4(soc["majority_f1"]) if soc else None,
                         "Đạt" if v.get("passed") else "Không đạt", "✔" if r.selected else ""])
            checks = v.get("checks", {})
            gate_rows.append([TASK_TITLE[r.task], r.run_code, *("✔" if checks.get(k, {}).get("ok") else "✘" if k in checks else "-"
                                                               for k in ("integrity", "beats_majority", "no_dead_class",
                                                                         "social_beats_majority", "invariance")),
                              (checks.get("invariance") or {}).get("rate")])
            if r.selected and soc:
                best[r.task] = r
                for tag, d in sorted(soc["per_noise"].items(), key=lambda kv: kv[0] != "clean"):
                    noise_rows.append([TASK_TITLE[r.task], r.model_name, NOISE_TITLE.get(tag, tag), d["n"], r4(d["accuracy"])])
        for task in ("sentiment", "emotion"):
            scored = [r for r in runs if r.task == task and r.f1_social is not None]
            if not scored:
                continue
            uit = [r for r in scored if not json.loads(r.params).get("extra_data")]
            mixed = [r for r in scored if json.loads(r.params).get("extra_data")]
            if uit:
                top_in = max(uit, key=lambda r: r.f1_macro)
                top_soc = max(uit, key=lambda r: r.f1_social)
                findings.append(f"{TASK_TITLE[task]}: chỉ học trên UIT, F1 trong miền cao nhất là {top_in.model_name} "
                                f"({top_in.f1_macro:.3f}) nhưng trên MXH chỉ còn {top_in.f1_social:.3f}; "
                                f"tốt nhất trên MXH là {top_soc.model_name} ({top_soc.f1_social:.3f}).")
            if uit and mixed:
                a, b = max(uit, key=lambda r: r.f1_social), max(mixed, key=lambda r: r.f1_social)
                findings.append(f"{TASK_TITLE[task]}: ghép thêm dữ liệu MXH khi huấn luyện nâng F1 trên MXH từ {a.f1_social:.3f} "
                                f"lên {b.f1_social:.3f} ({b.model_name}); F1 trên test UIT {a.f1_macro:.3f} -> {b.f1_macro:.3f}.")
            if task in best:
                pn = json.loads(best[task].validation)["social"]["per_noise"]
                worst = sorted(((k, d) for k, d in pn.items() if k not in ("clean", "label_noise") and d["n"] >= 20),
                               key=lambda kv: kv[1]["accuracy"])[:2]
                if worst and "clean" in pn:
                    findings.append(f"{TASK_TITLE[task]} - mô hình được chọn ({best[task].model_name}): accuracy câu không nhiễu "
                                    f"{pn['clean']['accuracy']:.3f}; yếu nhất ở " +
                                    ", ".join(f"{NOISE_TITLE.get(k, k)} ({d['accuracy']:.3f}, n={d['n']})" for k, d in worst) + ".")
        failed = [g for g in gate_rows if "✘" in g]
        findings.append(f"Cổng kiểm định: {len(gate_rows) - len(failed)}/{len(gate_rows)} lần huấn luyện đạt" +
                        (f"; không đạt: {', '.join(g[1] for g in failed)}" if failed else "") + ".")
        if meta.get("synthetic"):
            findings.append("LƯU Ý: tập MXH là dữ liệu GIẢ LẬP (pipeline/simulate.py) - số liệu chỉ kiểm chứng cơ chế đánh giá/chọn mô hình, "
                            "không phải độ chính xác thật; thay bằng nhãn thật (T-16) rồi chạy lại.")
    save_result(
        "domain_eval",
        "So sánh mô hình trên miền MXH (lệch miền, thích nghi miền, lỗi theo nhiễu)",
        "CH1: mô hình nào phù hợp nhất để phân loại cảm xúc bình luận MXH tiếng Việt, khi dữ liệu huấn luyện có nhãn lại từ miền khác?",
        f"Mọi lần huấn luyện được chấm trên cùng tập MXH ({meta.get('title', 'data/datasets/social')}, phiên bản {meta.get('version')}, "
        f"{(meta.get('splits') or {}).get('test', {}).get('rows', '?')} câu; mẫu câu của tập test không có trong train). "
        "Mô hình được chọn tự động = F1-macro trên tập MXH cao nhất trong số các lần qua cổng kiểm định (QD-12).",
        [
            {"title": "F1-macro trong miền (test UIT) và trên tập MXH chung",
             "columns": ["Bài toán", "Mô hình", "Dữ liệu huấn luyện", "F1 test UIT", "F1 MXH", "Chênh lệch", "F1 đoán lớp đông nhất (MXH)",
                         "Cổng kiểm định", "Đang chọn"], "rows": rows},
            {"title": "Cổng kiểm định trước khi chọn (T-29)",
             "columns": ["Bài toán", "Lần huấn luyện", "Toàn vẹn artifact", "Hơn đoán lớp đông nhất", "Không bỏ lớp",
                         "Hơn đoán lớp đông nhất (MXH)", "Bất biến với PII/URL", "Tỉ lệ giữ nguyên"], "rows": gate_rows},
            {"title": "Accuracy theo loại nhiễu - mô hình đang được chọn (T-41)",
             "columns": ["Bài toán", "Mô hình", "Loại nhiễu", "Số câu", "Accuracy"], "rows": noise_rows},
        ],
        findings,
        extra={"social_dataset": {k: meta.get(k) for k in ("version", "synthetic", "seed", "template_split")}},
    )


if __name__ == "__main__":
    run()
