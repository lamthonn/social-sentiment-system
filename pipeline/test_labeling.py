"""Kiểm thử gán nhãn (T-16): chia việc, gán độc lập, kappa, nhập CSV có kiểm định, tập vàng, tách dữ liệu giả lập."""
import json

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from pipeline import labeling as L
from pipeline.steps import latest_trends_run
from storage.database import Base
from storage.models import CleanPost, LabelItem, PipelineRun, RawPost, User


class FakePred:
    """Mô hình giả: 'tệ' -> Tiêu cực rất chắc chắn, còn lại phân vân."""
    run_code = "fake-v1"

    def predict_proba(self, texts):
        labels = L.LABELS["sentiment"]
        rows = [[0.02, 0.03, 0.95] if "tệ" in t else [0.4, 0.35, 0.25] for t in texts]
        return labels, np.array(rows)


class FakeEmotion:
    run_code = "fake-emo-v1"

    def predict_proba(self, texts):
        return L.LABELS["emotion"], np.full((len(texts), 7), 1 / 7)


@pytest.fixture()
def s():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        for name in ("nam", "lam", "xem"):
            session.add(User(username=name, password_hash="x", role="viewer" if name == "xem" else "analyst"))
        for i in range(1, 21):
            _post(session, i, f"bình luận số {i} {'tệ' if i % 4 == 0 else 'hay'}")
        _post(session, 99, "bình luận giả lập", platform="sim")
        session.commit()
        yield session


def _post(s, i, text, platform="youtube"):
    s.add(RawPost(id=i, platform=platform, post_id=f"p{i}", author_hash="h" * 64, content="gốc", category="giá vàng" if i % 2 else "bóng đá"))
    s.flush()
    s.add(CleanPost(raw_post_id=i, clean_text=text, lang="vi", pipeline_version="t"))


def _uid(s, name):
    return s.query(User).filter_by(username=name).one().id


def test_kappa_known_values():
    assert L.cohen_kappa(["A", "A", "B", "B"], ["A", "B", "B", "B"]) == 0.5
    assert L.cohen_kappa(["A", "B"], ["A", "B"]) == 1.0
    assert L.cohen_kappa([], []) is None and L.cohen_kappa(["A"], ["A"]) is None


def test_batch_splits_shared_and_assigned_work_and_never_uses_sim(s):
    nam, lam = _uid(s, "nam"), _uid(s, "lam")
    info = L.create_batch(s, "sentiment", n=10, mode="random", shared=4, annotators=[nam, lam], by="nam", pred=FakePred(), seed=1)
    items = s.query(LabelItem).all()
    assert info["items"] == 10 and sum(i.assigned_to is None for i in items) == 4
    assert {sum(i.assigned_to == u for i in items) for u in (nam, lam)} == {3}
    assert 99 not in {i.raw_post_id for i in items}  # dữ liệu giả lập không bao giờ vào hàng gán nhãn
    # đợt sau không lấy lại câu đã có trong đợt trước; đợt chủ động: mỗi chủ đề tối đa 40% (2 chủ đề x 2 câu = 4)
    info = L.create_batch(s, "sentiment", n=5, mode="active", shared=0, annotators=[], by="nam", pred=FakePred())
    assert info["items"] == 4 and set(info["by_category"].values()) == {2}
    assert s.query(LabelItem).count() == 14 and len({i.raw_post_id for i in s.query(LabelItem)}) == 14


def test_independent_labeling_visibility_and_validation(s):
    nam, lam = _uid(s, "nam"), _uid(s, "lam")
    L.create_batch(s, "sentiment", n=6, mode="random", shared=2, annotators=[nam, lam], by="nam", pred=FakePred(), seed=2)
    first = L.next_item(s, "sentiment", nam)
    assert first["item"]["shared"] is True and first["progress"] == {"done": 0, "total": 4, "remaining": 4}
    assert "model_label" not in first["item"] and "confidence" not in first["item"]  # không dẫn dắt người gán
    lam_item = s.query(LabelItem).filter_by(assigned_to=lam).first()
    with pytest.raises(PermissionError):
        L.submit(s, lam_item.id, nam, "Tích cực")
    with pytest.raises(ValueError):
        L.submit(s, first["item"]["id"], nam, "Vui vẻ")  # nhãn của task khác
    L.submit(s, first["item"]["id"], nam, "Tích cực")
    L.submit(s, first["item"]["id"], nam, "Tiêu cực")  # gán lại = sửa, không thêm dòng
    assert L.history(s, "sentiment", nam)[0]["label"] == "Tiêu cực"
    assert L.next_item(s, "sentiment", nam)["progress"]["done"] == 1


