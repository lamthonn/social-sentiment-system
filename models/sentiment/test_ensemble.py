"""Kiểm thử kết hợp xác suất và biên độ phân vân (không nạp mô hình). Chạy: python -m pytest models/sentiment/test_ensemble.py"""
import numpy as np

from models.sentiment.ensemble import _combine, _f1_from_proba
from models.sentiment.predict import margin


def test_combine_aligns_label_order():
    a = (["Tiêu cực", "Tích cực"], np.array([[0.9, 0.1], [0.2, 0.8]]))
    b = (["Tích cực", "Tiêu cực"], np.array([[0.3, 0.7], [0.6, 0.4]]))  # cùng nhãn, khác thứ tự
    labels, p = _combine([a, b])
    assert labels == ["Tiêu cực", "Tích cực"]
    np.testing.assert_allclose(p, [[0.8, 0.2], [0.3, 0.7]])
    np.testing.assert_allclose(p.sum(axis=1), 1.0)


def test_ensemble_fixes_disagreement():
    """Hai mô hình sai ở chỗ khác nhau: trung bình đúng nhiều hơn từng mô hình."""
    labels = ["A", "B"]
    y = ["A", "A", "B", "B"]
    m1 = np.array([[0.9, 0.1], [0.45, 0.55], [0.2, 0.8], [0.3, 0.7]])  # sai câu 2 (lệch ít)
    m2 = np.array([[0.4, 0.6], [0.9, 0.1], [0.1, 0.9], [0.2, 0.8]])    # sai câu 1 (lệch ít)
    ens = _combine([(labels, m1), (labels, m2)])
    assert _f1_from_proba(*ens, y) == 1.0
    assert _f1_from_proba(labels, m1, y) < 1.0 and _f1_from_proba(labels, m2, y) < 1.0


def test_margin_ranks_uncertain_first():
    p = np.array([[0.98, 0.01, 0.01], [0.40, 0.35, 0.25], [0.7, 0.2, 0.1]])
    assert np.argsort(margin(p)).tolist() == [1, 2, 0]
