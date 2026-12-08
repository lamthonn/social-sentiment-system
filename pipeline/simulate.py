"""Giả lập bình luận mạng xã hội có nhãn - dùng khi CSDL chưa có dữ liệu thật (T-16, T-34, T-42).

!!! DỮ LIỆU GIẢ: câu được ghép từ mẫu viết tay, không phản ánh phân phối bình luận thật.
Số liệu đo trên dữ liệu này chỉ để kiểm chứng cơ chế (pipeline chạy đúng, tiêu chí chọn mô hình,
phát hiện xu hướng), KHÔNG dùng làm kết quả độ chính xác của đề tài. Khi T-16 có nhãn thật,
ghi đè data/datasets/social/ bằng dữ liệu thật và chạy lại: python -m pipeline assess --all.

Sinh hai thứ:
1. data/datasets/social/{train,validation,test}.parquet - tập có nhãn (quan điểm + cảm xúc) cho
   huấn luyện thích nghi miền (--extra social) và đánh giá chung mọi mô hình (f1_social).
   Mẫu câu chia 2 kho không giao nhau: train/validation dùng kho A, test dùng kho B -> mô hình
   không thể đạt điểm cao chỉ nhờ thuộc lòng mẫu câu.
2. Luồng bình luận 21 ngày ghi vào bộ bảng DỰ ĐOÁN predict_raw_posts (platform='sim', xóa được; T-53:
   xu hướng/giám sát/Tổng quan chỉ đọc bộ dự đoán) qua đúng hợp đồng của
   collector: tác giả qua hash_identifier(), nội dung mã hóa (EncryptedText). Mỗi chủ đề cài sẵn
   một kiểu xu hướng để đối chiếu với bước trends. Nhãn gold: data/datasets/social/stream_gold.parquet.

Nhiễu cài vào: teencode (có loại bộ tiền xử lý không khôi phục được), bỏ dấu, emoji, kéo dài ký tự,
viết hoa, SĐT/email, @mention, mỉa mai, spam, tiếng Anh, bình luận trùng, 3% nhãn nhiễu (người gán sai).

Chạy: python -m pipeline simulate [--seed 42] [--days 21]     |   python -m pipeline simulate --purge
Sau đó: python -m pipeline clean --dataset predict && python -m pipeline predict && python -m pipeline trends
"""
from __future__ import annotations

import hashlib
import json
import random
import unicodedata
from datetime import datetime, timedelta

import pandas as pd

from pipeline import DATASETS_DIR, SIM_PLATFORM
from preprocessing.text import PIPELINE_VERSION, clean_text

SOCIAL_DIR = DATASETS_DIR / "social"
PLATFORM = SIM_PLATFORM
EMOTIONS = ["Vui vẻ", "Buồn bã", "Tức giận", "Ghê tởm", "Sợ hãi", "Ngạc nhiên", "Khác"]
EMO_TO_SENT = {"Vui vẻ": "Tích cực", "Buồn bã": "Tiêu cực", "Tức giận": "Tiêu cực", "Ghê tởm": "Tiêu cực",
               "Sợ hãi": "Tiêu cực", "Khác": "Trung tính"}  # Ngạc nhiên: theo từng câu (P/N)

