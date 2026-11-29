"""Kiểm thử bộ giả lập (không cần CSDL). Chạy: python -m pytest pipeline/test_simulate.py"""
from datetime import datetime

from pipeline.simulate import EMOTIONS, PHRASES, SARCASM, TOPICS, Generator
from models.trend.trends import classify_trend


def test_template_pools_are_disjoint():
    for emo, (a, b) in PHRASES.items():
        key = lambda x: x[0] if isinstance(x, tuple) else x  # noqa: E731
        assert not {key(x) for x in a} & {key(x) for x in b}, emo
    assert not set(SARCASM[0]) & set(SARCASM[1])


def test_labels_are_valid_and_reproducible():
    a = Generator(1).dataset(300, 0)
    b = Generator(1).dataset(300, 0)
    assert a["text"].tolist() == b["text"].tolist()
    assert set(a["emotion"]) <= set(EMOTIONS)
    assert set(a["sentiment"]) <= {"Tích cực", "Trung tính", "Tiêu cực"}
    # không có nhãn nhiễu thì Vui vẻ luôn là Tích cực
    clean = a[~a["noise"].str.contains("label_noise")]
    assert (clean[clean["emotion"] == "Vui vẻ"]["sentiment"] == "Tích cực").all()


def test_planted_trends_match_trend_rule():
    """Chuỗi theo ngày của từng chủ đề trong luồng giả lập phải ra đúng kiểu xu hướng đã cài theo luật 3/7 ngày."""
    stream = Generator(3).stream(21, datetime(2026, 11, 18, 12))
    first = min(p["posted_at"].date() for p in stream)
    last = max(p["posted_at"].date() for p in stream)
    for topic, cfg in TOPICS.items():
        daily = {}
        for p in stream:
            if p["topic"] == topic and p["kind"] == "normal":
                daily[p["posted_at"].date()] = daily.get(p["posted_at"].date(), 0) + 1
        assert classify_trend(daily, first, last)[0] == cfg["trend"], topic


def test_emerging_and_dead_topics():
    from datetime import date, timedelta
    d0 = date(2026, 11, 1)
    window = (d0, d0 + timedelta(days=20))
    new_topic = {d0 + timedelta(days=i): 10 for i in (18, 19, 20)}
    assert classify_trend(new_topic, *window)[0] == "Mới nổi"
    assert classify_trend(new_topic)[0] == "Chưa đủ dữ liệu"  # thiếu cửa sổ chung: không đủ thông tin
    dead = {d0 + timedelta(days=i): 10 for i in range(0, 15)}  # tắt từ 6 ngày trước
    assert classify_trend(dead, *window)[0] == "Đang giảm"
