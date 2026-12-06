"""Kiểm thử che khóa bí mật trong log (security/logredact.py)."""
import io
import logging
from types import SimpleNamespace

from security import logredact
from security.logredact import MASK, redact

FAKE_KEY = "AIzaSyFAKE_khoa_gia_dung_de_test_123456"


def test_masks_key_in_url_query():
    url = f"GET https://www.googleapis.com/youtube/v3/search?part=snippet&q=gi%C3%A1&key={FAKE_KEY} \"HTTP/1.1 200 OK\""
    out = redact(url)
    assert FAKE_KEY not in out and f"key={MASK}" in out and "q=gi%C3%A1" in out


def test_masks_tokens_and_json_but_keeps_normal_text():
    assert redact("access_token=abc.def&pageToken=CAoQAA") == f"access_token={MASK}&pageToken=CAoQAA"
    assert redact('{"client_secret": "s3cr3t-value"}') == f'{{"client_secret": "{MASK}"}}'
    # chữ thường có "key"/"Key" không bị che nhầm
    for s in ("DETAIL: Key (platform, post_id)=(youtube, abc) already exists", "monkey=1", "từ khóa key: giá vàng"):
        assert redact(s) == s


def test_masks_secret_values_from_settings_anywhere():
    logredact.add_secrets(FAKE_KEY, "short")
    assert redact(f"lỗi với khóa {FAKE_KEY} ở đâu đó") == f"lỗi với khóa {MASK} ở đâu đó"
    assert redact("short text") == "short text"  # quá ngắn -> không che theo giá trị


def test_install_applies_to_every_handler_and_traceback():
    logredact.install(SimpleNamespace(youtube_api_key=FAKE_KEY))
    buf = io.StringIO()
    log = logging.getLogger("test_logredact")
    h = logging.StreamHandler(buf)
    h.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(h)
    try:
        log.warning("HTTP Request: GET %s", f"https://x/y?key={FAKE_KEY}")
        try:
            raise RuntimeError(f"Client error for url 'https://x/y?key={FAKE_KEY}'")
        except RuntimeError:
            log.exception("thu thập lỗi")
    finally:
        log.removeHandler(h)
    assert FAKE_KEY not in buf.getvalue() and MASK in buf.getvalue()
