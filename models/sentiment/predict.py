"""Nạp mô hình đang được chọn (model_runs.selected) cho một task và dự đoán nhãn + độ tin cậy.

model_key "ensemble": artifact chỉ chứa ensemble.json (danh sách lần huấn luyện thành viên + trọng số);
dự đoán = trung bình có trọng số phân phối xác suất của các thành viên (models/sentiment/ensemble.py).
"""
from __future__ import annotations

import json

import numpy as np
from sqlalchemy import select

from pipeline import ROOT
from preprocessing.text import emoji_tags
from storage.database import SessionLocal
from storage.models import ModelRun

MAX_CHARS = 2000


class Predictor:
    def __init__(self, run: ModelRun):
        self.run_code = run.run_code
        self.model_key = run.model_key
        self.name = f"{run.model_key}:{run.run_code}"[:64]
        path = ROOT / run.artifact_path
        # T-29: kiểm mã băm TRƯỚC khi nạp - joblib/pickle chạy mã khi nạp, file bị tráo là RCE
        from security.integrity import verify
        verify(path, run.artifact_digest)
        if run.model_key == "ensemble":
            spec = json.loads((path / "ensemble.json").read_text(encoding="utf-8"))
            with SessionLocal() as s:
                runs = {r.run_code: r for r in s.scalars(select(ModelRun).where(ModelRun.run_code.in_([m["run_code"] for m in spec["members"]])))}
            # mỗi thành viên tự kiểm toàn vẹn khi nạp
            self._members = [(Predictor(runs[m["run_code"]]), float(m["weight"])) for m in spec["members"]]
            return
        if run.model_key.startswith("tfidf"):
            import joblib
            self._sk = joblib.load(path / "model.joblib")
            return
        import torch
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        if run.model_key == "bilstm":
            from models.sentiment import bilstm as B
            self._lstm, self._vocab, self._labels, meta = B.load(path, self._device)
            self._max_len = meta["max_len"]
            return
        from transformers import AutoModelForSequenceClassification

        from models.sentiment.train import make_tokenizer
        meta_file = path / "pipeline_meta.json"  # lần chạy cũ (trước khi có file này) là ViSoBERT
        self._meta = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {"tokenizer": "spm", "word_segment": False, "max_len": 128}
        self._tok = make_tokenizer("visobert" if self._meta["tokenizer"] == "spm" else "phobert", path)
        self._hf = AutoModelForSequenceClassification.from_pretrained(path).to(self._device).eval()

    def predict_proba(self, texts: list[str], batch_size: int = 32) -> tuple[list[str], np.ndarray]:
        """(danh sách nhãn, ma trận xác suất len(texts) x len(nhãn))."""
        texts = [t[:MAX_CHARS] for t in texts]  # chặn đầu vào quá dài (tốn bộ nhớ / làm chậm cả lô)
        if self.model_key == "ensemble":
            parts = [(m.predict_proba(texts, batch_size), w) for m, w in self._members]
            labels = sorted({lab for (labs, _), _ in parts for lab in labs})
            total = np.zeros((len(texts), len(labels)))
            for (labs, p), w in parts:
                idx = [labels.index(lab) for lab in labs]
                total[:, idx] += w * p
            return labels, total / sum(w for _, w in parts)
        if self.model_key.startswith("tfidf"):
            feats = [emoji_tags(t) for t in texts]
            clf = self._sk
            if hasattr(clf, "predict_proba"):
                proba = clf.predict_proba(feats)
            else:  # LinearSVC không có xác suất -> softmax trên decision_function làm độ tin cậy tương đối
                d = clf.decision_function(feats)
                e = np.exp(d - d.max(axis=1, keepdims=True))
                proba = e / e.sum(axis=1, keepdims=True)
            return [str(c) for c in clf.classes_], np.asarray(proba)
        import torch
        out = []
        with torch.no_grad():
            if self.model_key == "bilstm":
                from models.sentiment import bilstm as B
                for i in range(0, len(texts), 256):
                    ids = B.pad_batch([self._vocab.encode(t, self._max_len) for t in texts[i:i + 256]]).to(self._device)
                    out.append(torch.softmax(self._lstm(ids), -1).cpu().numpy())
                return list(self._labels), np.concatenate(out) if out else np.zeros((0, len(self._labels)))
            if self._meta["word_segment"]:
                from models.sentiment.train import word_segment
                texts = word_segment(texts)
            for i in range(0, len(texts), batch_size):
                enc = self._tok(texts[i:i + batch_size], truncation=True, max_length=self._meta["max_len"], padding=True, return_tensors="pt").to(self._device)
                logits = self._hf(**{k: v for k, v in enc.items() if k in ("input_ids", "attention_mask")}).logits
                out.append(torch.softmax(logits, -1).cpu().numpy())
        n = self._hf.config.num_labels
        return [self._hf.config.id2label[i] for i in range(n)], np.concatenate(out) if out else np.zeros((0, n))

    def predict(self, texts: list[str], batch_size: int = 32) -> list[tuple[str, float]]:
        if not texts:
            return []
        labels, p = self.predict_proba(texts, batch_size)
        idx = p.argmax(axis=1)
        return [(labels[i], float(row[i])) for row, i in zip(p, idx)]


def margin(p: np.ndarray) -> np.ndarray:
    """Khoảng cách giữa xác suất cao nhất và nhì - nhỏ = mô hình phân vân (dùng cho hàng đợi gán nhãn)."""
    s = np.sort(p, axis=1)
    return s[:, -1] - (s[:, -2] if p.shape[1] > 1 else 0)


def load_selected(task: str) -> Predictor | None:
    with SessionLocal() as s:
        run = s.scalars(select(ModelRun).where(ModelRun.task == task, ModelRun.selected.is_(True))).first()
        return Predictor(run) if run else None


def load_run(run_code: str) -> Predictor:
    with SessionLocal() as s:
        return Predictor(s.scalars(select(ModelRun).where(ModelRun.run_code == run_code)).one())
