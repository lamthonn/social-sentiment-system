"""Kiểm thử kiểm định file CSV trước khi nhập (security/import_check.py)."""
from security.import_check import MAX_BYTES, check_csv, is_formula, neutralize

REQ, ALLOWED = {"raw_post_id", "label"}, {"label": {"Tích cực", "Tiêu cực", "Bỏ qua"}}


def _check(text: str):
    return check_csv(text, required=REQ, allowed=ALLOWED, int_cols={"raw_post_id"}, optional_blank={"label"})


def test_accepts_valid_rows_and_skips_blank_labels():
    rows, rep = _check("﻿raw_post_id,label,clean_text\n1,Tích cực,hay quá\n2,,chưa gán\n3,Tiêu cực,tệ\n")
    assert rep["errors"] == [] and rep["accepted"] == 2 and rep["skipped_blank"] == 1
    assert rows[0] == {"raw_post_id": 1, "label": "Tích cực", "clean_text": "hay quá"}


def test_rejects_formula_unknown_label_bad_id_and_extra_cells():
    rows, rep = _check("raw_post_id,label\n=1+1,Tích cực\n2,Vui vẻ\nabc,Tích cực\n4,Tích cực,thừa\n5,@SUM(A1),\n")
    assert rows == []
    reasons = " | ".join(rep["rejected"])
    assert "công thức" in reasons and "ngoài danh sách" in reasons and "số nguyên" in reasons and "thừa cột" in reasons


def test_file_level_errors_reject_everything():
    assert _check("label\nTích cực\n")[1]["errors"]  # thiếu cột
    assert _check("raw_post_id,label\n1,Tích cực\x00\n")[1]["errors"]  # ký tự nhị phân
    assert _check("raw_post_id,label,label\n1,a,b\n")[1]["errors"]  # cột trùng
    big = "raw_post_id,label\n" + "1,Tích cực\n" * (MAX_BYTES // 10)
    assert _check(big)[1]["errors"]


def test_formula_detection_and_neutralize():
    assert is_formula("=HYPERLINK(\"x\")") and is_formula("@cmd") and is_formula("-2+3")
    assert not is_formula("-5") and not is_formula("hay") and not is_formula("")
    assert neutralize("=1+1") == "'=1+1" and neutralize("bình thường") == "bình thường"
