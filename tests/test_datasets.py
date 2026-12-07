"""T-53: hai bộ bảng dữ liệu (train / predict) tách biệt, làm sạch và thu thập chạy theo từng bộ."""
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from collector import pipeline as cpipe
from pipeline import runlog, steps
from storage import datasets
from storage.database import Base
from storage.models import CleanPost, PredictCleanPost, PredictRawPost, RawPost


@pytest.fixture
def factory(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    f = sessionmaker(bind=engine, expire_on_commit=False)
    for mod in (steps, runlog, cpipe):
        monkeypatch.setattr(mod, "SessionLocal", f)
    return f


def _item(pid, text="hay quá"):
    return {"id": pid, "text": text}


def _parse(item):
    return {"post_id": item["id"], "author_identifier": "a", "content": item["text"], "posted_at": None}


def test_get_dataset():
    assert datasets.get(None) is datasets.TRAIN
    assert datasets.get("predict") is datasets.PREDICT
    with pytest.raises(ValueError):
        datasets.get("khac")


def test_thu_thap_ghi_dung_bo(factory):
    with datasets.use("predict"):
        cpipe._ingest("youtube", [_item("p1")], _parse, video_id="v")
    cpipe._ingest("youtube", [_item("t1")], _parse, video_id="v")  # mặc định = train
    with factory() as s:
        assert s.scalar(select(func.count()).select_from(PredictRawPost)) == 1
        assert s.scalar(select(func.count()).select_from(RawPost)) == 1
        assert s.scalar(select(PredictRawPost.post_id)) == "p1"


def test_cung_binh_luan_o_ca_hai_bo(factory):
    """Chặn trùng theo từng bộ: cùng (platform, post_id) vẫn vào được cả hai bộ."""
    with datasets.use("predict"):
        assert cpipe._ingest("youtube", [_item("x")], _parse) == 1
    assert cpipe._ingest("youtube", [_item("x")], _parse) == 1


def test_trung_trong_cung_lo(factory):
    """Một bình luận xuất hiện hai lần trong cùng lô (từ danh sách chính và từ trả lời) chỉ ghi một lần."""
    assert cpipe._ingest("youtube", [_item("d"), _item("d")], _parse) == 1


def test_lam_sach_theo_bo(factory):
    with datasets.use("predict"):
        cpipe._ingest("youtube", [_item("p1", "Hôm nay vui quá đi")], _parse)
    cpipe._ingest("youtube", [_item("t1", "Hôm nay buồn quá đi")], _parse)

    steps.step_clean(dataset="predict")
    with factory() as s:
        assert s.scalar(select(func.count()).select_from(PredictCleanPost)) == 1
        assert s.scalar(select(func.count()).select_from(CleanPost)) == 0  # bộ train chưa làm sạch

    steps.step_clean(dataset="train")
    with factory() as s:
        assert s.scalar(select(func.count()).select_from(CleanPost)) == 1
