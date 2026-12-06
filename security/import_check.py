"""Kiểm định file dữ liệu trước khi nhập vào hệ thống (T-29: an toàn ML pipeline, chống đầu độc dữ liệu).

File từ bên ngoài (nhãn gán ngoài Excel, bộ dữ liệu bổ sung) có thể sai định dạng, quá lớn, bị sửa nội dung, chứa công thức
Excel (CSV injection) hoặc bị cài nhãn sai có chủ đích. Module này chỉ đọc CSV dạng văn bản - KHÔNG bao giờ nhận
pickle/joblib/parquet từ bên ngoài (pickle chạy mã khi nạp, xem security/integrity.py).

Dùng: rows, report = check_csv(text, required={"raw_post_id", "label"}, allowed={"label": {...}}, int_cols={"raw_post_id"})
- rows: các dòng hợp lệ (dict, giá trị đã strip)
- report: {"rows": n, "accepted": k, "rejected": {lý do: số dòng}, "examples": [(dòng, lý do)], "errors": [lỗi cả file]}
Nếu report["errors"] khác rỗng thì không nhận file nào cả.
"""
from __future__ import annotations

import csv
import io
from collections import Counter

MAX_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_ROWS = 20_000
MAX_CELL = 5_000  # ký tự / ô
FORMULA_PREFIX = ("=", "+", "-", "@", "\t", "\r")  # ô bắt đầu bằng các ký tự này -> Excel/LibreOffice chạy như công thức


def is_formula(value: str) -> bool:
    """CSV injection: ô mở bằng = + - @ (hoặc tab/CR) bị bảng tính hiểu là công thức (VD =HYPERLINK(...))."""
    return bool(value) and value.startswith(FORMULA_PREFIX) and not _is_number(value)


def _is_number(value: str) -> bool:
    try:
        float(value)
        return True
    except ValueError:
        return False


def neutralize(value: str) -> str:
    """Dùng khi XUẤT CSV: thêm ' trước ô có dạng công thức để bảng tính hiển thị như chữ."""
    return "'" + value if is_formula(value) else value


def check_csv(text: str, required: set[str], allowed: dict[str, set[str]] | None = None,
              int_cols: set[str] | None = None, optional_blank: set[str] | None = None) -> tuple[list[dict], dict]:
    """Kiểm tra cả file rồi từng dòng. optional_blank: cột được phép để trống (dòng trống cột đó bị bỏ qua, không tính lỗi)."""
    allowed, int_cols, optional_blank = allowed or {}, int_cols or set(), optional_blank or set()
    report: dict = {"rows": 0, "accepted": 0, "skipped_blank": 0, "rejected": {}, "examples": [], "errors": []}
    size = len(text.encode("utf-8"))
    if size > MAX_BYTES:
        report["errors"].append(f"File quá lớn: {size / 1e6:.1f} MB (tối đa {MAX_BYTES / 1e6:.0f} MB)")
        return [], report
    if "\x00" in text:
        report["errors"].append("File có ký tự NUL - không phải CSV văn bản (có thể là file nhị phân đổi đuôi)")
        return [], report
    text = text.lstrip("﻿")  # BOM của Excel (utf-8-sig)
    try:
        reader = csv.DictReader(io.StringIO(text))
        header = [h.strip() for h in (reader.fieldnames or [])]
    except csv.Error as e:
        report["errors"].append(f"Không đọc được CSV: {e}")
        return [], report
    missing = required - set(header)
    if missing:
        report["errors"].append(f"Thiếu cột bắt buộc: {', '.join(sorted(missing))} (có: {', '.join(header) or 'không có'})")
        return [], report
    if len(set(header)) != len(header):
        report["errors"].append("Tên cột bị trùng")
        return [], report

    rejected, rows = Counter(), []
    try:
        for i, raw in enumerate(reader, start=2):  # dòng 1 là tiêu đề
            report["rows"] += 1
            if report["rows"] > MAX_ROWS:
                report["errors"].append(f"Quá {MAX_ROWS} dòng")
                return [], report
            extra = None in raw  # DictReader dồn ô thừa (nhiều ô hơn tiêu đề) vào khóa None
            row = {k.strip(): (v or "").strip() for k, v in raw.items() if k is not None}
            reason = "dòng thừa cột" if extra else _row_problem(row, required, allowed, int_cols, optional_blank)
            if reason == "blank":
                report["skipped_blank"] += 1
                continue
            if reason:
                rejected[reason] += 1
                if len(report["examples"]) < 20:
                    report["examples"].append([i, reason])
                continue
            for c in int_cols:
                row[c] = int(row[c])
            rows.append(row)
    except csv.Error as e:
        report["errors"].append(f"CSV lỗi ở dòng {reader.line_num}: {e}")
        return [], report
    report["rejected"] = dict(rejected)
    report["accepted"] = len(rows)
    return rows, report


def _row_problem(row: dict, required: set[str], allowed: dict[str, set[str]], int_cols: set[str],
                 optional_blank: set[str]) -> str | None:
    if any(len(v) > MAX_CELL for v in row.values()):
        return "ô quá dài"
    for c in optional_blank:
        if not row.get(c):
            return "blank"
    for c in required:
        if not row.get(c):
            return f"cột {c} trống"
    for c, v in row.items():
        if c in required and is_formula(v):
            return f"cột {c} có dạng công thức (CSV injection)"
    for c in int_cols:
        if not row[c].isdigit():
            return f"cột {c} không phải số nguyên dương"
    for c, values in allowed.items():
        if row.get(c) not in values:
            return f"cột {c} có giá trị ngoài danh sách cho phép"
    return None
