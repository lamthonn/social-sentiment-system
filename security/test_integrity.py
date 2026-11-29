"""Kiểm thử niêm phong artifact mô hình (T-29). Chạy: python -m pytest security/test_integrity.py"""
import json

import pytest

from security.integrity import MANIFEST, ArtifactTampered, seal, verify


def _artifact(tmp_path):
    d = tmp_path / "run"
    (d / "sub").mkdir(parents=True)
    (d / "model.joblib").write_bytes(b"weights-v1")
    (d / "sub" / "vocab.json").write_text('{"a": 1}', encoding="utf-8")
    (d / "run.json").write_text("{}", encoding="utf-8")
    return d


def test_seal_then_verify_ok(tmp_path):
    d = _artifact(tmp_path)
    digest = seal(d)
    assert len(digest) == 64 and (d / MANIFEST).exists()
    verify(d, digest)


def test_tampered_file_is_rejected_and_named(tmp_path):
    d = _artifact(tmp_path)
    digest = seal(d)
    (d / "model.joblib").write_bytes(b"weights-v1-with-backdoor")
    with pytest.raises(ArtifactTampered, match="model.joblib"):
        verify(d, digest)


def test_added_file_is_rejected(tmp_path):
    d = _artifact(tmp_path)
    digest = seal(d)
    (d / "evil.pkl").write_bytes(b"x")
    with pytest.raises(ArtifactTampered):
        verify(d, digest)


def test_rewriting_manifest_on_disk_does_not_help(tmp_path):
    """Kẻ tấn công sửa file rồi tính lại manifest.json trên đĩa: vẫn bị chặn vì digest nằm trong CSDL."""
    d = _artifact(tmp_path)
    digest = seal(d)
    (d / "model.joblib").write_bytes(b"evil")
    seal(d)  # ghi đè manifest.json khớp với file đã sửa
    with pytest.raises(ArtifactTampered):
        verify(d, digest)


def test_run_json_and_unsealed(tmp_path):
    d = _artifact(tmp_path)
    digest = seal(d)
    (d / "run.json").write_text(json.dumps({"note": "sửa bản ghi kết quả"}), encoding="utf-8")
    verify(d, digest)  # run.json không được nạp khi dự đoán -> không tính
    with pytest.raises(ArtifactTampered, match="chưa niêm phong"):
        verify(d, None)
