"""Đổi tên các lần huấn luyện kiểu cũ (<YYYYMMDD-HHMMSS>-<task>-<mô hình>) sang kiểu mới
<task>-<mô hình>-v<phiên bản>-<YYYYMMDD-HHMM> (models/sentiment/train.py:make_run_code).

Làm cùng lúc, trong 1 giao dịch: đổi tên thư mục data/models/, model_runs.run_code/artifact_path/version,
analysis_results.model_name (để bước dự đoán không chạy lại toàn bộ), ensemble.json + params của mô hình kết hợp
(rồi niêm phong lại vì ensemble.json đổi). Lỗi giữa chừng -> trả lại tên thư mục cũ.
Chạy lại nhiều lần không sao (lần đã đổi thì bỏ qua). Mỗi máy chạy 1 lần sau khi pull:
  python -m models.sentiment.rename_runs --dry-run   # xem trước
  python -m models.sentiment.rename_runs
Bảng đổi tên ghi vào data/models/rename-map.json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime

from sqlalchemy import select, update

from models.sentiment.train import RUN_CODE_RE, make_run_code
from pipeline import MODELS_DIR, ROOT
from storage.database import SessionLocal
from storage.datasets import PREDICT, TRAIN
from storage.models import ModelRun

OLD_RE = re.compile(r"^(?P<ts>\d{8}-\d{6})-(?P<task>sentiment|emotion)-(?P<kind>.+)$")


def _pred_name(key: str, code: str) -> str:
    return f"{key}:{code}"[:64]  # giống models/sentiment/predict.py:Predictor.name


def plan(runs: list[ModelRun]) -> dict[str, tuple[str, int]]:
    """{run_code cũ: (run_code mới, phiên bản)} - phiên bản theo thứ tự thời gian trong từng (task, mô hình)."""
    used = defaultdict(set)
    for r in runs:
        m = RUN_CODE_RE.match(r.run_code)
        if m:
            used[(r.task, r.model_key)].add(int(m["version"]))
    out = {}
    for r in sorted(runs, key=lambda r: (r.created_at, r.id)):
        m = OLD_RE.match(r.run_code)
        if not m:
            continue
        v = 1
        while v in used[(r.task, r.model_key)]:
            v += 1
        used[(r.task, r.model_key)].add(v)
        out[r.run_code] = (make_run_code(r.task, r.model_key, v, datetime.strptime(m["ts"], "%Y%m%d-%H%M%S")), v)
    return out


def run(dry_run: bool = False) -> dict[str, str]:
    from security.integrity import seal

    moved: list[tuple] = []
    with SessionLocal() as s:
        runs = list(s.scalars(select(ModelRun)))
        mapping = plan(runs)
        for r in runs:  # lần chạy đã đúng kiểu mới nhưng chưa có cột version (VD tạo trước khi migrate)
            m = RUN_CODE_RE.match(r.run_code)
            if m and r.version is None and not dry_run:
                r.version = int(m["version"])
        if not mapping:
            print("Không có lần huấn luyện kiểu tên cũ - không cần đổi")
            s.commit()
            return {}
        for old, (new, v) in mapping.items():
            print(f"{old:45s} -> {new}")
        if dry_run:
            return {o: n for o, (n, _) in mapping.items()}
        try:
            for r in runs:
                if r.run_code not in mapping:
                    continue
                old, (new, v) = r.run_code, mapping[r.run_code]
                src = ROOT / r.artifact_path
                dst = src.parent / new
                if src.exists():
                    if dst.exists():
                        raise FileExistsError(f"Đã có thư mục {dst}")
                    src.rename(dst)
                    moved.append((dst, src))
                    meta_file = dst / "run.json"  # run.json không nằm trong manifest -> sửa không ảnh hưởng mã băm
                    if meta_file.exists():
                        meta = json.loads(meta_file.read_text(encoding="utf-8"))
                        meta.update(run_code=new, version=v)
                        meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                for AR in (TRAIN.AnalysisResult, PREDICT.AnalysisResult):  # T-53: kết quả dự đoán nằm ở cả hai bộ bảng
                    s.execute(update(AR).where(AR.model_name == _pred_name(r.model_key, old))
                              .values(model_name=_pred_name(r.model_key, new)))
                r.run_code, r.version = new, v
                r.artifact_path = dst.relative_to(ROOT).as_posix()
            codes = {o: n for o, (n, _) in mapping.items()}
            for r in runs:  # mô hình kết hợp tham chiếu thành viên theo run_code
                if r.model_key != "ensemble":
                    continue
                params = json.loads(r.params)
                params["members"] = [codes.get(c, c) for c in params.get("members", [])]
                params["val_score_members"] = {codes.get(c, c): v for c, v in params.get("val_score_members", {}).items()}
                if "best_single_val" in params:
                    params["best_single_val"]["run_code"] = codes.get(params["best_single_val"]["run_code"], params["best_single_val"]["run_code"])
                r.params = json.dumps(params, ensure_ascii=False)
                spec_file = ROOT / r.artifact_path / "ensemble.json"
                if spec_file.exists():
                    spec = json.loads(spec_file.read_text(encoding="utf-8"))
                    for mem in spec["members"]:
                        mem["run_code"] = codes.get(mem["run_code"], mem["run_code"])
                    spec_file.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
                    r.artifact_digest = seal(ROOT / r.artifact_path)  # nội dung đổi -> niêm phong lại
            s.commit()
        except Exception:
            s.rollback()
            for dst, src in reversed(moved):
                dst.rename(src)
            raise
    (MODELS_DIR / "rename-map.json").write_text(json.dumps(codes, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã đổi {len(codes)} lần huấn luyện; bảng đổi tên: {MODELS_DIR / 'rename-map.json'}")
    return codes


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="rename_runs")
    ap.add_argument("--dry-run", action="store_true")
    run(ap.parse_args().dry_run)