def test_stats_kappa_gold_and_conflicts(s):
    nam, lam = _uid(s, "nam"), _uid(s, "lam")
    L.create_batch(s, "sentiment", n=4, mode="random", shared=4, annotators=[nam, lam], by="nam", pred=FakePred(), seed=3)
    items = s.query(LabelItem).order_by(LabelItem.id).all()
    for it, a, b in zip(items, ["Tích cực", "Tích cực", "Tiêu cực", "Tiêu cực"], ["Tích cực", "Tiêu cực", "Tiêu cực", L.SKIP]):
        L.submit(s, it.id, nam, a)
        L.submit(s, it.id, lam, b)
    st = L.stats(s, "sentiment")
    pair = st["pairs"][0]
    assert pair["n"] == 3 and pair["agreement"] == round(2 / 3, 4)  # mục "Bỏ qua" không tính
    assert st["gold"] == 3 and st["conflicts"] == 1  # mục thứ 2 mâu thuẫn; mục 4 chỉ còn nhãn của nam


def test_suspect_flag_when_confident_model_disagrees(s):
    nam = _uid(s, "nam")
    L.create_batch(s, "sentiment", n=20, mode="random", shared=20, annotators=[], by="nam", pred=FakePred(), seed=4)
    sure = s.query(LabelItem).filter(LabelItem.confidence >= 0.9).all()
    for it in sure:
        L.submit(s, it.id, nam, "Tích cực")  # mô hình chắc Tiêu cực ≥ 0.95
    a = [x for x in L.stats(s, "sentiment")["annotators"] if x["username"] == "nam"][0]
    assert a["suspect"] == len(sure) > 0


def test_import_csv_validates_against_database(s):
    nam = _uid(s, "nam")
    good = s.get(CleanPost, 1).clean_text
    csv = ("raw_post_id,label,clean_text\n"
           f"1,Tích cực,{good}\n"
           "2,Tiêu cực,nội dung đã bị sửa\n"
           "99,Tích cực,bình luận giả lập\n"
           "12345,Tích cực,\n"
           f"1,Tiêu cực,{good}\n"
           "3,,\n"
           "4,=cmd(),\n")
    rep = L.import_csv(s, "sentiment", csv, nam, by="nam")
    assert rep["accepted"] == 1 and rep["skipped_blank"] == 1
    assert set(rep["rejected"]) >= {"clean_text khác CSDL (file bị sửa hoặc nhầm file)", "raw_post_id lặp trong file",
                                    "không có bình luận thật hợp lệ với raw_post_id này"}
    item = s.query(LabelItem).filter_by(raw_post_id=1).one()
    assert item.mode == "import" and item.assigned_to == nam
    assert L.import_csv(s, "sentiment", "label\nx\n", nam, by="nam")["errors"]


def test_build_gold_random_goes_to_test(s, tmp_path):
    nam = _uid(s, "nam")
    L.create_batch(s, "sentiment", n=4, mode="random", shared=4, annotators=[], by="nam", pred=FakePred(), seed=5)
    L.create_batch(s, "sentiment", n=6, mode="active", shared=6, annotators=[], by="nam", pred=FakePred())
    L.create_batch(s, "emotion", n=3, mode="random", shared=3, annotators=[], by="nam", pred=FakeEmotion(), seed=6)
    for it in s.query(LabelItem).all():
        L.submit(s, it.id, nam, "Tích cực" if it.task == "sentiment" else "Vui vẻ")
    meta = L.build_gold(s, out_dir=tmp_path)
    test, train, val = (pd.read_parquet(tmp_path / f"{x}.parquet") for x in ("test", "train", "validation"))
    random_ids = {i.raw_post_id for i in s.query(LabelItem).filter_by(mode="random")}
    assert set(test["raw_post_id"]) == random_ids and not (set(train["raw_post_id"]) | set(val["raw_post_id"])) & random_ids
    active_ids = {i.raw_post_id for i in s.query(LabelItem).filter_by(mode="active")} - random_ids
    assert set(train["raw_post_id"]) | set(val["raw_post_id"]) == active_ids and meta["synthetic"] is False and meta["warnings"]  # test < 300 câu -> cảnh báo
    assert set(test.columns) >= {"text", "clean_text", "sentiment", "emotion", "noise"}
    assert test["text"].tolist() == test["clean_text"].tolist()  # không ghi nội dung gốc (có PII) ra đĩa
    assert json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))["validation"]["sentiment"]["test_in_train"] == 0


def test_latest_trends_prefers_real_then_mixed_then_sim(s):
    def run(source):
        s.add(PipelineRun(step="trends", status="success", message=json.dumps({"source": source} if source else {})))
        s.commit()
    run("sim")
    assert latest_trends_run(s, "real").id == latest_trends_run(s, "sim").id  # chỉ có giả lập -> dùng tạm
    run(None)  # lượt cũ chưa tách nguồn
    run("sim")
    assert json.loads(latest_trends_run(s, "real").message) == {}
    run("real")
    run("sim")
    assert json.loads(latest_trends_run(s, "real").message)["source"] == "real"
    assert json.loads(latest_trends_run(s, "sim").message)["source"] == "sim"
