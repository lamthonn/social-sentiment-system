"""T-16: gán nhãn bình luận MXH thật - hàng đợi chủ động, gán độc lập nhiều người, đo độ đồng thuận, dựng tập vàng.

Quy trình một vòng (TONG_QUAN.md mục 2.4):
  1. Quản trị tạo đợt (create_batch): "random" = mẫu ngẫu nhiên -> tập TEST MXH (đánh giá không thiên lệch);
     "active" = câu mô hình phân vân nhất -> tập TRAIN (mỗi nhãn mang nhiều thông tin hơn). `shared` mục đầu là phần
     chung mọi người cùng gán (đo Cohen's kappa), phần còn lại chia đều cho từng người.
  2. Mỗi người gán độc lập (next_item / submit): không thấy nhãn của người khác, không thấy nhãn của mô hình.
  3. build_gold: nhãn thống nhất -> data/datasets/social_real/{train,validation,test}.parquet; --install thay tập MXH
     giả lập ở data/datasets/social/ (sao lưu lại), rồi chạy python -m pipeline assess --all để chọn lại mô hình.

Bảo mật: chỉ dùng clean_text (đã che SĐT/email/@tên) của dữ liệu thu thập thật (không lấy dữ liệu giả lập),
không có nội dung gốc hay author_hash. File CSV nhập vào đi qua security/import_check.py; CSV xuất ra được vô hiệu hóa
công thức Excel. Nhãn mà người gán và mô hình đều rất chắc chắn nhưng khác nhau được gắn cờ nghi vấn (đầu độc / gán ẩu).
"""
from __future__ import annotations

import hashlib
import json
import random
import shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import and_, func, select

from pipeline import DATASETS_DIR, SIM_PLATFORM
from security.import_check import check_csv, neutralize
from storage.database import SessionLocal
from storage.models import Label, LabelItem, User
from storage.datasets import TRAIN

# T-53: gán nhãn lấy bình luận từ bộ bảng TRAIN (menu 1) vì nhãn vàng dùng để huấn luyện/chấm mô hình.
# Bộ DỰ ĐOÁN (predict_*) là dữ liệu mô hình sẽ chạy trên đó, không gán nhãn từ đây.
RawPost, CleanPost, VideoMeta = TRAIN.RawPost, TRAIN.CleanPost, TRAIN.VideoMeta

LABEL_DIR = DATASETS_DIR / "labeling"
GOLD_DIR = DATASETS_DIR / "social_real"
MAX_CATEGORY_SHARE = 0.4  # một chủ đề không chiếm quá 40% hàng đợi chủ động (tránh lệch chủ đề)
LABELS = {
    "sentiment": ["Tích cực", "Trung tính", "Tiêu cực"],
    "emotion": ["Vui vẻ", "Buồn bã", "Tức giận", "Ghê tởm", "Sợ hãi", "Ngạc nhiên", "Khác"],
}
SKIP = "Bỏ qua"
SUSPECT_CONFIDENCE = 0.9  # mô hình chắc >= 0.9 mà người gán khác -> nghi vấn
MODES = ("random", "active")


def _check_task(task: str) -> None:
    if task not in LABELS:
        raise ValueError(f"Task không hợp lệ: {task}")


# ---------------- chọn câu ----------------

def _candidates(s, task: str) -> pd.DataFrame:
    """Bình luận thật, dùng được (tiếng Việt, không spam, không trùng), chưa nằm trong đợt gán nhãn nào của task."""
    taken = select(LabelItem.raw_post_id).where(LabelItem.task == task)
    rows = s.execute(select(CleanPost.raw_post_id, RawPost.category, CleanPost.clean_text)
                     .join(RawPost, RawPost.id == CleanPost.raw_post_id)
                     .where(CleanPost.lang == "vi", CleanPost.is_spam.is_(False), CleanPost.is_duplicate.is_(False),
                            RawPost.platform != SIM_PLATFORM, CleanPost.raw_post_id.not_in(taken))).all()
    df = pd.DataFrame(rows, columns=["raw_post_id", "category", "clean_text"])
    return df[df["clean_text"].str.len() > 0].drop_duplicates("clean_text").reset_index(drop=True)


