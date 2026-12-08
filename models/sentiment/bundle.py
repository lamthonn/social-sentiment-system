"""Đóng gói / nhập mô hình đã huấn luyện giữa các máy (Nam, T-56, đề xuất). Chưa có trong thuyết minh.

Tình huống: huấn luyện trên máy có GPU (máy Nam), chạy dự đoán trên server (Docker, chỉ CPU). Thư mục artifact
`data/models/<run_code>/` không có trong git, còn bản ghi `model_runs` nằm trong CSDL của từng máy.

    python -m models.sentiment.bundle export --run-code sentiment-visobert-v2-20261118-2308 [--run-code ...] [--out x.sssmodel]
    python -m models.sentiment.bundle verify  x.sssmodel          # chỉ kiểm chữ ký + nội dung, không nhập
    python -m models.sentiment.bundle import  x.sssmodel [--select] [--by nam]

Gói `.sssmodel` là file zip:
    bundle.json   danh sách lần huấn luyện (thông tin như bảng model_runs) + SHA-256 từng file + phiên bản thư viện
    bundle.sig    HMAC-SHA256(bundle.json) bằng MODEL_SIGNING_KEY
    runs/<run_code>/<file>

An toàn (vì `model.joblib` là pickle, nạp là chạy mã):
  - Bắt buộc có chữ ký HMAC đúng. MODEL_SIGNING_KEY đặt giống nhau trong .env của máy xuất và máy nhập, không lưu trong git.
    Kẻ chiếm được tài khoản admin trên webapp mà không có khóa thì không đưa được file pickle độc lên server.
  - Kiểm chữ ký TRƯỚC khi giải nén. Sau đó tên file phải đúng mẫu (không có `..`, không thư mục con), chỉ nhận đuôi
    file artifact đã biết, giới hạn dung lượng, SHA-256 từng file khớp bundle.json, và mã băm manifest khớp
    artifact_digest gốc.
  - Sau khi nhập: niêm phong lại (security/integrity.py), chạy cổng kiểm định trên máy nhập (models/sentiment/validate.py),
    rồi nạp thử và dự đoán 1 câu. Lỗi ở bất kỳ bước nào thì gỡ hết, không để lại thư mục hay bản ghi dở dang.
  - Mô hình kết hợp (ensemble) tự kéo theo các mô hình thành viên. Thành viên đã có trên máy nhập (cùng mã băm) thì bỏ qua.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import logging
import platform
import re
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from config.settings import settings
from storage.database import SessionLocal
from storage.models import ModelRun

logger = logging.getLogger(__name__)

FORMAT = 1
SUFFIX = ".sssmodel"
RUN_CODE_RE = re.compile(r"^(sentiment|emotion)-[a-z0-9-]+-v\d+-\d{8}-\d{4}$")
# file artifact được phép (đủ cho tfidf, bilstm, visobert, phobert, ensemble); file khác trong gói -> từ chối
ALLOWED_FILES = re.compile(
    r"^(model\.joblib|model\.safetensors|bilstm\.pt|bilstm\.json|ensemble\.json|config\.json|pipeline_meta\.json|"
    r"tokenizer_config\.json|special_tokens_map\.json|added_tokens\.json|tokenizer\.json|vocab\.txt|bpe\.codes|"
    r"sentencepiece\.bpe\.model|run\.json|manifest\.json)$"
)
MAX_FILE_BYTES = 2 * 1024**3
MAX_TOTAL_BYTES = 4 * 1024**3
# cột model_runs chép từ máy xuất (không chép: id, selected, selected_by, artifact_path - do máy nhập quyết định)
FIELDS = ("run_code", "task", "model_key", "model_name", "dataset", "dataset_version", "params", "accuracy", "f1_macro",
          "precision_macro", "recall_macro", "per_class", "confusion", "train_seconds", "f1_social", "validation",
          "artifact_digest", "version")


class BundleError(ValueError):
    """Gói không hợp lệ / không tin được - thông báo hiện cho người dùng (tiếng Việt)."""


def _models_dir() -> Path:
    from models.sentiment.train import MODELS_DIR
    return MODELS_DIR


def _key() -> bytes:
    key = (getattr(settings, "model_signing_key", "") or "").strip()
    if len(key) < 32:
        raise BundleError("Chưa đặt MODEL_SIGNING_KEY (≥ 32 ký tự) trong .env - cần cùng một khóa ở máy xuất và máy nhập. "
                          "Sinh khóa: python -c \"import secrets; print(secrets.token_urlsafe(48))\"")
    return key.encode()


def _sign(payload: bytes) -> str:
    return hmac.new(_key(), payload, hashlib.sha256).hexdigest()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _versions() -> dict:
    out = {"python": platform.python_version()}
    for mod in ("sklearn", "torch", "transformers", "joblib"):
        try:
            out[mod] = __import__(mod).__version__
        except Exception:  # noqa: BLE001 - thiếu thư viện thì bỏ qua
            pass
    return out


# ===================== Xuất =====================

def _with_members(s, codes: list[str]) -> list[ModelRun]:
    """Các lần huấn luyện cần xuất, thành viên của ensemble đứng TRƯỚC ensemble (thứ tự nhập)."""
    out: dict[str, ModelRun] = {}

    def add(code: str) -> None:
        if code in out:
            return
        row = s.scalars(select(ModelRun).where(ModelRun.run_code == code)).first()
        if row is None:
            raise BundleError(f"Không có lần huấn luyện {code}")
        if row.model_key == "ensemble":
            for m in json.loads(row.params).get("members", []):
                add(m)
        out[code] = row

    for c in codes:
        add(c)
    return list(out.values())


def export(run_codes: list[str], out: Path | None = None) -> Path:
    from security.integrity import verify

    root = _models_dir().parent.parent
    with SessionLocal() as s:
        rows = _with_members(s, run_codes)
        runs = []
        for r in rows:
            src = root / r.artifact_path
            verify(src, r.artifact_digest)  # không xuất artifact đã bị sửa
            files = {p.name: _sha256(p) for p in sorted(src.iterdir()) if p.is_file()}
            bad = [n for n in files if not ALLOWED_FILES.match(n)]
            if bad:
                raise BundleError(f"{r.run_code} có file lạ, không xuất: {bad}")
            runs.append({**{f: getattr(r, f) for f in FIELDS}, "created_at": r.created_at.isoformat(), "files": files})
    # "primary" = các lần huấn luyện người dùng chọn xuất (không gồm thành viên ensemble) - khi nhập với --select chỉ chọn các lần này
    meta = {"format": FORMAT, "exported_at": datetime.now().isoformat(timespec="seconds"), "versions": _versions(), "runs": runs,
            "primary": list(dict.fromkeys(run_codes))}
    payload = json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")
    sig = _sign(payload)
    name = run_codes[0] if len(set(run_codes)) == 1 else f"models-{datetime.now():%Y%m%d-%H%M}"
    out = out or (root / "data" / "exports" / f"{name}{SUFFIX}")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".part")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as z:  # safetensors nén không được bao nhiêu
        z.writestr("bundle.json", payload)
        z.writestr("bundle.sig", sig)
        for run in runs:
            src = root / next(r.artifact_path for r in rows if r.run_code == run["run_code"])
            for name in run["files"]:
                z.write(src / name, f"runs/{run['run_code']}/{name}")
    tmp.replace(out)
    return out


# ===================== Kiểm tra + nhập =====================

def read_verified(path: Path) -> dict:
    """Mở gói, kiểm chữ ký và cấu trúc (chưa giải nén file nào). Trả về bundle.json đã tin được."""
    try:
        return _read_verified(path)
    except BundleError:
        raise
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, EOFError, KeyError, TypeError, ValueError) as e:
        # file hỏng/bị sửa (sai CRC, cắt cụt...), bundle.json sai cấu trúc -> báo lỗi gói, không phải lỗi máy chủ
        raise BundleError(f"Không phải gói mô hình hợp lệ hoặc gói bị hỏng ({type(e).__name__}: {e})") from e


def _read_verified(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if not {"bundle.json", "bundle.sig"} <= names:
            raise BundleError("Gói thiếu bundle.json / bundle.sig")
        payload = z.read("bundle.json")
        sig = z.read("bundle.sig").decode("ascii", "replace").strip()
        if not hmac.compare_digest(sig, _sign(payload)):
            raise BundleError("Chữ ký gói không đúng: gói bị sửa hoặc ký bằng MODEL_SIGNING_KEY khác - từ chối nhập")
        meta = json.loads(payload)
        if meta.get("format") != FORMAT:
            raise BundleError(f"Định dạng gói {meta.get('format')} không hỗ trợ")
        expected, total = set(), 0
        for run in meta["runs"]:
            if not RUN_CODE_RE.match(run["run_code"]):
                raise BundleError(f"Tên lần huấn luyện không hợp lệ: {run['run_code']!r}")
            for name in run["files"]:
                if not ALLOWED_FILES.match(name):
                    raise BundleError(f"File không được phép trong gói: {name!r}")
                expected.add(f"runs/{run['run_code']}/{name}")
        extra = names - expected - {"bundle.json", "bundle.sig"}
        if extra:
            raise BundleError(f"Gói có file ngoài danh sách đã ký: {sorted(extra)[:5]}")
        for info in z.infolist():
            if info.filename in expected:
                if info.file_size > MAX_FILE_BYTES:
                    raise BundleError(f"File quá lớn: {info.filename}")
                total += info.file_size
        if total > MAX_TOTAL_BYTES:
            raise BundleError("Gói quá lớn")
        missing = expected - names
        if missing:
            raise BundleError(f"Gói thiếu file: {sorted(missing)[:5]}")
    return meta


def _smoke(row: ModelRun) -> None:
    from models.sentiment.predict import Predictor
    labels = Predictor(row).predict(["sản phẩm này dùng khá ổn"])
    if not labels or not labels[0][0]:
        raise BundleError(f"{row.run_code}: nạp được nhưng không dự đoán được")


def import_bundle(path: Path, by: str = "cli", make_selected: bool = False) -> dict:
    """Nhập gói đã ký. Trả về {"imported": [...], "skipped": [...], "results": {run_code: {...}}}."""
    from models.sentiment.train import select_best, select_run
    from models.sentiment.validate import assess
    from security.integrity import build_manifest, manifest_digest, seal

    meta = read_verified(path)
    # gói cũ (chưa có "primary"): coi lần huấn luyện là chính nếu không phải thành viên của ensemble nào trong gói
    member_codes = {m for r in meta["runs"] if r.get("model_key") == "ensemble"
                    for m in (json.loads(r["params"]) if isinstance(r.get("params"), str) else r.get("params") or {}).get("members", [])}
    primary = set(meta.get("primary") or [r["run_code"] for r in meta["runs"] if r["run_code"] not in member_codes])
    models_dir = _models_dir()
    root = models_dir.parent.parent
    staging = models_dir / f".import-{datetime.now():%Y%m%d-%H%M%S}"
    created_dirs: list[Path] = []
    created_ids: list[int] = []
    report = {"imported": [], "skipped": [], "results": {}, "source_versions": meta.get("versions"), "local_versions": _versions()}
    try:
        with zipfile.ZipFile(path) as z, SessionLocal() as s:
            for run in meta["runs"]:
                code = run["run_code"]
                existing = s.scalars(select(ModelRun).where(ModelRun.run_code == code)).first()
                if existing is not None:
                    if existing.artifact_digest == run["artifact_digest"]:
                        report["skipped"].append(code)  # đã có đúng bản này (VD thành viên ensemble dùng chung)
                        continue
                    raise BundleError(f"Máy này đã có {code} nhưng khác nội dung - không ghi đè")
                dest = models_dir / code
                if dest.exists():
                    raise BundleError(f"Đã có thư mục {dest} (không có bản ghi CSDL) - xóa hoặc đổi tên trước khi nhập")
                tmp = staging / code
                tmp.mkdir(parents=True)
                for name, digest in run["files"].items():
                    target = tmp / name  # name đã qua ALLOWED_FILES: không có "/" hay ".."
                    try:
                        with z.open(f"runs/{code}/{name}") as src, target.open("wb") as dst:
                            shutil.copyfileobj(src, dst, 1 << 20)
                    except zipfile.BadZipFile as e:
                        raise BundleError(f"{code}/{name}: file trong gói bị hỏng ({e})") from e
                    if _sha256(target) != digest:
                        raise BundleError(f"{code}/{name}: SHA-256 không khớp bundle.json")
                if manifest_digest(build_manifest(tmp)) != run["artifact_digest"]:
                    raise BundleError(f"{code}: mã băm artifact không khớp bản gốc")
                tmp.replace(dest)
                created_dirs.append(dest)
                params = json.loads(run["params"] or "{}")
                params["imported"] = {"at": datetime.now().isoformat(timespec="seconds"), "by": by,
                                      "source_created_at": run["created_at"], "source_versions": meta.get("versions"),
                                      "source_f1_social": run["f1_social"]}
                row = ModelRun(**{f: run[f] for f in FIELDS if f != "params"}, params=json.dumps(params, ensure_ascii=False),
                               created_at=datetime.fromisoformat(run["created_at"]),
                               artifact_path=dest.relative_to(root).as_posix(), selected=False)
                row.artifact_digest = seal(dest)
                s.add(row)
                # commit ngay: Predictor của ensemble đọc thành viên bằng phiên riêng. Lỗi về sau thì khối except gỡ theo created_ids
                s.commit()
                created_ids.append(row.id)
                check = assess(row)  # cổng kiểm định + f1_social trên tập MXH của MÁY NHẬP (nếu có)
                _smoke(row)
                s.commit()
                report["imported"].append(code)
                report["results"][code] = {"passed": check["passed"], "f1_social": row.f1_social,
                                           "f1_social_source": run["f1_social"],
                                           "f1_social_scored_here": bool(check.get("social"))}
            s.commit()
            for code in report["imported"]:
                row = s.scalars(select(ModelRun).where(ModelRun.run_code == code)).first()
                if make_selected and code not in primary:
                    continue  # thành viên ensemble kéo theo: không chọn, chỉ chọn lần huấn luyện người dùng xuất
                if make_selected:
                    from models.sentiment.validate import passed
                    if not passed(row):
                        raise BundleError(f"{code} đã nhập nhưng chưa qua cổng kiểm định - không chọn được")
                    select_run(row.id, s, by=by, reason="nhập từ gói mô hình")
                else:
                    cur = s.scalars(select(ModelRun).where(ModelRun.task == row.task, ModelRun.selected.is_(True))).first()
                    if cur is None or cur.selected_by == "auto":
                        select_best(row.task, s)  # QD-12 như khi huấn luyện xong
            s.commit()
    except Exception:
        # gỡ phần đã nhập dở (thư mục + bản ghi), không để lại trạng thái nửa vời
        if created_ids:
            with SessionLocal() as s:
                for rid in created_ids:
                    row = s.get(ModelRun, rid)
                    if row is not None and not row.selected:
                        s.delete(row)
                s.commit()
        for d in created_dirs:
            shutil.rmtree(d, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return report


def push(path: Path, url: str, user: str, password: str, make_selected: bool = False, workers: int = 4,
         retries: int = 6, log=print) -> dict:
    """(Nam, T-57) Đẩy gói lên server qua API tải lên từng phần (/models/import/uploads).
    Song song `workers` phần, mỗi phần thử lại tối đa `retries` lần; đứt giữa chừng thì chạy lại lệnh để tải tiếp
    (mã phiên lưu ở <gói>.upload.json, server giữ 24 giờ)."""
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor

    import httpx

    path = Path(path)
    size = path.stat().st_size
    base = url.rstrip("/")
    if not base.endswith("/api") and "://localhost:8000" not in base and "://127.0.0.1:8000" not in base:
        base += "/api"  # đi qua nginx của webapp
    state_file = path.with_name(path.name + ".upload.json")
    token = {"v": ""}
    login_lock = threading.Lock()

    def login() -> None:
        r = httpx.post(f"{base}/auth/login", json={"username": user, "password": password}, timeout=30)
        if r.status_code != 200:
            raise BundleError(f"Đăng nhập server thất bại ({r.status_code}): {r.text[:200]}")
        token["v"] = r.json()["token"]

    def call(method: str, p: str, headers: dict | None = None, **kw) -> httpx.Response:
        for attempt in range(retries):
            try:
                r = httpx.request(method, f"{base}{p}", headers={"Authorization": f"Bearer {token['v']}", **(headers or {})},
                                  timeout=httpx.Timeout(30, write=300, read=300), **kw)
            except httpx.TransportError as e:
                err = f"mất kết nối: {e}"
            else:
                if r.status_code == 401 and attempt == 0:
                    with login_lock:
                        login()
                    continue
                if r.status_code < 500 and r.status_code not in (408, 422, 429):
                    return r
                err = f"HTTP {r.status_code}"
            wait = min(2 ** attempt, 30)
            log(f"  {method} {p.split('?')[0]}: {err}, thử lại sau {wait}s")
            time.sleep(wait)
        raise BundleError(f"{method} {p} thất bại sau {retries} lần thử")

    def ok(r: httpx.Response) -> dict:
        if r.status_code >= 400:
            try:
                detail = r.json().get("detail")
            except ValueError:
                detail = r.text[:200]
            raise BundleError(f"Server trả {r.status_code}: {detail}")
        return r.json()

    read_verified(path)  # đừng tải 500 MB lên rồi mới biết khóa sai
    logging.getLogger("httpx").setLevel(logging.WARNING)  # không in từng request
    login()
    st, received = None, []
    if state_file.exists():
        prev = json.loads(state_file.read_text(encoding="utf-8"))
        if prev.get("base") == base and prev.get("size") == size and prev.get("mtime") == path.stat().st_mtime:
            r = call("GET", f"/models/import/uploads/{prev['upload_id']}")
            if r.status_code == 200:
                st, received = prev, r.json()["received"]
                log(f"Tải tiếp phiên {prev['upload_id']} (đã có {sum(e - s for s, e in received) / 1024**2:.0f} MB)")
    if st is None:
        res = ok(call("POST", "/models/import/uploads", json={"name": path.name, "size": size}))
        st = {"base": base, "upload_id": res["upload_id"], "size": size, "mtime": path.stat().st_mtime, "chunk_size": res["chunk_size"]}
        state_file.write_text(json.dumps(st), encoding="utf-8")
    chunk = st["chunk_size"]
    todo = [o for o in range(0, size, chunk) if not any(s <= o and min(o + chunk, size) <= e for s, e in received)]
    done = {"b": size - sum(min(chunk, size - o) for o in todo)}
    lock = threading.Lock()
    t0 = time.time()

    def send(off: int) -> None:
        with path.open("rb") as f:
            f.seek(off)
            data = f.read(chunk)
        ok(call("PUT", f"/models/import/uploads/{st['upload_id']}?offset={off}", content=data,
                headers={"Content-Type": "application/octet-stream", "X-Chunk-Sha256": hashlib.sha256(data).hexdigest()}))
        with lock:
            done["b"] += len(data)
            mbps = done["b"] / 1024**2 / max(time.time() - t0, 1e-6)
            log(f"  {done['b'] / size:6.1%}  {done['b'] / 1024**2:7.1f}/{size / 1024**2:.1f} MB  ~{mbps:.1f} MB/s")

    log(f"Đẩy {path.name} ({size / 1024**2:.1f} MB) lên {base}: {len(todo)} phần x {chunk // 1024**2} MB, {workers} luồng song song")
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(send, todo))  # lỗi ở 1 phần -> dừng; chạy lại lệnh để tải tiếp
    for _ in range(120):  # server đang nhập gói khác (423) -> chờ, tối đa 30 phút
        r = call("POST", f"/models/import/uploads/{st['upload_id']}/finish?select_after={str(make_selected).lower()}")
        if r.status_code != 423:
            break
        log("  Server đang nhập gói khác, chờ 15s rồi kết thúc lại...")
        time.sleep(15)
    res = ok(r)
    state_file.unlink(missing_ok=True)
    log(f"Server đã nhận đủ, chữ ký hợp lệ. Đang nhập nền: {', '.join(res['runs'])} - xem kết quả ở trang Mô hình")
    return res


def _cli() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(prog="models.sentiment.bundle")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("export", help="đóng gói + ký 1 hoặc nhiều lần huấn luyện")
    p.add_argument("--run-code", action="append", help="lặp lại để gộp nhiều mô hình vào 1 file")
    p.add_argument("--selected", action="store_true", help="(T-57) gộp mọi mô hình đang dùng (mỗi task 1 mô hình) vào 1 file")
    p.add_argument("--out", type=Path)
    p = sub.add_parser("verify", help="kiểm chữ ký và nội dung gói, không nhập")
    p.add_argument("file", type=Path)
    p = sub.add_parser("import", help="nhập gói vào máy này (thư mục data/models + bảng model_runs)")
    p.add_argument("file", type=Path)
    p.add_argument("--select", action="store_true", help="chọn luôn làm mô hình đang dùng (phải qua cổng kiểm định)")
    p.add_argument("--by", default="cli")
    p.add_argument("--delete-after", action="store_true", help="xóa file gói sau khi nhập (dùng cho file tải lên qua webapp)")
    p = sub.add_parser("push", help="(T-57) đẩy gói lên server qua webapp: chia phần, song song, đứt mạng chạy lại để tải tiếp")
    p.add_argument("file", type=Path)
    p.add_argument("--url", required=True, help="địa chỉ webapp, VD http://sss.codestech.site")
    p.add_argument("--user", required=True, help="tài khoản admin trên server; mật khẩu hỏi khi chạy (hoặc biến môi trường SSS_PASSWORD)")
    p.add_argument("--select", action="store_true", help="chọn luôn làm mô hình đang dùng (phải qua cổng kiểm định)")
    p.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    try:
        if args.cmd == "push":
            import getpass
            import os
            pw = os.environ.get("SSS_PASSWORD") or getpass.getpass(f"Mật khẩu {args.user}: ")
            push(args.file, args.url, args.user, pw, make_selected=args.select, workers=max(1, min(args.workers, 8)))
            return
        if args.cmd == "export":
            codes = list(args.run_code or [])
            if args.selected:
                with SessionLocal() as s:
                    codes += [r.run_code for r in s.scalars(select(ModelRun).where(ModelRun.selected.is_(True)).order_by(ModelRun.task))]
            if not codes:
                raise BundleError("Cần --run-code <mã> hoặc --selected")
            print("Đóng gói:", ", ".join(dict.fromkeys(codes)))
            out = export(codes, args.out)
            print(f"Đã đóng gói: {out} ({out.stat().st_size / 1024**2:.1f} MB)")
        elif args.cmd == "verify":
            meta = read_verified(args.file)
            print(json.dumps({"runs": [r["run_code"] for r in meta["runs"]], "versions": meta.get("versions"),
                              "exported_at": meta.get("exported_at")}, ensure_ascii=False, indent=1))
        else:
            from pipeline.runlog import pipeline_run
            try:
                with pipeline_run("model-import", args.by) as run:
                    rep = import_bundle(args.file, by=args.by, make_selected=args.select)
                    run.records_in = len(rep["imported"]) + len(rep["skipped"])
                    run.records_out = len(rep["imported"])
                    run.info = {"file": args.file.name, **rep}
                    print(json.dumps(rep, ensure_ascii=False, indent=1, default=str))
            finally:
                if args.delete_after:
                    args.file.unlink(missing_ok=True)
    except BundleError as e:
        raise SystemExit(f"LỖI: {e}") from None


if __name__ == "__main__":
    _cli()
