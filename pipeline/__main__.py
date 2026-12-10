"""CLI pipeline.

  python -m pipeline datasets                       # PL-03: tải + làm sạch UIT-VSFC, UIT-VSMEC
  python -m pipeline train --task sentiment --model tfidf-lr   # PL-05/06 (model: tfidf-lr | tfidf-svm | bilstm | visobert | phobert)
  python -m pipeline collect | clean | predict | trends | monitor
  python -m pipeline run                            # collect -> clean -> predict -> trends -> monitor
  python -m pipeline select --task sentiment --run-code <mã lần huấn luyện>   # chọn tay (phải qua cổng kiểm định, hoặc --force)
  python -m pipeline select --task sentiment --auto                         # bỏ chọn tay, quay lại chọn tự động (QD-12)
  python -m pipeline simulate [--seed 42] [--days 21] | simulate --purge | simulate --move   # dữ liệu MXH GIẢ LẬP (--move: chuyển bản cũ sang bộ dự đoán, T-53)
  python -m pipeline ensemble --task sentiment      # mô hình kết hợp 2-3 họ (models/sentiment/ensemble.py)
  python -m pipeline label-queue --task sentiment --n 200   # T-16: xuất bình luận mô hình phân vân nhất để người gán trước
  python -m pipeline label-import --task sentiment --file data/datasets/labeling/x.csv --user nam   # T-16: nhập nhãn gán ngoài
  python -m pipeline gold [--install]                   # T-16: dựng tập MXH thật từ nhãn thống nhất (--install: thay tập giả lập)
  python -m pipeline assess [--all]                 # chấm f1_social + cổng kiểm định cho các lần huấn luyện, rồi chọn lại
"""
from __future__ import annotations