def _predict(pred, texts: list[str]) -> tuple[list[str], list[float], list[float]]:
    from models.sentiment.predict import margin

    labels, p = pred.predict_proba(texts)
    return [labels[i] for i in p.argmax(axis=1)], p.max(axis=1).round(4).tolist(), margin(p).round(4).tolist()


def _rank_active(df: pd.DataFrame, n: int) -> list[int]:
    """Biên xác suất nhỏ nhất trước, mỗi chủ đề tối đa MAX_CATEGORY_SHARE."""
    cap, taken, picked = max(1, int(n * MAX_CATEGORY_SHARE)), Counter(), []
    for row in df.sort_values("margin").itertuples():
        if taken[row.category] < cap:
            picked.append(row.Index)
            taken[row.category] += 1
        if len(picked) >= n:
            break
    return picked


def create_batch(s, task: str, n: int, mode: str, shared: int, annotators: list[int], by: str,
                 pred=None, seed: int | None = None) -> dict:
    """Tạo một đợt gán nhãn. pred: Predictor (mặc định mô hình đang được chọn); bắt buộc với mode="active"."""
    _check_task(task)
    if mode not in MODES:
        raise ValueError(f"mode phải là {' / '.join(MODES)}")
    if n < 1 or shared < 0 or shared > n:
        raise ValueError("Cần 1 ≤ n và 0 ≤ shared ≤ n")
    if pred is None:
        from models.sentiment.predict import load_selected
        pred = load_selected(task)
    if mode == "active" and pred is None:
        raise RuntimeError(f"Chưa có mô hình được chọn cho {task} - không xếp được câu phân vân")
    df = _candidates(s, task)
    if df.empty:
        raise RuntimeError("Không còn bình luận thật hợp lệ chưa gán nhãn (đã thu thập và chạy bước clean chưa?)")
    if mode == "random":  # chọn trước rồi mới dự đoán (chỉ cần nhãn mô hình của các câu được chọn)
        df = df.sample(min(n, len(df)), random_state=seed if seed is not None else random.randrange(2**31))
    df["model_label"], df["confidence"], df["margin"] = (_predict(pred, df["clean_text"].tolist()) if pred is not None
                                                         else (None, None, None))
    picked = df.index.tolist() if mode == "random" else _rank_active(df, n)
    name = f"{task}-{mode}-{datetime.now():%Y%m%d-%H%M%S}"
    people = sorted(set(annotators))
    for k, idx in enumerate(picked):
        row = df.loc[idx]
        owner = None if (k < shared or not people) else people[(k - shared) % len(people)]
        s.add(LabelItem(task=task, raw_post_id=int(row["raw_post_id"]), batch=name, mode=mode, assigned_to=owner,
                        model_label=row["model_label"], confidence=None if pd.isna(row["confidence"]) else float(row["confidence"]),
                        created_by=by))
    s.commit()
    return {"batch": name, "task": task, "mode": mode, "items": len(picked), "shared": min(shared, len(picked)),
            "annotators": len(people), "candidates": len(df), "model": getattr(pred, "run_code", None),
            "by_category": dict(Counter(df.loc[picked, "category"].fillna("(không gắn)")))}


# ---------------- gán nhãn ----------------

def _visible(item: LabelItem, user_id: int) -> bool:
    return item.assigned_to is None or item.assigned_to == user_id