# ---------- chủ đề: cụm danh từ + tỉ lệ cảm xúc + kiểu xu hướng cài sẵn ----------
# mix theo thứ tự EMOTIONS. "mix_recent" (nếu có): tỉ lệ trong 3 ngày cuối -> cài dịch chuyển cảm xúc.
TOPICS = {
    "giá vàng": {
        "trend": "Đang tăng",
        "aspects": ["giá vàng", "vàng SJC", "vàng nhẫn", "giá vàng hôm nay", "tiệm vàng", "chênh lệch mua bán vàng"],
        "mix": [0.15, 0.10, 0.20, 0.05, 0.15, 0.15, 0.20],
    },
    "giá xăng": {
        "trend": "Đang giảm",
        "aspects": ["giá xăng", "xăng RON95", "giá dầu diesel", "đợt điều chỉnh giá xăng", "cây xăng", "quỹ bình ổn xăng dầu"],
        "mix": [0.15, 0.10, 0.25, 0.05, 0.10, 0.10, 0.25],
    },
    "đội tuyển bóng đá": {
        "trend": "Ổn định",
        "aspects": ["đội tuyển", "tuyển Việt Nam", "trận đấu tối qua", "hàng thủ", "ban huấn luyện", "thủ môn đội nhà"],
        "mix": [0.35, 0.15, 0.15, 0.05, 0.03, 0.12, 0.15],
    },
    "bão lũ miền Trung": {
        "trend": "Mới nổi",
        "aspects": ["cơn bão", "lũ ở miền Trung", "bà con vùng lũ", "đợt cứu trợ", "mưa lớn kéo dài", "nước lên"],
        "mix": [0.05, 0.35, 0.10, 0.03, 0.30, 0.05, 0.12],
    },
    "điện thoại mới": {
        "trend": "Ổn định",
        "aspects": ["điện thoại mới", "bản Pro Max", "camera của máy", "pin máy", "giá bán máy mới", "màn hình máy"],
        "mix": [0.30, 0.05, 0.10, 0.10, 0.02, 0.20, 0.23],
    },
    "học phí đại học": {
        "trend": "Đang tăng",
        "aspects": ["học phí", "mức tăng học phí", "trường đại học", "học bổng", "sinh viên năm nhất", "chính sách học phí"],
        "mix": [0.20, 0.15, 0.15, 0.05, 0.10, 0.10, 0.25],
        "mix_recent": [0.05, 0.20, 0.35, 0.10, 0.15, 0.05, 0.10],
        "shift": "Tiêu cực hóa",
    },
}
# số bài/ngày theo kiểu xu hướng (ngày 0..days-1; 3 ngày cuối là "gần đây" của luật xu hướng)
PROFILES = {"Đang tăng": (8, 22), "Đang giảm": (20, 5), "Ổn định": (12, 12), "Mới nổi": (0, 25)}

