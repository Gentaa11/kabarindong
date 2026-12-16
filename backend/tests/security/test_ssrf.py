"""Security test suite for Anti-SSRF, DNS pinning, redirect limits & HTTP guards (T16)."""

from __future__ import annotations

import socket
from unittest.mock import patch

import pytest

from app.core.errors import AppProblemException, ErrorCode
from app.scraper.extractor import extract_article_from_html
from app.scraper.fetcher import fetch_html
from app.scraper.validator import resolve_and_validate_public_ip, validate_and_normalize_url
from tests.conftest import MockNewsServer

# 15+ SSRF & dangerous URL attack vectors (TRD §12.1)
SSRF_DANGEROUS_URLS: list[tuple[str, ErrorCode]] = [
    ("http://127.0.0.1/admin", ErrorCode.PRIVATE_ADDRESS),
    ("http://localhost/secret", ErrorCode.PRIVATE_ADDRESS),
    ("http://sub.localhost/internal", ErrorCode.PRIVATE_ADDRESS),
    ("http://0.0.0.0/", ErrorCode.PRIVATE_ADDRESS),
    ("http://10.0.0.1/metrics", ErrorCode.PRIVATE_ADDRESS),
    ("http://172.16.0.1/internal", ErrorCode.PRIVATE_ADDRESS),
    ("http://192.168.1.1/router", ErrorCode.PRIVATE_ADDRESS),
    ("http://169.254.169.254/latest/meta-data/", ErrorCode.PRIVATE_ADDRESS),
    ("http://[::1]/loopback", ErrorCode.PRIVATE_ADDRESS),
    ("http://[fe80::1]/link-local", ErrorCode.PRIVATE_ADDRESS),
    ("http://[fc00::1]/ula", ErrorCode.PRIVATE_ADDRESS),
    ("http://[::ffff:127.0.0.1]/mapped", ErrorCode.PRIVATE_ADDRESS),
    ("http://2130706433/decimal-loopback", ErrorCode.PRIVATE_ADDRESS),
    ("http://0x7f000001/hex-loopback", ErrorCode.PRIVATE_ADDRESS),
    ("http://0177.0.0.1/octal-loopback", ErrorCode.PRIVATE_ADDRESS),
    ("ftp://news.detik.com/berita", ErrorCode.UNSUPPORTED_SCHEME),
    ("file:///etc/passwd", ErrorCode.UNSUPPORTED_SCHEME),
    ("javascript:alert(1)", ErrorCode.UNSUPPORTED_SCHEME),
    ("https://user:pass@news.detik.com/berita", ErrorCode.INVALID_URL_FORMAT),
    ("https://news.detik.com:8080/berita", ErrorCode.UNSUPPORTED_SCHEME),
]


@pytest.mark.parametrize(("malicious_url", "expected_code"), SSRF_DANGEROUS_URLS)
def test_ssrf_matrix_blocks_all_dangerous_urls_without_charging_credit(
    malicious_url: str,
    expected_code: ErrorCode,
) -> None:
    with pytest.raises(AppProblemException) as exc_info:
        fetch_html(malicious_url)
    assert exc_info.value.code == expected_code
    assert exc_info.value.credit_charged is False


def test_dual_record_dns_rebinding_with_mixed_public_and_private_ip_is_blocked() -> None:
    fake_addrinfo = [
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 0)),
    ]
    with patch("app.scraper.validator.socket.getaddrinfo", return_value=fake_addrinfo):
        with pytest.raises(AppProblemException) as exc_info:
            resolve_and_validate_public_ip("rebinding.example.com")
    assert exc_info.value.code == ErrorCode.PRIVATE_ADDRESS


def test_dns_resolution_failure_returns_dns_failed() -> None:
    with patch(
        "app.scraper.validator.socket.getaddrinfo",
        side_effect=socket.gaierror("Name or service not known"),
    ):
        with pytest.raises(AppProblemException) as exc_info:
            resolve_and_validate_public_ip("nonexistent.invalid-domain.test")
    assert exc_info.value.code == ErrorCode.DNS_FAILED


def test_http_redirects_to_private_or_metadata_addresses_are_blocked(
    mock_news_server: MockNewsServer,
) -> None:
    for path in ("/redirect/to-loopback", "/redirect/to-metadata"):
        with pytest.raises(AppProblemException) as exc_info:
            fetch_html(
                f"{mock_news_server.base_url}{path}",
                allowed_test_origins=mock_news_server.allowed_origins,
            )
        assert exc_info.value.code == ErrorCode.PRIVATE_ADDRESS
        assert exc_info.value.credit_charged is False


def test_http_redirect_loop_exceeding_five_hops_is_rejected(
    mock_news_server: MockNewsServer,
) -> None:
    with pytest.raises(AppProblemException) as exc_info:
        fetch_html(
            f"{mock_news_server.base_url}/redirect/loop",
            allowed_test_origins=mock_news_server.allowed_origins,
        )
    assert exc_info.value.code == ErrorCode.SOURCE_UNREACHABLE


def test_http_layer6_guards_pdf_oversize_antibot_status_and_timeout(
    mock_news_server: MockNewsServer,
) -> None:
    allowed = mock_news_server.allowed_origins
    base = mock_news_server.base_url

    cases = [
        ("/binary/pdf", ErrorCode.NOT_HTML),
        ("/oversize", ErrorCode.NOT_HTML),
        ("/status/404", ErrorCode.SOURCE_NOT_FOUND),
        ("/status/403", ErrorCode.SOURCE_BLOCKED),
        ("/antibot", ErrorCode.SOURCE_BLOCKED),
        ("/status/500", ErrorCode.SOURCE_UNREACHABLE),
    ]
    for path, expected_code in cases:
        with pytest.raises(AppProblemException) as exc_info:
            fetch_html(f"{base}{path}", allowed_test_origins=allowed)
        assert exc_info.value.code == expected_code
        assert exc_info.value.credit_charged is False

    # Slow endpoint must raise SOURCE_TIMEOUT (504)
    with pytest.raises(AppProblemException) as exc_timeout:
        fetch_html(
            f"{base}/slow",
            read_timeout=0.3,
            allowed_test_origins=allowed,
        )
    assert exc_timeout.value.code == ErrorCode.SOURCE_TIMEOUT
    assert exc_timeout.value.status_code == 504


def test_valid_redirect_and_extraction_through_mock_server(
    mock_news_server: MockNewsServer,
) -> None:
    page = fetch_html(
        f"{mock_news_server.base_url}/redirect/ok",
        allowed_test_origins=mock_news_server.allowed_origins,
    )
    assert page.status_code == 200
    article = extract_article_from_html(
        page.html,
        page.final_url,
        allow_non_standard_ports=True,
    )
    assert article.word_count >= 150
    assert article.title.startswith("Harga Beras Naik")


def test_validator_rejects_oversized_url_over_2048_chars() -> None:
    with pytest.raises(AppProblemException) as exc_info:
        validate_and_normalize_url("https://news.detik.com/" + ("x" * 2049))
    assert exc_info.value.code == ErrorCode.INVALID_URL_FORMAT
