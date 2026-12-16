"""HTTP fetcher with DNS-pinned anti-SSRF, manual redirect loop, and 5 MB limit (L5-L6, T13)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urljoin

import httpcore
import httpx

from app.core.errors import AppProblemException, ErrorCode
from app.scraper.validator import resolve_and_validate_public_ip, validate_and_normalize_url

MAX_REDIRECTS = 5
MAX_BYTES = 5 * 1024 * 1024  # 5 MB hard streaming cap
CONNECT_TIMEOUT_SECONDS = 5.0
READ_TIMEOUT_SECONDS = 10.0
DEFAULT_USER_AGENT = (
    "KabarindongBot/1.0 (+https://kabarindong.pages.dev; Indonesian News Sentiment Analyzer)"
)

ALLOWED_HTML_CONTENT_TYPES: tuple[str, ...] = (
    "text/html",
    "application/xhtml+xml",
)

# Anti-bot / CAPTCHA signatures — NEVER bypass; fail transparently with SOURCE_BLOCKED (TRD §6.4)
ANTI_BOT_MARKERS: tuple[str, ...] = (
    "cf-chl-bypass",
    "cf-turnstile",
    "/cdn-cgi/challenge-platform/",
    "just a moment...",
    "attention required! | cloudflare",
    "checking your browser before accessing",
    "g-recaptcha",
    "hcaptcha",
    "please verify you are a human",
)


@dataclass(frozen=True)
class FetchedPage:
    """Validated HTML response retrieved safely from a public news portal."""

    requested_url: str
    final_url: str
    status_code: int
    content_type: str
    html: str
    bytes_read: int


class _PinnedDNSBackend(httpcore.SyncBackend):
    """Custom httpcore SyncBackend that pins TCP connections to validated public IPs.

    Prevents DNS rebinding (TOCTOU) while preserving the original hostname for TLS SNI
    and X.509 certificate hostname verification.
    """

    def __init__(self, pinned_ips: dict[str, str]) -> None:
        super().__init__()
        self._pinned_ips = {k.lower(): v for k, v in pinned_ips.items()}

    def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Any = None,
    ) -> httpcore.NetworkStream:
        target_host = self._pinned_ips.get(host.lower(), host)
        return super().connect_tcp(
            host=target_host,
            port=port,
            timeout=timeout,
            local_address=local_address,
            socket_options=socket_options,
        )


def _has_anti_bot_challenge(html: str) -> bool:
    sample = html[:20_000].lower()
    return any(marker in sample for marker in ANTI_BOT_MARKERS)


def _is_html_content_type(content_type: str) -> bool:
    media_type = content_type.split(";", 1)[0].strip().lower()
    return any(media_type.startswith(prefix) for prefix in ALLOWED_HTML_CONTENT_TYPES)


def fetch_html(
    raw_url: str,
    *,
    max_redirects: int = MAX_REDIRECTS,
    max_bytes: int = MAX_BYTES,
    connect_timeout: float = CONNECT_TIMEOUT_SECONDS,
    read_timeout: float = READ_TIMEOUT_SECONDS,
    allowed_test_origins: frozenset[tuple[str, int]] = frozenset(),
) -> FetchedPage:
    """Fetch HTML via L1-L6 with DNS pinning, <= 5 manual redirects, and <= 5 MB streaming cap."""
    current_url = raw_url
    timeout = httpx.Timeout(
        connect=connect_timeout,
        read=read_timeout,
        write=5.0,
        pool=5.0,
    )
    headers = {
        "User-Agent": DEFAULT_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1",
        "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.5,en;q=0.3",
    }

    allow_non_standard = bool(allowed_test_origins)

    for hop in range(max_redirects + 1):
        validated = validate_and_normalize_url(
            current_url,
            allow_non_standard_ports=allow_non_standard,
        )
        effective_port = validated.port or (443 if validated.scheme == "https" else 80)

        if (validated.host, effective_port) in allowed_test_origins:
            pinned_ip = validated.host
        else:
            pinned_ip = resolve_and_validate_public_ip(validated.host)

        backend = _PinnedDNSBackend({validated.host: pinned_ip})
        transport = httpx.HTTPTransport(retries=0)
        # Bind our DNS-pinned backend onto the underlying httpcore connection pool
        transport._pool._network_backend = backend  # type: ignore[attr-defined]

        try:
            with httpx.Client(
                follow_redirects=False,
                timeout=timeout,
                transport=transport,
            ) as client:
                with client.stream("GET", validated.normalized_url, headers=headers) as resp:
                    status = resp.status_code

                    if status in {301, 302, 303, 307, 308}:
                        location = resp.headers.get("location", "").strip()
                        if not location:
                            raise AppProblemException(ErrorCode.SOURCE_UNREACHABLE)
                        if hop >= max_redirects:
                            raise AppProblemException(
                                ErrorCode.SOURCE_UNREACHABLE,
                                detail=(
                                    "Portal sumber melakukan terlalu banyak pengalihan (> 5 hop)."
                                ),
                            )
                        current_url = urljoin(validated.normalized_url, location)
                        continue

                    if status in {404, 410}:
                        raise AppProblemException(ErrorCode.SOURCE_NOT_FOUND)
                    if status in {403, 429}:
                        raise AppProblemException(ErrorCode.SOURCE_BLOCKED)
                    if status < 200 or status >= 300:
                        raise AppProblemException(ErrorCode.SOURCE_UNREACHABLE)

                    content_type = resp.headers.get("content-type", "")
                    if not _is_html_content_type(content_type):
                        raise AppProblemException(ErrorCode.NOT_HTML)

                    chunks: list[bytes] = []
                    total_bytes = 0
                    for chunk in resp.iter_bytes():
                        total_bytes += len(chunk)
                        if total_bytes > max_bytes:
                            raise AppProblemException(
                                ErrorCode.NOT_HTML,
                                detail="Ukuran halaman melebihi batas maksimum 5 MB.",
                            )
                        chunks.append(chunk)

                    raw_body = b"".join(chunks)
                    encoding = resp.encoding or "utf-8"
                    try:
                        html = raw_body.decode(encoding, errors="replace")
                    except LookupError:
                        html = raw_body.decode("utf-8", errors="replace")

                    if _has_anti_bot_challenge(html):
                        raise AppProblemException(ErrorCode.SOURCE_BLOCKED)

                    return FetchedPage(
                        requested_url=raw_url,
                        final_url=validated.normalized_url,
                        status_code=status,
                        content_type=content_type,
                        html=html,
                        bytes_read=total_bytes,
                    )
        except AppProblemException:
            raise
        except httpx.TimeoutException as exc:
            raise AppProblemException(ErrorCode.SOURCE_TIMEOUT) from exc
        except httpx.HTTPError as exc:
            raise AppProblemException(ErrorCode.SOURCE_UNREACHABLE) from exc

    raise AppProblemException(ErrorCode.SOURCE_UNREACHABLE)
