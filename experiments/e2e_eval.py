"""T-31 + T-42 + T-35: đánh giá cả chuỗi trên luồng bình luận giả lập đã nằm trong CSDL.

Đối chiếu với nhãn gold do pipeline/simulate.py sinh ra (data/datasets/social/stream_gold.parquet):
  1. Lọc dữ liệu (bước clean): spam, ngôn ngữ, bài trùng - precision/recall; tỉ lệ bình luận hợp lệ bị loại nhầm.
  2. Dự đoán (bước predict) bằng mô hình đang được chọn: accuracy, F1-macro so với gold.
  3. Xu hướng (bước trends): nhãn xu hướng + chiều cảm xúc phát hiện được so với kiểu đã cài cho từng chủ đề.
  4. Bảo mật đầu cuối: nội dung gốc đã mã hóa, không có định danh gốc, không lọt SĐT/email vào văn bản phân tích,
     artifact đang dùng toàn vẹn, artifact bị tráo bị chặn, phân quyền API đúng (gọi thật qua middleware).
Chạy sau: python -m pipeline simulate && python -m pipeline clean --dataset predict && python -m pipeline predict
          && python -m pipeline trends   (T-53: luồng giả lập nằm ở bộ bảng DỰ ĐOÁN predict_*)
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
from sqlalchemy import select, text

from experiments import r4, save_result
from models.sentiment.train import evaluate
from pipeline import ROOT
from pipeline.simulate import PLATFORM, SOCIAL_DIR
from storage.database import SessionLocal
from storage.datasets import PREDICT
from storage.models import ModelRun, Topic

# T-53: luồng giả lập ghi vào bộ bảng dự đoán (pipeline/simulate.py), nơi predict/trends/monitor chạy
RawPost, CleanPost, AnalysisResult = PREDICT.RawPost, PREDICT.CleanPost, PREDICT.AnalysisResult
RAW_TABLE = RawPost.__tablename__

_PHONE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.-]?\d){8,10}(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def _pr(pred: list[bool], gold: list[bool]) -> tuple[float, float, int]:
    tp = sum(p and g for p, g in zip(pred, gold))
    return (tp / max(1, sum(pred)), tp / max(1, sum(gold)), sum(gold))


def _filtering(s, gold: pd.DataFrame) -> tuple[list, list[str], dict]:
    rows = s.execute(select(RawPost.post_id, CleanPost.lang, CleanPost.is_spam, CleanPost.is_duplicate)
                     .join(CleanPost, CleanPost.raw_post_id == RawPost.id).where(RawPost.platform == PLATFORM)).all()
    df = pd.DataFrame(rows, columns=["post_id", "lang", "is_spam", "is_duplicate"]).merge(gold, on="post_id")
    out, findings = [], []
    for name, pred, g in (("Spam", df["is_spam"], df["kind"] == "spam"),
                          ("Không phải tiếng Việt", df["lang"] != "vi", df["kind"] == "english"),
                          ("Bài trùng", df["is_duplicate"], df["kind"] == "duplicate")):
        p, r, n = _pr(pred.tolist(), g.tolist())
        out.append([name, n, int(pred.sum()), r4(p), r4(r)])
    normal = df[df["kind"] == "normal"]
    dropped = normal[(normal["lang"] != "vi") | normal["is_spam"] | normal["is_duplicate"]]
    by_noise = Counter(t for ns in dropped["noise"] for t in ns.split(","))
    lost = {"normal": len(normal), "dropped": len(dropped), "ratio": r4(len(dropped) / max(1, len(normal))),
            "by_noise": dict(by_noise.most_common(5))}
    findings.append(f"Bước làm sạch loại nhầm {len(dropped)}/{len(normal)} bình luận hợp lệ ({lost['ratio']:.1%}); "
                    f"nhiều nhất ở nhóm: {', '.join(f'{k} ({v})' for k, v in by_noise.most_common(3)) or 'không có'}.")
    spam_r = out[0][4]
    if spam_r < 1:
        findings.append(f"Bộ lọc spam bắt được {spam_r:.0%} spam: spam không kèm link/SĐT (VD 'freeship toàn quốc, order ngay') lọt qua "
                        "vì luật hiện tại cần từ khóa quảng cáo + (URL hoặc PII).")
    return out, findings, lost


def _prediction(s, gold: pd.DataFrame) -> tuple[list, list, list[str]]:
    rows, noise_rows, findings = [], [], []
    for task, col in (("sentiment", "sentiment"), ("emotion", "emotion")):
        run = s.scalars(select(ModelRun).where(ModelRun.task == task, ModelRun.selected.is_(True))).first()
        if not run:
            continue
        name = f"{run.model_key}:{run.run_code}"[:64]
        pred = pd.DataFrame(s.execute(select(RawPost.post_id, AnalysisResult.sentiment_label)
                                      .join(AnalysisResult, AnalysisResult.raw_post_id == RawPost.id)
                                      .where(RawPost.platform == PLATFORM, AnalysisResult.task == task,
                                             AnalysisResult.model_name == name)).all(), columns=["post_id", "pred"])
        df = pred.merge(gold[gold["kind"] == "normal"], on="post_id")
        if df.empty:
            continue
        labels = sorted(set(df[col]) | set(df["pred"]))
        m = evaluate(df[col].tolist(), df["pred"].tolist(), labels)
        n_normal = int((gold["kind"] == "normal").sum())
        rows.append([task, run.model_name, run.dataset, len(df), r4(len(df) / n_normal), r4(m["accuracy"]), r4(m["f1_macro"])])
        worst = sorted(m["per_class"].items(), key=lambda kv: kv[1]["f1"])[0]
        findings.append(f"{task}: {run.model_name} ({run.dataset}) gán nhãn {len(df)} bình luận hợp lệ, accuracy {m['accuracy']:.3f}, "
                        f"F1-macro {m['f1_macro']:.3f}; lớp yếu nhất: {worst[0]} (F1 {worst[1]['f1']:.3f}).")
        for tag in ("clean", "teencode", "teencode_hard", "no_diacritics", "emoji", "sarcasm", "pii"):
            sub = df[df["noise"].str.split(",").map(lambda ts, t=tag: t in ts)]
            if len(sub):
                noise_rows.append([task, tag, len(sub), r4((sub[col] == sub["pred"]).mean())])
    return rows, noise_rows, findings


def _trends(s, meta: dict) -> tuple[list, list[str]]:
    from pipeline.steps import latest_trends_run
    run = latest_trends_run(s, "sim")  # chỉ lượt chạy trên dữ liệu giả lập (xu hướng đã cài sẵn)
    if not run:
        return [], ["Chưa chạy bước trends trên dữ liệu giả lập."]
    topics = s.scalars(select(Topic).where(Topic.trend_run_id == run.id)).all()
    by_cat: dict[str, list[Topic]] = defaultdict(list)
    for t in topics:
        by_cat[t.category].append(t)
    rows, hit_posts, total_posts, hits = [], 0, 0, 0
    shift_hits = 0
    for cat, planted in meta["planted_trends"].items():
        ts = by_cat.get(cat, [])
        if not ts:
            rows.append([cat, planted, "-", 0, 0, None, meta["planted_shifts"][cat], "-"])
            continue
        weight = Counter()
        sw = Counter()
        for t in ts:
            weight[t.trend_label] += t.size
            sw[t.sentiment_shift] += t.size
        detected = weight.most_common(1)[0][0]
        shift = sw.most_common(1)[0][0]
        size = sum(t.size for t in ts)
        agree = sum(t.size for t in ts if t.trend_label == planted)
        hit_posts += agree
        total_posts += size
        hits += detected == planted
        shift_hits += shift == meta["planted_shifts"][cat]
        rows.append([cat, planted, detected, len(ts), size, r4(agree / size), meta["planted_shifts"][cat], shift])
    n = len(meta["planted_trends"])
    findings = [f"Xu hướng: đúng {hits}/{n} chủ đề (nhãn theo đa số bài); {hit_posts}/{total_posts} bài "
                f"({hit_posts / max(1, total_posts):.1%}) nằm trong chủ đề con có nhãn đúng kiểu đã cài.",
                f"Chiều cảm xúc: đúng {shift_hits}/{n} chủ đề (cài sẵn: 'học phí đại học' Tiêu cực hóa, còn lại Ổn định)."]
    return rows, findings


def _security(s) -> tuple[list, list[str]]:
    from fastapi.testclient import TestClient

    from api.main import app
    from security.auth import create_token, hash_password
    from security.integrity import ArtifactTampered, verify
    from storage.models import User

    checks = []
    total, enc = s.execute(text(f"SELECT count(*), count(*) FILTER (WHERE content LIKE 'enc1:%') FROM {RAW_TABLE} WHERE platform = :p"),
                           {"p": PLATFORM}).one()
    checks.append(["Nội dung gốc mã hóa khi lưu (T-28)", f"{enc}/{total} bản ghi có tiền tố enc1:", enc == total and total > 0])
    bad_hash = s.execute(text(f"SELECT count(*) FROM {RAW_TABLE} WHERE platform = :p AND author_hash !~ '^[0-9a-f]{{64}}$'"), {"p": PLATFORM}).scalar()
    leaked_id = sum(s.execute(text(f"SELECT count(*) FROM {t} WHERE author_hash LIKE '%sim-user%'")).scalar()
                    for t in ("raw_posts", "predict_raw_posts"))
    checks.append(["Không lưu định danh gốc (QD-02)", f"{bad_hash} hash sai định dạng, {leaked_id} lọt ID gốc", bad_hash == 0 and leaked_id == 0])
    texts = s.scalars(select(CleanPost.clean_text).join(RawPost, RawPost.id == CleanPost.raw_post_id).where(RawPost.platform == PLATFORM)).all()
    pii = sum(bool(_PHONE.search(t) or _EMAIL.search(t)) for t in texts)
    checks.append(["Không lọt SĐT/email vào văn bản phân tích (T-43)", f"{pii}/{len(texts)} bài còn SĐT/email", pii == 0])

    sel = s.scalars(select(ModelRun).where(ModelRun.selected.is_(True))).all()
    ok = 0
    for r in sel:
        try:
            verify(ROOT / r.artifact_path, r.artifact_digest)
            ok += 1
        except ArtifactTampered:
            pass
    checks.append(["Artifact mô hình đang dùng toàn vẹn (T-29)", f"{ok}/{len(sel)} khớp mã băm trong CSDL", ok == len(sel) and ok > 0])
    victim = min(sel, key=lambda r: r.model_key != "tfidf-lr") if sel else None  # tráo thử trên BẢN SAO, không đụng artifact thật
    if victim:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "a"
            shutil.copytree(ROOT / victim.artifact_path, copy)
            target = max((p for p in copy.rglob("*") if p.is_file() and p.name not in ("manifest.json", "run.json")), key=lambda p: p.stat().st_size)
            data = bytearray(target.read_bytes())
            data[len(data) // 2] ^= 0xFF
            target.write_bytes(bytes(data))
            try:
                verify(copy, victim.artifact_digest)
                blocked = False
            except ArtifactTampered:
                blocked = True
        checks.append(["Artifact bị tráo (sửa 1 byte) bị từ chối nạp", f"bản sao của {victim.run_code}/{target.name}", blocked])

    # phân quyền: gọi thật qua middleware với tài khoản tạm (xóa ngay sau khi kiểm)
    temp = {"e2e_viewer_tmp": "viewer", "e2e_analyst_tmp": "analyst"}
    for name, role in temp.items():
        if not s.scalars(select(User).where(User.username == name)).first():
            s.add(User(username=name, password_hash=hash_password("Tmp-e2e-Passw0rd!"), role=role))
    s.commit()
    try:
        client = TestClient(app)
        hdr = {n: {"Authorization": f"Bearer {create_token(n, r)}"} for n, r in temp.items()}
        cases = [
            ("Không đăng nhập gọi /analysis/posts", client.get("/analysis/posts").status_code, 401),
            ("Token giả mạo (sai chữ ký)", client.get("/stats", headers={"Authorization": "Bearer abc.def.ghi"}).status_code, 401),
            ("viewer gọi /analysis/posts", client.get("/analysis/posts", headers=hdr["e2e_viewer_tmp"]).status_code, 403),
            ("analyst gọi /posts (nội dung gốc)", client.get("/posts", headers=hdr["e2e_analyst_tmp"]).status_code, 403),
            ("analyst gọi /users", client.get("/users", headers=hdr["e2e_analyst_tmp"]).status_code, 403),
            ("analyst chọn mô hình", client.post("/models/1/select", headers=hdr["e2e_analyst_tmp"]).status_code, 403),
        ]
        for title, got, want in cases:
            checks.append([f"Phân quyền: {title}", f"HTTP {got} (cần {want})", got == want])
        r = client.get("/analysis/posts", headers=hdr["e2e_analyst_tmp"])
        items = r.json().get("items", []) if r.status_code == 200 else []
        raw_leak = sum(1 for it in items if it.get("content"))
        checks.append(["analyst chỉ thấy văn bản đã che PII", f"{raw_leak}/{len(items)} bài trả kèm nội dung gốc", r.status_code == 200 and raw_leak == 0])
    finally:
        for name in temp:
            u = s.scalars(select(User).where(User.username == name)).first()
            if u:
                s.delete(u)
        s.commit()
    failed = [c[0] for c in checks if not c[2]]
    return [[c[0], c[1], "Đạt" if c[2] else "KHÔNG ĐẠT"] for c in checks], (
        [f"Bảo mật đầu cuối: {len(checks) - len(failed)}/{len(checks)} kiểm tra đạt" + (f"; không đạt: {'; '.join(failed)}" if failed else ".")])


def run() -> None:
    gold = pd.read_parquet(SOCIAL_DIR / "stream_gold.parquet")
    meta = json.loads((SOCIAL_DIR / "meta.json").read_text(encoding="utf-8"))
    with SessionLocal() as s:
        filt, f1, lost = _filtering(s, gold)
        pred, pred_noise, f2 = _prediction(s, gold)
        trend, f3 = _trends(s, meta)
        sec, f4 = _security(s)
    findings = f1 + f2 + f3 + f4 + ["LƯU Ý: luồng bình luận là dữ liệu GIẢ LẬP (pipeline/simulate.py), xu hướng được cài sẵn; số liệu "
                                    "kiểm chứng cơ chế của cả chuỗi, không phải kết quả trên dữ liệu thật."]
    save_result(
        "e2e_eval",
        "Đánh giá cả chuỗi trên luồng bình luận giả lập (lọc, dự đoán, xu hướng, bảo mật)",
        "CH2/CH4: hệ thống chạy từ thu thập tới xu hướng có cho kết quả đúng và an toàn khi có dữ liệu MXH không?",
        f"Luồng {meta['stream']['posts']} bình luận / {meta['stream']['days']} ngày, 6 chủ đề cài sẵn kiểu xu hướng, ghi vào raw_posts "
        "(platform='sim') qua đúng hợp đồng của collector (băm tác giả, mã hóa nội dung), rồi chạy clean -> predict -> trends -> monitor.",
        [
            {"title": "Lọc dữ liệu (bước clean)", "columns": ["Bộ lọc", "Số bài thật sự thuộc loại", "Số bài bị gắn cờ", "Precision", "Recall"], "rows": filt},
            {"title": "Dự đoán so với nhãn gold (mô hình đang chọn)",
             "columns": ["Bài toán", "Mô hình", "Dữ liệu huấn luyện", "Số bài", "Độ phủ", "Accuracy", "F1-macro"], "rows": pred},
            {"title": "Accuracy theo loại nhiễu trên luồng", "columns": ["Bài toán", "Loại nhiễu", "Số bài", "Accuracy"], "rows": pred_noise},
            {"title": "Xu hướng phát hiện so với kiểu đã cài (T-42)",
             "columns": ["Chủ đề", "Đã cài", "Phát hiện (đa số)", "Số chủ đề con", "Số bài", "Tỉ lệ bài có nhãn đúng",
                         "Chiều cảm xúc đã cài", "Chiều cảm xúc phát hiện"], "rows": trend},
            {"title": "Kiểm tra bảo mật đầu cuối (T-35)", "columns": ["Kiểm tra", "Kết quả", "Đánh giá"], "rows": sec},
        ],
        findings,
        extra={"filtering_loss": lost},
    )


if __name__ == "__main__":
    run()