# ---------- mẫu câu theo cảm xúc: (câu, quan điểm khi là Ngạc nhiên) - kho A (train) | kho B (test) ----------
P, N = "Tích cực", "Trung tính"
PHRASES = {
    "Vui vẻ": (
        ["{x} dạo này ổn ghê, vui thật sự", "thích {x} quá, quá tuyệt vời", "{x} như vậy là quá ổn rồi",
         "đỉnh thật, {x} làm mình hài lòng", "cảm ơn vì thông tin về {x}, rất hữu ích", "{x} lần này đáng khen",
         "nghe tin {x} mà mừng quá", "{x} tốt hơn mình nghĩ nhiều", "hạnh phúc ghê khi thấy {x} như này",
         "mình rất ưng {x}", "{x} xịn thật sự, ủng hộ hết mình", "tuyệt, {x} vượt mong đợi"],
        ["{x} quá đỉnh luôn", "vui quá trời, {x} ngon lành", "{x} hay lắm, phải khen", "ủng hộ {x} nha",
         "{x} làm tốt quá, cảm ơn nhiều", "mừng cho {x}, chúc mừng", "{x} chất lượng xứng đáng",
         "ưng cái bụng với {x}", "{x} đáng đồng tiền, hài lòng", "yêu {x} ghê",
         "thấy {x} vậy là yên tâm rồi, tuyệt", "quá tốt, {x} hơn hẳn trước"],
    ),
    "Buồn bã": (
        ["buồn thật, {x} chẳng như mong đợi", "nhìn {x} mà thấy nản", "{x} vậy thì tiếc quá", "thất vọng về {x} ghê",
         "chán, {x} ngày càng tệ", "đau lòng khi thấy {x} như vậy", "{x} làm mình buồn cả ngày", "tội nghiệp, {x} khổ quá",
         "thôi xong, {x} hết hy vọng rồi", "{x} như này thì buồn lắm", "tâm trạng tụt hẳn vì {x}", "{x} khiến mình rơi nước mắt"],
        ["{x} thế này buồn ghê", "thương quá, {x} vất vả thật", "nản với {x} lắm rồi", "tiếc cho {x} quá",
         "{x} hụt hẫng ghê", "đọc tin {x} mà buồn", "{x} làm mình thấy chán nản", "khóc mất, {x} sao vậy",
         "{x} chẳng còn như xưa, buồn", "{x} thật đáng tiếc", "thấy {x} mà lòng nặng trĩu", "{x} buồn thiu"],
    ),
    "Tức giận": (
        ["bực mình với {x} thật sự", "{x} kiểu gì vậy, tức không chịu được", "{x} quá đáng lắm rồi", "phẫn nộ vì {x}",
         "{x} làm ăn như vậy mà cũng được", "điên mất với {x}", "{x} vô lý hết sức, ai chịu nổi", "giận sôi máu vì {x}",
         "{x} lừa người dân à", "bức xúc với {x} ghê", "{x} cứ tăng hoài, bực ghê", "không chấp nhận được {x}"],
        ["tức thật, {x} quá vô lý", "{x} như vậy là quá đáng", "ức chế với {x} lắm", "{x} làm người ta điên lên",
         "{x} coi thường người dân", "bực {x} kinh khủng", "{x} kiểu này ai mà chịu", "quá bức xúc với {x}",
         "{x} vô trách nhiệm", "nổi điên với {x}", "{x} chẳng ra gì, tức", "phản đối {x} kịch liệt"],
    ),
    "Ghê tởm": (
        ["{x} kinh tởm thật", "nhìn {x} mà muốn ói", "{x} bẩn thỉu hết chỗ nói", "ghê tởm cái kiểu {x}", "{x} rác rưởi",
         "{x} đáng khinh", "thấy {x} mà gớm", "{x} tởm lợm", "{x} hãm thật sự", "{x} mất dạy quá",
         "chẳng ra thể thống gì, {x} nhục", "{x} lố bịch hết sức"],
        ["{x} ghê quá", "{x} nhảm nhí kinh khủng", "{x} thấy mà phát tởm", "{x} vô văn hóa", "gớm, {x} nhìn chịu không nổi",
         "{x} rẻ rách", "khinh {x} thật", "{x} bỉ ổi", "{x} nhục nhã", "{x} kệch cỡm", "{x} dơ dáy", "{x} trơ trẽn ghê"],
    ),
    "Sợ hãi": (
        ["lo quá, {x} thế này thì sao sống", "sợ thật, {x} đáng lo", "{x} làm mình hoảng", "{x} kiểu này mà lo sốt vó",
         "run hết cả người vì {x}", "{x} đáng sợ ghê", "hoang mang vì {x}", "lo lắng về {x} quá", "{x} khiến cả nhà lo",
         "{x} mà tiếp tục thì chết mất", "sợ {x} lắm rồi", "{x} làm mình mất ngủ"],
        ["{x} nghe mà sợ", "lo ghê, {x} không biết tới đâu", "hoảng với {x} luôn", "{x} khiến mọi người bất an",
         "{x} đáng lo ngại thật", "nơm nớp lo vì {x}", "{x} làm mình sợ hãi", "{x} nghe mà rùng mình", "lo cho {x} quá trời",
         "{x} mà vậy thì toang", "thấp thỏm vì {x}", "ám ảnh với {x}"],
    ),
    "Ngạc nhiên": (
        [("ủa {x} thật hả, bất ngờ ghê", N), ("không ngờ {x} lại tốt vậy", P), ("wow {x} luôn á", P),
         ("{x} gì mà bất ngờ thế", N), ("bất ngờ với {x} thật", N), ("trời ơi {x} hay quá không ngờ", P),
         ("{x} vậy mà cũng được hả", N), ("sốc nhẹ với {x}", N), ("thật không thể tin {x} lại như vậy", N),
         ("ơ {x} đổi nhanh thế", N), ("bất ngờ nhưng vui vì {x}", P), ("{x} làm mình ngỡ ngàng", N)],
        [("{x} thật luôn hả trời", N), ("không thể tin nổi {x}", N), ("ôi {x} xịn bất ngờ", P), ("{x} gây bất ngờ lớn", N),
         ("ngạc nhiên ghê với {x}", N), ("{x} sao mà nhanh vậy", N), ("ủa alo {x} là sao", N),
         ("bất ngờ quá, {x} tốt hơn hẳn", P), ("{x} khác hẳn mình tưởng", N), ("woa {x} đỉnh không ngờ", P),
         ("trời, {x} thật à", N), ("{x} làm cả nhà sửng sốt", N)],
    ),
    "Khác": (
        ["cho mình hỏi {x} hiện giờ thế nào", "{x} cập nhật ở đâu vậy mọi người", "ai biết {x} chỉ mình với",
         "{x} hôm nay ra sao rồi", "theo dõi {x} để biết thêm", "{x} chắc phải chờ thêm", "mình đang tìm hiểu về {x}",
         "có ai cùng quan tâm {x} không", "{x} thì tùy mỗi người", "lưu lại tin {x} để xem sau",
         "{x} được công bố lúc mấy giờ", "nghe nói {x} sắp có thay đổi"],
        ["{x} giờ là bao nhiêu vậy", "ai có thông tin {x} không", "{x} mai mới rõ", "hóng tin {x}",
         "cho hỏi {x} áp dụng từ khi nào", "{x} thì cũng bình thường", "mình chưa rõ về {x} lắm", "đang chờ {x}",
         "{x} chắc còn tùy", "có ai theo dõi {x} chưa", "{x} cập nhật liên tục nhé", "đánh dấu tin {x}"],
    ),
}
# mỉa mai: câu bề mặt tích cực, nhãn thật Tức giận/Tiêu cực
SARCASM = (
    ["hay ghê, {x} cứ thế mà làm tiếp đi 🙂", "quá tuyệt vời luôn, {x} giỏi thật đấy 🙃", "đỉnh thật sự, {x} làm khổ dân giỏi ghê"],
    ["giỏi quá ha, {x} đỉnh của chóp 🙂", "cảm ơn {x} nhiều nha, đúng là hết nói 🙃", "tuyệt vời, {x} cứ vậy mà phát huy"],
)
OPENERS = ["", "", "", "", "thật sự là ", "nói thật ", "mọi người ơi ", "haizz ", "ad ơi ", "trời ơi "]
CLOSERS = ["", "", "", "", " nhé", " mọi người", " luôn", " thật sự", " ạ", " các bác ạ"]
EMOJI = {"Vui vẻ": "😂😍👍🥰😁🎉", "Buồn bã": "😢😭💔😞", "Tức giận": "😡🤬😤👎", "Ghê tởm": "🤮🤢🙄😒",
         "Sợ hãi": "😱😨😰", "Ngạc nhiên": "😮😲🤯😳", "Khác": "🤔👀"}
