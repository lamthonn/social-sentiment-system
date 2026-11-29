"""Kiểm thử tên phiên bản mô hình (không cần CSDL). Chạy: python -m pytest models/sentiment/test_naming.py"""
from datetime import datetime
from types import SimpleNamespace

from models.sentiment.rename_runs import plan
from models.sentiment.train import RUN_CODE_RE, make_run_code


def test_run_code_format_roundtrip():
    code = make_run_code("emotion", "tfidf-svm", 12, datetime(2026, 11, 18, 23, 7, 45))
    assert code == "emotion-tfidf-svm-v12-20261118-2307"
    m = RUN_CODE_RE.match(code)
    assert (m["task"], m["kind"], m["version"], m["ts"]) == ("emotion", "tfidf-svm", "12", "20261118-2307")
    assert RUN_CODE_RE.match("20261118-230710-emotion-tfidf-svm") is None  # kiểu cũ không khớp


def _run(i, code, task, key, at):
    return SimpleNamespace(id=i, run_code=code, task=task, model_key=key, created_at=at, version=None)


def test_rename_plan_versions_by_time_per_model():
    runs = [
        _run(3, "20261118-230441-sentiment-tfidf-lr", "sentiment", "tfidf-lr", datetime(2026, 11, 18, 23, 4)),
        _run(1, "20261101-142512-sentiment-tfidf-lr", "sentiment", "tfidf-lr", datetime(2026, 11, 1, 14, 25)),
        _run(2, "20261101-142828-sentiment-visobert", "sentiment", "visobert", datetime(2026, 11, 1, 14, 28)),
        _run(4, "sentiment-visobert-v1-20261120-0900", "sentiment", "visobert", datetime(2026, 11, 20, 9, 0)),  # đã kiểu mới
    ]
    p = plan(runs)
    assert p["20261101-142512-sentiment-tfidf-lr"] == ("sentiment-tfidf-lr-v1-20261101-1425", 1)
    assert p["20261118-230441-sentiment-tfidf-lr"] == ("sentiment-tfidf-lr-v2-20261118-2304", 2)
    assert p["20261101-142828-sentiment-visobert"][1] == 2  # v1 đã có người dùng -> không trùng
    assert "sentiment-visobert-v1-20261120-0900" not in p