def next_item(s, task: str, user_id: int) -> dict:
    """Mục kế tiếp cho người dùng (phần chung trước). Không trả nhãn của mô hình hay của người khác."""
    _check_task(task)
    mine = select(Label.item_id).where(Label.user_id == user_id)
    scope = [LabelItem.task == task, (LabelItem.assigned_to.is_(None)) | (LabelItem.assigned_to == user_id)]
    total = s.scalar(select(func.count(LabelItem.id)).where(*scope)) or 0
    done = s.scalar(select(func.count(Label.id)).join(LabelItem, LabelItem.id == Label.item_id)
                    .where(Label.user_id == user_id, LabelItem.task == task)) or 0
    row = s.execute(select(LabelItem, CleanPost.clean_text, RawPost.category, VideoMeta.title)
                    .join(CleanPost, CleanPost.raw_post_id == LabelItem.raw_post_id)
                    .join(RawPost, RawPost.id == LabelItem.raw_post_id)
                    .outerjoin(VideoMeta, and_(VideoMeta.platform == RawPost.platform, VideoMeta.video_id == RawPost.video_id))
                    .where(*scope, LabelItem.id.not_in(mine))
                    .order_by(LabelItem.assigned_to.is_not(None), LabelItem.id).limit(1)).first()
    progress = {"done": done, "total": total, "remaining": max(0, total - done)}
    if row is None:
        return {"item": None, "progress": progress, "labels": LABELS[task] + [SKIP]}
    item, text, category, video_title = row
    # video_title (T-53): tiêu đề video chứa bình luận - ngữ cảnh giúp người gán hiểu bình luận ngắn như "hay quá"
    return {"item": {"id": item.id, "clean_text": text, "category": category, "video_title": video_title or None,
                     "shared": item.assigned_to is None},
            "progress": progress, "labels": LABELS[task] + [SKIP]}


def submit(s, item_id: int, user_id: int, label: str, source: str = "web") -> None:
    item = s.get(LabelItem, item_id)
    if item is None:
        raise LookupError("Không có mục gán nhãn này")
    if not _visible(item, user_id):
        raise PermissionError("Mục này được giao cho người khác")
    if label not in LABELS[item.task] and label != SKIP:
        raise ValueError(f"Nhãn không hợp lệ cho {item.task}: {label}")
    row = s.scalars(select(Label).where(Label.item_id == item_id, Label.user_id == user_id)).first()
    now = datetime.utcnow()
    if row:
        row.label, row.source, row.updated_at = label, source, now
    else:
        s.add(Label(item_id=item_id, user_id=user_id, label=label, source=source, created_at=now, updated_at=now))
    s.commit()


def history(s, task: str, user_id: int, limit: int = 20) -> list[dict]:
    """Nhãn gần nhất của chính người dùng (để sửa nhầm)."""
    rows = s.execute(select(Label, CleanPost.clean_text).join(LabelItem, LabelItem.id == Label.item_id)
                     .join(CleanPost, CleanPost.raw_post_id == LabelItem.raw_post_id)
                     .where(Label.user_id == user_id, LabelItem.task == task)
                     .order_by(Label.updated_at.desc()).limit(limit)).all()
    return [{"item_id": lab.item_id, "label": lab.label, "clean_text": text, "updated_at": lab.updated_at} for lab, text in rows]


# ---------------- độ đồng thuận ----------------

def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    """Cohen's kappa giữa hai người trên cùng các mục. None nếu không xác định (không có mục chung / chỉ một nhãn)."""
    n = len(a)
    if n == 0 or n != len(b):
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(a) | set(b)) / (n * n)
    return None if pe == 1 else round((po - pe) / (1 - pe), 4)


def _labels_by_item(s, task: str) -> tuple[dict[int, LabelItem], dict[int, dict[int, str]]]:
    items = {i.id: i for i in s.scalars(select(LabelItem).where(LabelItem.task == task))}
    by_item: dict[int, dict[int, str]] = defaultdict(dict)
    for lab in s.scalars(select(Label).where(Label.item_id.in_(list(items)))):
        by_item[lab.item_id][lab.user_id] = lab.label
    return items, by_item


