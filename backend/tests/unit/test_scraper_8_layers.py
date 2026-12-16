"""Unit tests for T13: 8-layer URL validator, anti-SSRF, and offline HTML fixture extraction."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from app.core.errors import AppProblemException, ErrorCode
from app.scraper.extractor import extract_article_from_html
from app.scraper.fetcher import fetch_html
from app.scraper.validator import (
    compute_url_hash,
    is_ip_public,
    resolve_and_validate_public_ip,
    validate_and_normalize_url,
)

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "html"


def test_validator_normalizes_url_strips_tracking_and_auto_prefixes_https() -> None:
    res = validate_and_normalize_url(
        "  NEWS.DETIK.COM:443/berita/d-123/contoh?utm_source=ig&fbclid=abc&page=2#komentar  "
    )
    assert res.scheme == "https"
    assert res.host == "news.detik.com"
    assert res.port is None
    assert res.normalized_url == "https://news.detik.com/berita/d-123/contoh?page=2"
    assert res.url_hash == compute_url_hash(res.normalized_url)
    assert len(res.url_hash) == 64


@pytest.mark.parametrize(
    ("raw_url", "expected_code"),
    [
        ("", ErrorCode.INVALID_URL_FORMAT),
        ("abc", ErrorCode.INVALID_URL_FORMAT),
        ("https://news.detik.com/" + "a" * 2040, ErrorCode.INVALID_URL_FORMAT),
        ("https://news.detik.com/ada spasi", ErrorCode.INVALID_URL_FORMAT),
        ("https://user:pass@news.detik.com/berita", ErrorCode.INVALID_URL_FORMAT),
        ("ftp://news.detik.com/berita", ErrorCode.UNSUPPORTED_SCHEME),
        ("file:///etc/passwd", ErrorCode.UNSUPPORTED_SCHEME),
        ("https://news.detik.com:8080/berita", ErrorCode.UNSUPPORTED_SCHEME),
        ("https://www.instagram.com/p/abc123/", ErrorCode.BLOCKED_DOMAIN),
        ("https://x.com/kabarindong/status/1", ErrorCode.BLOCKED_DOMAIN),
        ("https://www.tokopedia.com/produk", ErrorCode.BLOCKED_DOMAIN),
        ("https://youtu.be/dQw4w9WgXcQ", ErrorCode.BLOCKED_DOMAIN),
    ],
)
def test_validator_rejects_invalid_scheme_port_and_blocked_domains(
    raw_url: str, expected_code: ErrorCode
) -> None:
    with pytest.raises(AppProblemException) as exc_info:
        validate_and_normalize_url(raw_url)
    assert exc_info.value.code == expected_code
    assert exc_info.value.credit_charged is False


@pytest.mark.parametrize(
    "host",
    [
        "localhost",
        "sub.localhost",
        "127.0.0.1",
        "0.0.0.0",
        "10.0.0.1",
        "172.16.5.10",
        "192.168.1.1",
        "169.254.169.254",
        "::1",
        "fe80::1",
        "fc00::1",
        "::ffff:127.0.0.1",
        "2130706433",
        "0x7f000001",
    ],
)
def test_anti_ssrf_blocks_private_loopback_and_obfuscated_addresses(host: str) -> None:
    with pytest.raises(AppProblemException) as exc_info:
        resolve_and_validate_public_ip(host)
    assert exc_info.value.code == ErrorCode.PRIVATE_ADDRESS


def test_is_ip_public_accepts_global_and_rejects_non_global() -> None:
    assert is_ip_public("1.1.1.1") is True
    assert is_ip_public("8.8.8.8") is True
    assert is_ip_public("127.0.0.1") is False
    assert is_ip_public("169.254.169.254") is False
    assert is_ip_public("not-an-ip") is False


@pytest.mark.parametrize(
    ("fixture_name", "source_url", "expected_portal", "expected_canonical"),
    [
        (
            "valid_detik.html",
            "https://news.detik.com/berita/d-7654321/harga-beras-naik-operasi-pasar-mulai-redam-gejolak?utm_source=x",
            "detik.com",
            "https://news.detik.com/berita/d-7654321/harga-beras-naik-operasi-pasar-mulai-redam-gejolak",
        ),
        (
            "valid_kompas.html",
            "https://money.kompas.com/read/2026/12/09/101500126/ekspor-produk-umkm-digital-tumbuh-18-persen",
            "kompas.com",
            "https://money.kompas.com/read/2026/12/09/101500126/ekspor-produk-umkm-digital-tumbuh-18-persen",
        ),
        (
            "valid_antara.html",
            "https://www.antaranews.com/berita/4501234/kemenkes-perluas-layanan-pemeriksaan-dini",
            "antaranews.com",
            "https://www.antaranews.com/berita/4501234/kemenkes-perluas-layanan-pemeriksaan-dini",
        ),
    ],
)
def test_extractor_accepts_valid_indonesian_news_fixtures(
    fixture_name: str,
    source_url: str,
    expected_portal: str,
    expected_canonical: str,
) -> None:
    html = (FIXTURES_DIR / fixture_name).read_text(encoding="utf-8")
    article = extract_article_from_html(html, source_url)
    assert article.portal == expected_portal
    assert article.canonical_url == expected_canonical
    assert article.url_hash == compute_url_hash(expected_canonical)
    assert article.word_count >= 150
    assert article.article_score > 2
    assert article.published_at is not None
    assert "Baca juga:" not in article.content
    assert "Simak breaking news" not in article.content


@pytest.mark.parametrize(
    ("fixture_name", "source_url", "expected_code"),
    [
        ("homepage_index.html", "https://news.example.co.id/", ErrorCode.NOT_AN_ARTICLE),
        (
            "video_page.html",
            "https://news.example.co.id/video/pantauan-arus-lalu-lintas-tol",
            ErrorCode.NOT_AN_ARTICLE,
        ),
        (
            "too_short.html",
            "https://news.example.co.id/berita/jadwal-rapat-pleno-ditunda",
            ErrorCode.CONTENT_TOO_SHORT,
        ),
        (
            "english_news.html",
            "https://worldnews.example.com/energy/renewable-investment-record",
            ErrorCode.NOT_INDONESIAN,
        ),
        (
            "paywall_page.html",
            "https://premium.example.id/investigasi/peta-baru-distribusi-pangan",
            ErrorCode.PAYWALLED,
        ),
        (
            "js_shell.html",
            "https://spa.example.id/berita/artikel-dinamis",
            ErrorCode.JS_REQUIRED,
        ),
    ],
)
def test_extractor_rejects_negative_html_fixtures_with_exact_rfc7807_codes(
    fixture_name: str,
    source_url: str,
    expected_code: ErrorCode,
) -> None:
    html = (FIXTURES_DIR / fixture_name).read_text(encoding="utf-8")
    with pytest.raises(AppProblemException) as exc_info:
        extract_article_from_html(html, source_url)
    assert exc_info.value.code == expected_code
    assert exc_info.value.credit_charged is False


def test_fetcher_enforces_redirects_content_type_size_and_antibot() -> None:
    valid_html = (FIXTURES_DIR / "valid_detik.html").read_bytes()

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            if self.path == "/ok":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(valid_html)
            elif self.path == "/redirect-ok":
                self.send_response(302)
                self.send_header("Location", "/ok")
                self.end_headers()
            elif self.path == "/redirect-private":
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
                self.end_headers()
            elif self.path == "/loop":
                self.send_response(302)
                self.send_header("Location", "/loop")
                self.end_headers()
            elif self.path == "/404":
                self.send_response(404)
                self.end_headers()
            elif self.path == "/403":
                self.send_response(403)
                self.end_headers()
            elif self.path == "/antibot":
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html><body>Just a moment... cf-turnstile</body></html>")
            elif self.path == "/pdf":
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.end_headers()
                self.wfile.write(b"%PDF-1.4")
            elif self.path == "/big":
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html>" + b"a" * 2048 + b"</html>")
            else:
                self.send_response(500)
                self.end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    allowed = frozenset({("127.0.0.1", port)})
    base = f"http://127.0.0.1:{port}"

    try:
        # 1. Valid HTML after 1 redirect hop
        page = fetch_html(f"{base}/redirect-ok", allowed_test_origins=allowed)
        assert page.status_code == 200
        assert page.final_url == f"{base}/ok"
        assert "Harga Beras Naik" in page.html

        # 2. Redirect to cloud metadata IP is blocked by L5 anti-SSRF
        with pytest.raises(AppProblemException) as e_priv:
            fetch_html(f"{base}/redirect-private", allowed_test_origins=allowed)
        assert e_priv.value.code == ErrorCode.PRIVATE_ADDRESS

        # 3. Redirect loop > 5 hops
        with pytest.raises(AppProblemException) as e_loop:
            fetch_html(f"{base}/loop", allowed_test_origins=allowed)
        assert e_loop.value.code == ErrorCode.SOURCE_UNREACHABLE

        # 4. 404, 403, anti-bot, PDF, oversize
        for path, code in (
            ("/404", ErrorCode.SOURCE_NOT_FOUND),
            ("/403", ErrorCode.SOURCE_BLOCKED),
            ("/antibot", ErrorCode.SOURCE_BLOCKED),
            ("/pdf", ErrorCode.NOT_HTML),
        ):
            with pytest.raises(AppProblemException) as exc:
                fetch_html(f"{base}{path}", allowed_test_origins=allowed)
            assert exc.value.code == code

        with pytest.raises(AppProblemException) as e_big:
            fetch_html(f"{base}/big", max_bytes=1024, allowed_test_origins=allowed)
        assert e_big.value.code == ErrorCode.NOT_HTML
    finally:
        server.shutdown()
        server.server_close()