# teencode bộ tiền xử lý khôi phục được (có trong preprocessing.text.TEENCODE) ...
TEEN_OK = {"không": ["ko", "k", "hok"], "được": ["dc", "đc"], "gì": ["j"], "với": ["vs"], "mọi người": ["mn", "mng"],
           "quá": ["wá", "qá"], "biết": ["bik", "bít"], "luôn": ["lun"], "thích": ["thik"], "vậy": ["z"], "mình": ["mk", "mik"]}
# ... và loại KHÔNG có trong từ điển (đo được bộ tiền xử lý còn sót gì - T-41)
TEEN_HARD = {"không": ["khum", "hem"], "buồn": ["bùn"], "thương": ["thw"], "người": ["ngừi"], "thật": ["thiệt"],
             "ghê": ["ghia"], "lắm": ["lém"], "chán": ["chớn"], "tức": ["tứk"]}
SPAM = ["Kiếm tiền online việc nhẹ lương cao, inbox zalo {phone} để nhận việc",
        "SALE SỐC giảm giá 50% hôm nay, đặt hàng tại https://bit.ly/{code} nhé",
        "Ai cần vay tiền nhanh liên hệ {phone}, link đăng ký https://vay-{code}.top",
        "Mua ngay khóa học kiếm tiền {code}, ib mình nha https://t.me/{code}",
        "freeship toàn quốc, order ngay kẻo lỡ"]  # câu cuối: spam không có link/SĐT -> bộ lọc dễ sót