import argparse
import json
import logging
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def main() -> None:
    ap = argparse.ArgumentParser(prog="pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("collect", "clean", "predict", "trends", "monitor", "run"):
        p = sub.add_parser(name)
        p.add_argument("--by", default="cli", help="người/tiến trình kích hoạt (ghi vào pipeline_runs)")
        if name in ("collect", "clean", "predict"):  # T-53: hai bộ dữ liệu; mặc định như trước T-53 (collect/clean = train)
            p.add_argument("--dataset", choices=("train", "predict"), default="predict" if name == "predict" else "train",
                           help="bộ dữ liệu: train (menu 1) hoặc predict (menu 2)")
        if name in ("predict", "run"):  # (Nam, T-58) chạy dự đoán bằng mô hình khác mô hình đang dùng
            p.add_argument("--sentiment-run", help="run_code mô hình quan điểm (mặc định: mô hình đang dùng)")
            p.add_argument("--emotion-run", help="run_code mô hình cảm xúc (mặc định: mô hình đang dùng)")
    p = sub.add_parser("datasets")
    p.add_argument("--by", default="cli")
    p = sub.add_parser("train")
    p.add_argument("--task", choices=["sentiment", "emotion"], required=True)
    p.add_argument("--model", choices=["tfidf-lr", "tfidf-svm", "bilstm", "visobert", "phobert"], required=True)
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--extra", choices=["social"], help="ghép thêm tập MXH vào train/validation (thích nghi miền)")
    p.add_argument("--by", default="cli")
    p = sub.add_parser("select")
    p.add_argument("--task", choices=["sentiment", "emotion"], required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--run-code")
    g.add_argument("--auto", action="store_true")
    p.add_argument("--force", action="store_true", help="chọn cả khi lần huấn luyện không qua cổng kiểm định")
    p = sub.add_parser("simulate")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--days", type=int, default=21)
    p.add_argument("--purge", action="store_true", help="chỉ xóa dữ liệu giả lập khỏi CSDL")
    p.add_argument("--move", action="store_true", help="T-53: chuyển luồng giả lập cũ từ bộ train sang bộ dự đoán (không sinh lại)")
    p.add_argument("--by", default="cli")
    p = sub.add_parser("ensemble")
    p.add_argument("--task", choices=["sentiment", "emotion"], required=True)
    p.add_argument("--by", default="cli")
    p = sub.add_parser("label-queue")
    p.add_argument("--task", choices=["sentiment", "emotion"], required=True)
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--by", default="cli")
    p = sub.add_parser("label-import")
    p.add_argument("--task", choices=["sentiment", "emotion"], required=True)
    p.add_argument("--file", required=True, help="CSV có cột raw_post_id, label (thêm clean_text thì được đối chiếu với CSDL)")
    p.add_argument("--user", required=True, help="tên đăng nhập của người đã gán nhãn trong file")
    p.add_argument("--by", default="cli")
    p = sub.add_parser("gold")
    p.add_argument("--install", action="store_true", help="thay data/datasets/social/ (tập chấm và chọn mô hình) bằng tập vàng, có sao lưu")
    p.add_argument("--by", default="cli")
    p = sub.add_parser("assess")
    p.add_argument("--all", action="store_true", help="chấm lại cả lần đã chấm (VD sau khi thay tập MXH)")
    p.add_argument("--by", default="cli")
    args = ap.parse_args()

    from pipeline import steps
    from pipeline.runlog import pipeline_run

    if args.cmd == "datasets":
        from pipeline.datasets import SOURCES, prepare
        with pipeline_run("datasets", args.by) as run:
            for name in SOURCES:
                meta = prepare(name)
                run.records_out += sum(v["rows"] for v in meta["splits"].values())
                run.info[name] = {"version": meta["version"], "splits": {k: v["rows"] for k, v in meta["splits"].items()}}
                print(json.dumps(meta, ensure_ascii=False, indent=2))
    elif args.cmd == "train":
        from models.sentiment import train as tr
        with pipeline_run(f"train:{args.task}", args.by) as run:
            if args.model.startswith("tfidf"):
                meta = tr.train_baseline(args.task, args.model, extra=args.extra)
            elif args.model == "bilstm":
                meta = tr.train_bilstm(args.task, extra=args.extra)
            else:
                meta = tr.train_transformer(args.task, args.model, epochs=args.epochs, batch_size=args.batch_size, extra=args.extra)
            run.records_in = meta["params"].get("train_size", 0)
            run.info = {k: meta.get(k) for k in ("run_code", "model_name", "dataset", "accuracy", "f1_macro", "f1_social",
                                                 "validation_passed", "train_seconds")}
    elif args.cmd == "select":
        from sqlalchemy import select as sql_select

        from models.sentiment.train import select_best, select_run
        from models.sentiment.validate import passed
        from storage.database import SessionLocal
        from storage.models import ModelRun
        with SessionLocal() as s:
            if args.auto:
                print(f"Chọn tự động cho {args.task}: {select_best(args.task, s)}")
                return
            row = s.scalars(sql_select(ModelRun).where(ModelRun.run_code == args.run_code, ModelRun.task == args.task)).first()
            if not row:
                sys.exit(f"Không thấy lần huấn luyện {args.run_code} cho task {args.task}")
            if not passed(row) and not args.force:
                sys.exit(f"{args.run_code} chưa qua cổng kiểm định (python -m pipeline assess) - thêm --force nếu vẫn muốn chọn")
            select_run(row.id, s, by="cli")
        print(f"Đã chọn {args.run_code} cho {args.task}")
    elif args.cmd == "simulate":
        from pipeline import simulate
        with pipeline_run("simulate", args.by) as run:
            if args.purge:
                run.records_out = simulate.purge()
                print(f"Đã xóa {run.records_out} bài giả lập")
                return
            if args.move:
                run.records_out = simulate.move_to_predict()
                run.info["moved_to"] = "predict"
                print(f"Đã chuyển {run.records_out} bài giả lập sang bộ dự đoán - chạy tiếp: clean --dataset predict, predict, trends")
                return
            meta = simulate.run(seed=args.seed, days=args.days)
            run.records_out = meta["stream"]["posts"]
            run.info = {"version": meta["version"], "stream": meta["stream"], "splits": {k: v["rows"] for k, v in meta["splits"].items()},
                        "planted_trends": meta["planted_trends"]}
            print(json.dumps({k: meta[k] for k in ("version", "stream", "planted_trends", "validation")}, ensure_ascii=False, indent=1))
    elif args.cmd == "ensemble":
        from models.sentiment.ensemble import build
        with pipeline_run(f"train:{args.task}", args.by) as run:
            meta = build(args.task)
            run.info = {k: meta.get(k) for k in ("run_code", "model_name", "dataset", "accuracy", "f1_macro", "f1_social", "validation_passed")}
            print(json.dumps(run.info, ensure_ascii=False, indent=1))
    elif args.cmd == "label-queue":
        from pipeline.labeling import export_queue
        with pipeline_run("label-queue", args.by) as run:
            path, info = export_queue(args.task, args.n)
            run.records_out = info["exported"]
            run.info = info
            print(f"Đã ghi {path}: {json.dumps(info, ensure_ascii=False)}")
    elif args.cmd == "label-import":
        from pathlib import Path

        from sqlalchemy import select as sql_select

        from pipeline.labeling import import_csv
        from storage.database import SessionLocal
        from storage.models import User
        with pipeline_run("label-import", args.by) as run, SessionLocal() as s:
            user = s.scalars(sql_select(User).where(User.username == args.user.strip().lower())).first()
            if user is None:
                raise SystemExit(f"Không có tài khoản {args.user}")
            report = import_csv(s, args.task, Path(args.file).read_text(encoding="utf-8-sig"), user.id, by=args.by)
            run.records_in, run.records_out, run.info = report["rows"], report["accepted"], report
            print(json.dumps(report, ensure_ascii=False, indent=1))
            if report["errors"]:
                raise SystemExit("File không hợp lệ, không nhập dòng nào")
    elif args.cmd == "gold":
        from pipeline.labeling import build_gold
        from storage.database import SessionLocal
        with pipeline_run("gold", args.by) as run, SessionLocal() as s:
            meta = build_gold(s, install=args.install)
            run.records_out = sum(v["rows"] for v in meta["splits"].values())
            run.info = {k: meta.get(k) for k in ("version", "splits", "warnings", "installed")}
            print(json.dumps({k: meta.get(k) for k in ("version", "splits", "agreement", "warnings", "installed")}, ensure_ascii=False, indent=1))
    elif args.cmd == "assess":
        from sqlalchemy import select as sql_select

        from models.sentiment.train import select_best
        from models.sentiment.validate import assess
        from storage.database import SessionLocal
        from storage.models import ModelRun
        with pipeline_run("assess", args.by) as run, SessionLocal() as s:
            for row in s.scalars(sql_select(ModelRun).order_by(ModelRun.id)).all():
                if row.validation and not args.all:
                    continue
                res = assess(row)
                s.commit()
                run.records_in += 1
                run.info[row.run_code] = {"f1_social": row.f1_social, "passed": res["passed"]}
                print(f"{row.run_code:45s} f1_social={row.f1_social}  {'ĐẠT' if res['passed'] else 'KHÔNG ĐẠT'}")
            for task in ("sentiment", "emotion"):
                cur = s.scalars(sql_select(ModelRun).where(ModelRun.task == task, ModelRun.selected.is_(True))).first()
                if cur is None or cur.selected_by == "auto":
                    run.info[f"selected_{task}"] = select_best(task, s)
    elif args.cmd == "run":
        # `run` = chuỗi của menu 2 (dữ liệu dự đoán): thu thập -> làm sạch -> dự đoán -> xu hướng -> giám sát
        steps.step_collect(args.by, "predict")
        steps.step_clean(args.by, "predict")
        steps.step_predict(args.by, "predict", _chosen_runs(args))
        steps.step_trends(args.by)
        steps.step_monitor(args.by)
    elif args.cmd == "predict":
        steps.step_predict(args.by, args.dataset, _chosen_runs(args))
    elif args.cmd in ("collect", "clean"):
        getattr(steps, f"step_{args.cmd}")(args.by, args.dataset)
    else:
        getattr(steps, f"step_{args.cmd}")(args.by)


def _chosen_runs(args) -> dict[str, str]:
    """(Nam, T-58) --sentiment-run / --emotion-run -> {task: run_code}; task không chỉ định dùng mô hình đang dùng."""
    return {t: c for t, c in (("sentiment", args.sentiment_run), ("emotion", args.emotion_run)) if c}


if __name__ == "__main__":
    main()
