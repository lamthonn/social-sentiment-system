"""Kiểm thử phần kiểm tra gói mô hình (models/sentiment/bundle.py) - không cần CSDL."""
import hashlib
import hmac
import json
import zipfile

import pytest

from config.settings import settings
from models.sentiment import bundle

KEY = "k" * 40
CODE = "sentiment-tfidf-lr-v9-20261207-1200"


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setattr(settings, "model_signing_key", KEY)


def _make(tmp_path, files=None, extra=None, key=KEY, tamper=False, code=CODE):
    files = files or {"model.joblib": b"pickle-bytes", "run.json": b"{}"}
    meta = {"format": bundle.FORMAT, "runs": [{"run_code": code, "files": {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}}]}
    payload = json.dumps(meta, sort_keys=True).encode()
    sig = hmac.new(key.encode(), payload, hashlib.sha256).hexdigest()
    path = tmp_path / "x.sssmodel"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("bundle.json", payload.replace(b"tfidf", b"tfidX") if tamper else payload)
        z.writestr("bundle.sig", sig)
        for n, b in files.items():
            z.writestr(f"runs/{code}/{n}", b)
        for n, b in (extra or {}).items():
            z.writestr(n, b)
    return path


def test_accepts_correctly_signed_bundle(tmp_path):
    meta = bundle.read_verified(_make(tmp_path))
    assert meta["runs"][0]["run_code"] == CODE


def test_rejects_wrong_key_and_tampered_manifest(tmp_path):
    with pytest.raises(bundle.BundleError, match="Chữ ký"):
        bundle.read_verified(_make(tmp_path, key="x" * 40))
    with pytest.raises(bundle.BundleError, match="Chữ ký"):
        bundle.read_verified(_make(tmp_path, tamper=True))


def test_rejects_unsigned_extra_files_and_bad_names(tmp_path):
    with pytest.raises(bundle.BundleError, match="ngoài danh sách"):
        bundle.read_verified(_make(tmp_path, extra={"runs/../../evil.py": b"x"}))
    with pytest.raises(bundle.BundleError, match="không được phép"):
        bundle.read_verified(_make(tmp_path, files={"payload.pkl": b"x"}))
    with pytest.raises(bundle.BundleError, match="Tên lần huấn luyện"):
        bundle.read_verified(_make(tmp_path, code="../../etc"))


def test_requires_signing_key(tmp_path, monkeypatch):
    path = _make(tmp_path)
    monkeypatch.setattr(settings, "model_signing_key", "")
    with pytest.raises(bundle.BundleError, match="MODEL_SIGNING_KEY"):
        bundle.read_verified(path)


def test_not_a_zip(tmp_path):
    p = tmp_path / "x.sssmodel"
    p.write_bytes(b"not a zip")
    with pytest.raises(bundle.BundleError, match="Không phải gói"):
        bundle.read_verified(p)


def test_corrupted_bytes_are_bundle_error_not_crash(tmp_path):
    path = _make(tmp_path)
    data = bytearray(path.read_bytes())
    i = data.find(b'"format"')
    data[i + 2] ^= 1  # sửa bundle.json ngay trong zip -> sai CRC khi đọc (nội dung file model được kiểm SHA-256 lúc nhập)
    path.write_bytes(bytes(data))
    with pytest.raises(bundle.BundleError):
        bundle.read_verified(path)


def test_upload_ranges_merge_and_detect_gaps(tmp_path):
    """(T-57) Phần đã nhận được gộp đúng (kể cả gửi trùng, gửi lệch thứ tự) để biết gói đủ hay còn thiếu."""
    from api.app_routes import _received
    (tmp_path / "parts").mkdir()
    for name in ("16-8", "0-8", "4-8", ".24-8.tmp", "40-8"):  # 4-8 chồng lên 0-8 (gửi lại với vị trí lệch)
        (tmp_path / "parts" / name).touch()
    assert _received(tmp_path) == [[0, 12], [16, 24], [40, 48]]  # thiếu 12..16 và 24..40; file .tmp (chưa ghi xong) không tính


def test_export_routes_admin_only_and_safe_names():
    """(Nam, T-58) Đóng gói / tải gói chỉ quản trị; tên gói không cho đi ra ngoài data/exports/."""
    import re

    from api.app_routes import EXPORT_NAME_RE
    from api.security_mw import required_role

    for method, path in [("GET", "/models/exports"), ("POST", "/models/exports"),
                         ("GET", "/models/exports/models-20261208-2205.sssmodel"),
                         ("DELETE", "/models/exports/models-20261208-2205.sssmodel"),
                         ("GET", "/models/exports/models-20261208-2205.sssmodel/info")]:
        assert required_role(method, path) == (True, "admin"), (method, path)
    assert required_role("GET", "/dashboard/models") == (True, "viewer")
    assert re.match(EXPORT_NAME_RE, "sentiment-visobert-v2-20261118-2308.sssmodel")
    for bad in ["../x.sssmodel", "a/b.sssmodel", "x.zip", "x.sssmodel.part", ""]:
        assert not re.match(EXPORT_NAME_RE, bad), bad