ENGLISH = ["so expensive, cannot believe it", "great video, thanks for sharing", "who is watching this in 2026?",
           "this is crazy lol", "first comment!", "nice analysis, very helpful"]


def _strip_diacritics(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return unicodedata.normalize("NFC", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def _swap_words(text: str, table: dict, rng: random.Random, p: float) -> tuple[str, bool]:
    changed = False
    for word, subs in table.items():
        if word in text and rng.random() < p:
            text = text.replace(word, rng.choice(subs))
            changed = True
    return text, changed


def _phone(rng: random.Random) -> str:
    return "09" + "".join(str(rng.randint(0, 9)) for _ in range(8))


class Generator:
    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)

    def comment(self, topic: str, pool: int, mix: list[float] | None = None) -> dict:
        """Một bình luận có nhãn. pool: 0 = kho mẫu A (train/validation), 1 = kho B (test/luồng)."""
        rng, cfg = self.rng, TOPICS[topic]
        emotion = rng.choices(EMOTIONS, weights=mix or cfg["mix"])[0]
        tags = []
        if emotion == "Tức giận" and rng.random() < 0.12:
            template, sentiment = rng.choice(SARCASM[pool]), "Tiêu cực"
            tags.append("sarcasm")
        else:
            item = rng.choice(PHRASES[emotion][pool])
            template, sentiment = item if isinstance(item, tuple) else (item, EMO_TO_SENT[emotion])
        text = rng.choice(OPENERS) + template.format(x=rng.choice(cfg["aspects"])) + rng.choice(CLOSERS)
        # ---- nhiễu kiểu MXH ----
        text, ch = _swap_words(text, TEEN_OK, rng, 0.35)
        if ch:
            tags.append("teencode")
        if rng.random() < 0.25:
            text, ch = _swap_words(text, TEEN_HARD, rng, 0.7)
            if ch:
                tags.append("teencode_hard")
        if rng.random() < 0.12:
            text = _strip_diacritics(text)
            tags.append("no_diacritics")
        if rng.random() < 0.10:
            words = text.split()
            i = rng.randrange(len(words))
            if words[i][-1].isalpha():
                words[i] += words[i][-1] * rng.randint(2, 4)
                text = " ".join(words)
                tags.append("repeat")
        if rng.random() < 0.40:
            text += " " + rng.choice(EMOJI[emotion]) * rng.randint(1, 3)
            tags.append("emoji")
        if rng.random() < 0.05:
            text = text.upper()
            tags.append("caps")
        if rng.random() < 0.05:
            text = f"@nguoidung{rng.randint(10, 9999)} " + text
            tags.append("mention")
        if rng.random() < 0.04:
            text += rng.choice([f" ai cần hỏi thêm gọi mình {_phone(rng)}", f" mail mình: ban{rng.randint(1, 999)}@gmail.com"])
            tags.append("pii")
        if rng.random() < 0.03:  # người gán nhãn sai (nhãn nhiễu) - đặt trần độ chính xác < 100%
            emotion = rng.choice([e for e in EMOTIONS if e != emotion])
            sentiment = EMO_TO_SENT.get(emotion) or rng.choice([P, N])
            tags.append("label_noise")
        return {"text": text, "topic": topic, "sentiment": sentiment, "emotion": emotion, "noise": ",".join(tags) or "clean"}

    def dataset(self, n: int, pool: int) -> pd.DataFrame:
        topics = list(TOPICS)
        rows = [self.comment(topics[i % len(topics)], pool) for i in range(n)]
        df = pd.DataFrame(rows)
        df["clean_text"] = df["text"].map(lambda t: clean_text(t).text)
        return df[df["clean_text"].str.len() > 0].reset_index(drop=True)

    def stream(self, days: int, now: datetime) -> list[dict]:
        """Luồng bình luận theo ngày cho mỗi chủ đề; thêm spam, tiếng Anh, bài trùng."""
        rng = self.rng
        start = datetime(now.year, now.month, now.day) - timedelta(days=days - 1)
        posts = []
        for topic, cfg in TOPICS.items():
            before, recent = PROFILES[cfg["trend"]]
            for d in range(days):
                is_recent = d >= days - 3
                n = recent if is_recent else before
                n = max(0, round(n * rng.uniform(0.8, 1.2)))
                mix = cfg.get("mix_recent") if is_recent else None
                for _ in range(n):
                    c = self.comment(topic, 1, mix)
                    c["kind"] = "normal"
                    c["posted_at"] = min(start + timedelta(days=d, seconds=rng.randint(0, 86399)), now - timedelta(minutes=1))
                    posts.append(c)
        extra = []
        for p in rng.sample(posts, k=len(posts) // 50):  # ~2% đăng lại y nguyên
            extra.append({**p, "kind": "duplicate", "posted_at": min(p["posted_at"] + timedelta(minutes=rng.randint(1, 600)), now)})
        topics = list(TOPICS)
        for _ in range(len(posts) // 25):  # ~4% spam
            t = rng.choice(SPAM).format(phone=_phone(rng), code="".join(rng.choices("abcdefgh123", k=6)))
            extra.append({"text": t, "topic": rng.choice(topics), "sentiment": None, "emotion": None, "noise": "spam", "kind": "spam",
                          "posted_at": start + timedelta(days=rng.randrange(days), seconds=rng.randint(0, 86399))})
        for _ in range(len(posts) // 50):  # ~2% tiếng Anh
            extra.append({"text": rng.choice(ENGLISH), "topic": rng.choice(topics), "sentiment": None, "emotion": None,
                          "noise": "english", "kind": "english",
                          "posted_at": start + timedelta(days=rng.randrange(days), seconds=rng.randint(0, 86399))})
        out = posts + extra
        for p in out:
            p["posted_at"] = min(p["posted_at"], now - timedelta(minutes=1))
        rng.shuffle(out)
        return out


def _validate_social() -> dict:
    """Cùng các kiểm tra dữ liệu huấn luyện như UIT (T-29), cho cả 2 cột nhãn."""
    from pipeline.datasets import validate
    return {task: validate(SOCIAL_DIR, label_col=col) for task, col in (("sentiment", "sentiment"), ("emotion", "emotion"))}


def purge() -> int:
    """Xóa dữ liệu giả lập ở CẢ HAI bộ bảng (bộ train còn bản cũ ghi trước T-53). Trả về số bài đã xóa."""
    from sqlalchemy import delete, select

    from storage import datasets
    from storage.database import SessionLocal
    n = 0
    with SessionLocal() as s:
        for ds in (datasets.PREDICT, datasets.TRAIN):
            ids = select(ds.RawPost.id).where(ds.RawPost.platform == PLATFORM)
            s.execute(delete(ds.AnalysisResult).where(ds.AnalysisResult.raw_post_id.in_(ids)))
            s.execute(delete(ds.CleanPost).where(ds.CleanPost.raw_post_id.in_(ids)))
            n += s.execute(delete(ds.RawPost).where(ds.RawPost.platform == PLATFORM)).rowcount
        s.commit()
    return n


def move_to_predict() -> int:
    """T-53: chuyển luồng giả lập đã ghi vào bộ TRAIN trước T-53 sang bộ DỰ ĐOÁN (giữ nguyên nội dung đã mã hóa,
    tác giả đã băm, thời gian), không sinh lại nên tập data/datasets/social/ không đổi. Bản làm sạch và kết quả dự đoán
    cũ bị bỏ - chạy lại: clean --dataset predict, predict, trends. Trả về số bài đã chuyển."""
    from sqlalchemy import text

    from storage.database import SessionLocal
    cols = "platform, post_id, author_hash, content, category, posted_at, collected_at, video_id, parent_id, like_count, reply_count"
    with SessionLocal() as s:
        ids = "SELECT id FROM raw_posts WHERE platform = :p"
        n = s.execute(text(f"INSERT INTO predict_raw_posts ({cols}) SELECT {cols} FROM raw_posts WHERE platform = :p "
                           "ON CONFLICT (platform, post_id) DO NOTHING"), {"p": PLATFORM}).rowcount
        s.execute(text(f"DELETE FROM analysis_results WHERE raw_post_id IN ({ids})"), {"p": PLATFORM})
        s.execute(text(f"DELETE FROM clean_posts WHERE raw_post_id IN ({ids})"), {"p": PLATFORM})
        s.execute(text("DELETE FROM raw_posts WHERE platform = :p"), {"p": PLATFORM})
        s.commit()
    return n


def run(seed: int = 42, days: int = 21,sizes: tuple[int, int, int] = (3000, 600, 1500)) -> dict:
    from security.anonymize import hash_identifier
    from storage.database import SessionLocal
    from storage.datasets import PREDICT

    RawPost = PREDICT.RawPost  # luồng giả lập là dữ liệu để DỰ ĐOÁN (menu 2), không phải dữ liệu huấn luyện

    gen = Generator(seed)
    SOCIAL_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1(f"{PIPELINE_VERSION}|seed={seed}".encode())
    stats = {}
    for split, n, pool in (("train", sizes[0], 0), ("validation", sizes[1], 0), ("test", sizes[2], 1)):
        df = gen.dataset(n, pool)
        df.to_parquet(SOCIAL_DIR / f"{split}.parquet", index=False)
        digest.update(pd.util.hash_pandas_object(df[["clean_text", "sentiment", "emotion"]], index=False).values.tobytes())
        stats[split] = {"rows": len(df), "labels": df["emotion"].value_counts().to_dict(),
                        "sentiment_labels": df["sentiment"].value_counts().to_dict(),
                        "noise": pd.Series(df["noise"].str.split(",").sum()).value_counts().to_dict()}

    now = datetime.utcnow()
    stream = gen.stream(days, now)
    removed = purge()
    authors = [f"sim-user-{i}" for i in range(600)]
    weights = [1 / (i + 1) ** 0.8 for i in range(len(authors))]  # vài người bình luận rất nhiều (giống MXH thật)
    gold = []
    with SessionLocal() as s:
        last_author = {}
        for i, p in enumerate(stream):
            key = (p["text"], p["topic"])
            # bài trùng: cùng tác giả với bài gốc (định nghĩa trùng của bước clean)
            author = last_author.get(key) if p["kind"] == "duplicate" else gen.rng.choices(authors, weights=weights)[0]
            author = author or gen.rng.choices(authors, weights=weights)[0]
            last_author.setdefault(key, author)
            post_id = f"sim-{seed}-{i:06d}"
            s.add(RawPost(platform=PLATFORM, post_id=post_id, author_hash=hash_identifier(author), content=p["text"],
                          category=p["topic"], posted_at=p["posted_at"],
                          collected_at=min(p["posted_at"] + timedelta(minutes=gen.rng.randint(5, 180)), now)))
            gold.append({"post_id": post_id, "topic": p["topic"], "kind": p["kind"], "sentiment": p["sentiment"],
                         "emotion": p["emotion"], "noise": p["noise"], "day": p["posted_at"].date().isoformat()})
        s.commit()
    pd.DataFrame(gold).to_parquet(SOCIAL_DIR / "stream_gold.parquet", index=False)

    meta = {"name": "social", "title": "Bình luận MXH GIẢ LẬP (chưa có nhãn thật - xem pipeline/simulate.py)",
            "source": "synthetic", "synthetic": True, "seed": seed, "version": digest.hexdigest()[:10],
            "preprocessing": PIPELINE_VERSION, "splits": stats,
            "template_split": "train/validation: kho mẫu A; test + luồng CSDL: kho mẫu B (không giao nhau)",
            "stream": {"days": days, "posts": len(stream), "kinds": pd.Series([p["kind"] for p in stream]).value_counts().to_dict(),
                       "replaced_previous": removed, "generated_at": now.isoformat(timespec="seconds")},
            "planted_trends": {t: c["trend"] for t, c in TOPICS.items()},
            "planted_shifts": {t: c.get("shift", "Ổn định") for t, c in TOPICS.items()},
            "validation": _validate_social()}
    (SOCIAL_DIR / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta
