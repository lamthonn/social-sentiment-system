"""Toàn vẹn artifact mô hình (T-29, Model Validation).

Vì sao cần: artifact được nạp bằng joblib (pickle) và torch/transformers. Ai sửa được thư mục
data/models/ là có thể cài mã chạy khi nạp (pickle) hoặc tráo trọng số (cửa hậu, đầu độc).
Cách làm:
  1. Khi huấn luyện xong: tính SHA-256 từng file trong thư mục artifact -> manifest.json.
     Mã băm của manifest (digest) được lưu trong CSDL (model_runs.artifact_digest), tách khỏi
     hệ thống file: kẻ sửa được file mà không sửa được CSDL thì không qua được bước kiểm tra.
  2. Trước khi nạp: tính lại digest; lệch với CSDL -> từ chối nạp (ArtifactTampered).
Mô hình huấn luyện trước khi có cơ chế này được niêm phong một lần (tin ở lần đầu):
  python -m security.integrity seal      # niêm phong các lần huấn luyện chưa có digest
  python -m security.integrity verify    # kiểm tra tất cả
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

MANIFEST = "manifest.json"
# run.json là bản ghi kết quả (không nạp khi dự đoán); manifest tự nó không tính vào chính nó
_SKIP = {MANIFEST, "run.json"}


class ArtifactTampered(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(artifact_dir: Path) -> dict[str, str]:
    files = sorted(p for p in artifact_dir.rglob("*") if p.is_file() and p.name not in _SKIP)
    if not files:
        raise FileNotFoundError(f"Thư mục artifact rỗng: {artifact_dir}")
    return {p.relative_to(artifact_dir).as_posix(): _sha256(p) for p in files}


def manifest_digest(manifest: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()


def seal(artifact_dir: Path) -> str:
    """Ghi manifest.json, trả về digest để lưu vào CSDL."""
    manifest = build_manifest(artifact_dir)
    (artifact_dir / MANIFEST).write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    return manifest_digest(manifest)


def verify(artifact_dir: Path, expected_digest: str | None) -> None:
    """Tính lại từ file thật (không tin manifest.json trên đĩa); lệch -> ArtifactTampered."""
    if not expected_digest:
        raise ArtifactTampered(f"{artifact_dir.name}: chưa niêm phong (artifact_digest trống) - chạy: python -m security.integrity seal")
    actual = build_manifest(artifact_dir)
    if manifest_digest(actual) == expected_digest:
        return
    detail = ""
    stored = artifact_dir / MANIFEST
    if stored.exists():  # chỉ để báo file nào lệch; quyết định vẫn dựa trên digest trong CSDL
        old = json.loads(stored.read_text(encoding="utf-8"))
        changed = sorted(k for k in set(old) | set(actual) if old.get(k) != actual.get(k))
        detail = f" - file khác so với lúc niêm phong: {', '.join(changed[:5])}"
    raise ArtifactTampered(f"{artifact_dir.name}: artifact không khớp mã băm đã lưu, từ chối nạp{detail}")


def _cli() -> None:
    from sqlalchemy import select

    from pipeline import ROOT
    from storage.database import SessionLocal
    from storage.models import ModelRun

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd not in ("seal", "verify"):
        sys.exit("Dùng: python -m security.integrity seal|verify")
    bad = 0
    with SessionLocal() as s:
        for run in s.scalars(select(ModelRun).order_by(ModelRun.id)):
            path = ROOT / run.artifact_path
            if cmd == "seal" and not run.artifact_digest:
                run.artifact_digest = seal(path)
                print(f"niêm phong {run.run_code}: {run.artifact_digest[:16]}…")
                continue
            try:
                verify(path, run.artifact_digest)
                print(f"OK   {run.run_code}")
            except (ArtifactTampered, FileNotFoundError) as e:
                bad += 1
                print(f"LỖI  {e}")
        s.commit()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    _cli()
