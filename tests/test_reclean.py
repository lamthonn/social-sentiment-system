"""step_clean làm lại các bài đã làm sạch bằng phiên bản cũ (SQLite trong bộ nhớ, không cần Postgres)."""
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from pipeline import runlog, steps
from preprocessing.text import PIPELINE_VERSION
from storage.database import Base
from storage.models import CleanPost, RawPost


def test_reclean_phien_ban_cu(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    for mod in (steps, runlog):
        monkeypatch.setattr(mod, "SessionLocal", factory)

    with factory() as s:
        s.add(RawPost(id=1, platform="youtube", post_id="a", author_hash="h", content="Giá 3,5% nhé"))
        s.add(CleanPost(raw_post_id=1, clean_text="giá 3, 5 % nhé", lang="vi", pipeline_version="clean-v1"))
        s.commit()

    steps.step_clean()

    with factory() as s:
        rows = s.execute(select(CleanPost)).scalars().all()
    assert len(rows) == 1
    assert rows[0].clean_text == "giá 3,5% nhé" and rows[0].pipeline_version == PIPELINE_VERSION
