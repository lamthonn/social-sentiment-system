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
