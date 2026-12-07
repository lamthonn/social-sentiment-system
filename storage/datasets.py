"""Hai bộ bảng dữ liệu (T-53): "train" (menu 1, tạo model) và "predict" (menu 2, dự đoán cảm xúc/xu hướng).

Bộ train dùng các bảng cũ (raw_posts, clean_posts, video_meta, ...) nên dữ liệu đã thu trước T-53 nằm ở bộ train.
Bộ predict dùng bảng cùng cấu trúc, tiền tố `predict_`. Code thu thập/làm sạch/dự đoán nhận tên bộ rồi lấy lớp ORM
tương ứng qua `get(name)`.
"""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass
from contextlib import contextmanager

from storage import models as m


@dataclass(frozen=True)
class Dataset:
    name: str
    label: str
    RawPost: type
    CleanPost: type
    AnalysisResult: type
    VideoMeta: type
    VideoStat: type
    scheduler_id: int  # hàng tương ứng trong scheduler_state


TRAIN = Dataset("train", "dữ liệu huấn luyện", m.RawPost, m.CleanPost, m.AnalysisResult, m.VideoMeta, m.VideoStatSnapshot, 1)
PREDICT = Dataset(
    "predict", "dữ liệu dự đoán", m.PredictRawPost, m.PredictCleanPost, m.PredictAnalysisResult,
    m.PredictVideoMeta, m.PredictVideoStatSnapshot, 2,
)
NAMES = ("train", "predict")
_BY_NAME = {d.name: d for d in (TRAIN, PREDICT)}


def get(name: str | None) -> Dataset:
    """Tên bộ -> Dataset. None hoặc rỗng = train (hành vi trước T-53). Tên lạ -> ValueError."""
    if not name:
        return TRAIN
    if name not in _BY_NAME:
        raise ValueError(f"Bộ dữ liệu không hợp lệ: {name!r} (chỉ có {', '.join(NAMES)})")
    return _BY_NAME[name]


# Bộ đang thu thập: code collector (nhiều hàm lồng nhau) đọc từ đây thay vì truyền tham số qua từng hàm.
_current: ContextVar[Dataset] = ContextVar("dataset", default=TRAIN)


def current() -> Dataset:
    return _current.get()


@contextmanager
def use(name: str | Dataset):
    ds = name if isinstance(name, Dataset) else get(name)
    token = _current.set(ds)
    try:
        yield ds
    finally:
        _current.reset(token)