def stats(s, task: str) -> dict:
    """Tiến độ từng người, kappa từng cặp trên phần chung, số mục vào được tập vàng / mâu thuẫn, nhãn nghi vấn."""
    _check_task(task)
    items, by_item = _labels_by_item(s, task)
    names = dict(s.execute(select(User.id, User.username)).all())
    people = sorted({u for labs in by_item.values() for u in labs} | {i.assigned_to for i in items.values() if i.assigned_to})
    annot = []
    for u in people:
        mine = {iid: labs[u] for iid, labs in by_item.items() if u in labs}
        visible = sum(_visible(i, u) for i in items.values())
        suspect = sum(1 for iid, lab in mine.items() if lab != SKIP and items[iid].model_label and items[iid].confidence
                      and items[iid].confidence >= SUSPECT_CONFIDENCE and lab != items[iid].model_label)
        annot.append({"username": names.get(u, f"#{u}"), "labeled": len(mine), "skipped": sum(v == SKIP for v in mine.values()),
                      "remaining": max(0, visible - len(mine)), "suspect": suspect,
                      "suspect_ratio": round(suspect / max(1, len(mine) - sum(v == SKIP for v in mine.values())), 4)})
    pairs = []
    for i, u in enumerate(people):
        for v in people[i + 1:]:
            common = [(labs[u], labs[v]) for iid, labs in by_item.items()
                      if u in labs and v in labs and SKIP not in (labs[u], labs[v])]
            if common:
                a, b = zip(*common)
                pairs.append({"a": names.get(u, f"#{u}"), "b": names.get(v, f"#{v}"), "n": len(common),
                              "agreement": round(sum(x == y for x, y in common) / len(common), 4), "kappa": cohen_kappa(list(a), list(b))})
    gold, conflicts = resolve(items, by_item)
    return {"task": task, "items": len(items), "by_mode": dict(Counter(i.mode for i in items.values())),
            "shared_items": sum(i.assigned_to is None for i in items.values()), "annotators": annot, "pairs": pairs,
            "gold": len(gold), "gold_by_label": dict(Counter(g["label"] for g in gold)), "conflicts": len(conflicts),
            "labels": LABELS[task]}


def resolve(items: dict[int, LabelItem], by_item: dict[int, dict[int, str]]) -> tuple[list[dict], list[int]]:
    """Nhãn vàng: mọi nhãn (bỏ "Bỏ qua") của một mục giống nhau. Mục có nhãn khác nhau = mâu thuẫn, không vào tập vàng."""
    gold, conflicts = [], []
    for iid, labs in by_item.items():
        vals = {v for v in labs.values() if v != SKIP}
        if len(vals) == 1:
            it = items[iid]
            gold.append({"raw_post_id": it.raw_post_id, "label": vals.pop(), "mode": it.mode, "n_labels": len(labs)})
        elif len(vals) > 1:
            conflicts.append(iid)
    return gold, conflicts


# ---------------- nhập / xuất CSV ----------------

def import_csv(s, task: str, text: str, user_id: int, by: str) -> dict:
    """Nhập nhãn gán ngoài (file từ label-queue hoặc cùng định dạng: raw_post_id, label[, clean_text]).
    Kiểm định file (security/import_check.py), rồi từng dòng: bình luận phải có thật và dùng được; nếu file có
    clean_text thì phải khớp CSDL (file bị sửa / nhầm file); mục đã giao cho người khác thì không nhận.
    Nhãn nhập luôn vào phần train (mode "import"), không bao giờ vào tập test."""
    _check_task(task)
    rows, report = check_csv(text, required={"raw_post_id", "label"}, allowed={"label": set(LABELS[task]) | {SKIP}},
                             int_cols={"raw_post_id"}, optional_blank={"label"})
    if report["errors"]:
        return report
    rejected = Counter(report["rejected"])
    ids = [r["raw_post_id"] for r in rows]
    posts = {pid: (txt, plat) for pid, txt, plat in s.execute(
        select(CleanPost.raw_post_id, CleanPost.clean_text, RawPost.platform).join(RawPost, RawPost.id == CleanPost.raw_post_id)
        .where(CleanPost.raw_post_id.in_(ids), CleanPost.lang == "vi", CleanPost.is_spam.is_(False),
               CleanPost.is_duplicate.is_(False)))}
    items = {i.raw_post_id: i for i in s.scalars(select(LabelItem).where(LabelItem.task == task, LabelItem.raw_post_id.in_(ids)))}
    seen, accepted, batch = set(), 0, f"{task}-import-{datetime.now():%Y%m%d-%H%M%S}"

    def reject(reason: str, line: int) -> None:
        rejected[reason] += 1
        if len(report["examples"]) < 20:
            report["examples"].append([line, reason])

    for line, r in enumerate(rows, start=2):
        pid = r["raw_post_id"]
        if pid in seen:
            reject("raw_post_id lặp trong file", line)
            continue
        seen.add(pid)
        if pid not in posts or posts[pid][1] == SIM_PLATFORM:
            reject("không có bình luận thật hợp lệ với raw_post_id này", line)
            continue
        if r.get("clean_text") and r["clean_text"].removeprefix("'") != posts[pid][0]:
            reject("clean_text khác CSDL (file bị sửa hoặc nhầm file)", line)
            continue
        item = items.get(pid)
        if item is None:
            item = LabelItem(task=task, raw_post_id=pid, batch=batch, mode="import", assigned_to=user_id, created_by=by)
            s.add(item)
            s.flush()
            items[pid] = item
        elif not _visible(item, user_id):
            reject("mục đã giao cho người khác", line)
            continue
        submit(s, item.id, user_id, r["label"], source="import")
        accepted += 1
    s.commit()
    report["accepted"], report["rejected"] = accepted, dict(rejected)
    return report


def export_queue(task: str, n: int = 200) -> tuple[str, dict]:
    """Xuất CSV câu mô hình phân vân nhất để gán ngoài (Excel), nhập lại bằng import_csv. Chỉ dữ liệu thật."""
    from models.sentiment.predict import load_selected

    pred = load_selected(task)
    if pred is None:
        raise RuntimeError(f"Chưa có mô hình được chọn cho {task}")
    with SessionLocal() as s:
        df = _candidates(s, task)
    if df.empty:
        raise RuntimeError("Không còn bình luận thật hợp lệ chưa gán nhãn")
    df["model_label"], df["confidence"], df["margin"] = _predict(pred, df["clean_text"].tolist())
    picked = _rank_active(df, n)
    out = df.loc[picked, ["raw_post_id", "category", "clean_text", "model_label", "confidence", "margin"]].copy()
    out["clean_text"] = out["clean_text"].map(neutralize)  # chặn CSV injection khi mở bằng Excel
    out["label"] = ""  # người gán điền nhãn vào đây (dùng đúng tên nhãn tiếng Việt của task)
    LABEL_DIR.mkdir(parents=True, exist_ok=True)
    path = LABEL_DIR / f"queue-{task}-{datetime.now():%Y%m%d-%H%M}.csv"
    out.to_csv(path, index=False, encoding="utf-8-sig")  # utf-8-sig: Excel mở đúng tiếng Việt
    info = {"task": task, "model": pred.run_code, "candidates": len(df), "exported": len(out),
            "median_margin_queue": float(out["margin"].median()), "median_margin_all": float(df["margin"].median()),
            "by_category": dict(Counter(out["category"].fillna("(không gắn)")))}
    return str(path), info


# ---------------- tập vàng ----------------

def _split_of(raw_post_id: int, modes: set[str], seed: int) -> str:
    if "random" in modes:  # mẫu ngẫu nhiên -> test (mẫu chủ động thiên về câu khó, đánh giá trên đó sẽ lệch)
        return "test"
    h = int(hashlib.sha1(f"{seed}:{raw_post_id}".encode()).hexdigest(), 16) % 10
    return "validation" if h == 0 else "train"


def build_gold(s, out_dir: Path | None = None, install: bool = False, seed: int = 42) -> dict:
    """Ghi tập MXH có nhãn thật (cùng định dạng tập giả lập: text, clean_text, sentiment, emotion, noise).
    Một bình luận có thể chỉ có nhãn của một task (task kia để trống - các bước huấn luyện/đánh giá bỏ dòng trống)."""
    from pipeline.datasets import SPLITS, validate
    from preprocessing.text import PIPELINE_VERSION

    out_dir = out_dir or GOLD_DIR
    per_task, kappas = {}, {}
    for task in LABELS:
        items, by_item = _labels_by_item(s, task)
        gold, conflicts = resolve(items, by_item)
        per_task[task] = gold
        kappas[task] = {"pairs": stats(s, task)["pairs"], "conflicts": len(conflicts)}
    merged: dict[int, dict] = defaultdict(lambda: {"sentiment": None, "emotion": None, "modes": set()})
    for task, gold in per_task.items():
        for g in gold:
            merged[g["raw_post_id"]][task] = g["label"]
            merged[g["raw_post_id"]]["modes"].add(g["mode"])
    if not merged:
        raise RuntimeError("Chưa có nhãn thống nhất nào - gán nhãn trước (trang Gán nhãn hoặc nhập CSV)")
    texts = dict(s.execute(select(CleanPost.raw_post_id, CleanPost.clean_text).where(CleanPost.raw_post_id.in_(list(merged)))).all())
    titles = dict(s.execute(select(RawPost.id, VideoMeta.title).join(
        VideoMeta, and_(VideoMeta.platform == RawPost.platform, VideoMeta.video_id == RawPost.video_id)
    ).where(RawPost.id.in_(list(merged)))).all())  # T-53: tiêu đề video để thử mô hình có ngữ cảnh sau này
    df = pd.DataFrame([{"raw_post_id": pid, "text": texts[pid], "clean_text": texts[pid], "sentiment": m["sentiment"],
                        "emotion": m["emotion"], "noise": "real", "video_title": titles.get(pid, ""), "split": _split_of(pid, m["modes"], seed)}
                       for pid, m in merged.items() if pid in texts])
    out_dir.mkdir(parents=True, exist_ok=True)
    digest, splits = hashlib.sha1(f"{PIPELINE_VERSION}|gold".encode()), {}
    for split in SPLITS:
        part = df[df["split"] == split].drop(columns="split").sort_values("raw_post_id").reset_index(drop=True)
        part.to_parquet(out_dir / f"{split}.parquet", index=False)
        digest.update(pd.util.hash_pandas_object(part[["clean_text", "sentiment", "emotion"]].astype(str), index=False).values.tobytes())
        splits[split] = {"rows": len(part), "labels": part["emotion"].dropna().value_counts().to_dict(),
                         "sentiment_labels": part["sentiment"].dropna().value_counts().to_dict()}
    warnings = [f"Tập test {task} chỉ có {n} câu - cần thêm đợt 'random' (đề xuất ≥ 300 câu)"
                for task, col in (("sentiment", "sentiment_labels"), ("emotion", "labels"))
                if (n := sum(splits["test"][col].values())) < 300]
    meta = {"name": "social", "title": "Bình luận MXH thật đã gán nhãn (T-16)", "source": "labeled", "synthetic": False,
            "version": digest.hexdigest()[:10], "preprocessing": PIPELINE_VERSION, "splits": splits,
            "agreement": kappas, "built_at": datetime.utcnow().isoformat(timespec="seconds"), "warnings": warnings,
            "split_rule": "mẫu 'random' -> test; mẫu 'active'/'import' -> train (10% validation theo băm raw_post_id)",
            "validation": {task: validate(out_dir, label_col=task) for task in LABELS}}
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    if install:
        meta["installed"] = install_gold(out_dir)
    return meta


def install_gold(src: Path) -> dict:
    """Thay data/datasets/social/ (tập dùng để chấm và chọn mô hình) bằng tập vàng; bản cũ chuyển sang social_backup-<thời điểm>/."""
    dst = DATASETS_DIR / "social"
    backup = None
    if dst.exists():
        backup = DATASETS_DIR / f"social_backup-{datetime.now():%Y%m%d-%H%M%S}"
        shutil.move(str(dst), str(backup))
    shutil.copytree(src, dst)
    return {"installed_to": str(dst), "backup": str(backup) if backup else None,
            "next": "python -m pipeline assess --all  (chấm lại mọi mô hình trên tập MXH thật và chọn lại)"}
