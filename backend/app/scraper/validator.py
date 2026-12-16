"""URL validation layers L1-L5: syntax, scheme, normalization, blocklist & anti-SSRF (T13)."""

from __future__ import annotations

import hashlib
import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.core.errors import AppProblemException, ErrorCode

MAX_URL_LENGTH = 2048
ALLOWED_SCHEMES: frozenset[str] = frozenset({"http", "https"})
ALLOWED_PORTS: frozenset[int | None] = frozenset({None, 80, 443})

# L4 non-news domains (social media, video platforms, marketplaces, messaging/file hosts)
BLOCKED_DOMAINS: frozenset[str] = frozenset(
    {
        "facebook.com",
        "fb.com",
        "instagram.com",
        "twitter.com",
        "x.com",
        "tiktok.com",
        "threads.net",
        "linkedin.com",
        "reddit.com",
        "pinterest.com",
        "youtube.com",
        "youtu.be",
        "vimeo.com",
        "dailymotion.com",
        "twitch.tv",
        "tokopedia.com",
        "shopee.co.id",
        "shopee.com",
        "bukalapak.com",
        "lazada.co.id",
        "blibli.com",
        "amazon.com",
        "wa.me",
        "whatsapp.com",
        "t.me",
        "telegram.org",
        "drive.google.com",
        "docs.google.com",
    }
)

# L3 tracking query parameters removed during canonical normalization
TRACKING_QUERY_KEYS: frozenset[str] = frozenset(
    {
        "fbclid",
        "gclid",
        "_ga",
        "_gl",
        "ref",
        "s",
        "m",
        "mc_cid",
        "mc_eid",
        "igshid",
        "yclid",
        "msclkid",
    }
)

_SCHEME_PREFIX_RE = re.compile(
    r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*://|(?:file|ftp|javascript|data|mailto|tel|blob|about):)",
    re.IGNORECASE,
)
_WHITESPACE_OR_CTRL_RE = re.compile(r"[\s\x00-\x1f\x7f]")
_HEX_OR_DEC_INT_RE = re.compile(r"^(?:0x[0-9a-fA-F]+|\d+)$")
_OCTAL_IPV4_RE = re.compile(r"^(?:0[0-7]+|0)(?:\.(?:0[0-7]+|\d+)){3}$")


@dataclass(frozen=True)
class ValidatedUrl:
    """Normalized URL after passing L1-L4 validation."""

    normalized_url: str
    scheme: str
    host: str
    port: int | None
    path: str
    url_hash: str


def compute_url_hash(canonical_url: str) -> str:
    """Compute SHA-256 hex digest (64 chars) of a normalized canonical URL."""
    return hashlib.sha256(canonical_url.encode("utf-8")).hexdigest()


def _parse_obfuscated_ipv4(host: str) -> ipaddress.IPv4Address | None:
    """Detect decimal (e.g. 2130706433), hex (0x7f000001), or octal IPv4 literal forms."""
    if _HEX_OR_DEC_INT_RE.match(host):
        try:
            value = int(host, 0)
        except ValueError:
            return None
        if 0 <= value <= 0xFFFFFFFF:
            return ipaddress.IPv4Address(value)
    if _OCTAL_IPV4_RE.match(host):
        parts = host.split(".")
        try:
            octets = [
                int(part, 8) if part.startswith("0") and len(part) > 1 else int(part)
                for part in parts
            ]
        except ValueError:
            return None
        if all(0 <= octet <= 255 for octet in octets):
            return ipaddress.IPv4Address(".".join(str(o) for o in octets))
    return None


def is_ip_public(ip_str: str) -> bool:
    """Return True strictly for globally routable public IPv4/IPv6 addresses."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped

    return bool(
        ip.is_global
        and not ip.is_private
        and not ip.is_loopback
        and not ip.is_link_local
        and not ip.is_multicast
        and not ip.is_reserved
        and not ip.is_unspecified
    )


def _is_blocked_domain(host: str) -> bool:
    return any(host == domain or host.endswith(f".{domain}") for domain in BLOCKED_DOMAINS)


def _is_tracking_param(key: str) -> bool:
    lower = key.lower()
    return lower.startswith("utm_") or lower in TRACKING_QUERY_KEYS


def validate_and_normalize_url(
    raw_url: str,
    *,
    allow_non_standard_ports: bool = False,
) -> ValidatedUrl:
    """Validate and normalize URL through layers L1-L4 (TRD §7.1)."""
    candidate = (raw_url or "").strip()

    # L1: length, whitespace/control chars, auto https:// prefix
    if not candidate or len(candidate) < 4 or len(candidate) > MAX_URL_LENGTH:
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT)
    if _WHITESPACE_OR_CTRL_RE.search(candidate):
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT)

    if not _SCHEME_PREFIX_RE.match(candidate):
        candidate = f"https://{candidate}"

    try:
        parsed = urlsplit(candidate)
    except ValueError as exc:
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT) from exc

    # L2: scheme, credentials, port
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise AppProblemException(ErrorCode.UNSUPPORTED_SCHEME)

    if parsed.username is not None or parsed.password is not None:
        raise AppProblemException(
            ErrorCode.INVALID_URL_FORMAT,
            detail="URL tidak boleh menyertakan kredensial username atau password.",
        )

    try:
        port = parsed.port
    except ValueError as exc:
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT) from exc

    if not allow_non_standard_ports and port not in ALLOWED_PORTS:
        raise AppProblemException(ErrorCode.UNSUPPORTED_SCHEME)

    raw_host = parsed.hostname
    if not raw_host:
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT)

    # L3: IDNA + lowercase host, strip default ports, tracking params & fragment
    try:
        # Preserve raw IPv6 literal if already a valid IP address
        ipaddress.ip_address(raw_host)
        host = raw_host.lower()
    except ValueError:
        try:
            host = raw_host.rstrip(".").encode("idna").decode("ascii").lower()
        except UnicodeError as exc:
            raise AppProblemException(ErrorCode.INVALID_URL_FORMAT) from exc

    if not host:
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT)

    # Reject clearly malformed hostnames (must be IP, obfuscated IP, localhost, or contain a dot)
    is_literal_ip = False
    try:
        ipaddress.ip_address(host)
        is_literal_ip = True
    except ValueError:
        is_literal_ip = _parse_obfuscated_ipv4(host) is not None

    if not is_literal_ip and host != "localhost" and "." not in host:
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT)

    # L4: block non-news domains (social media, video, marketplaces)
    if _is_blocked_domain(host):
        raise AppProblemException(ErrorCode.BLOCKED_DOMAIN)

    effective_port: int | None = port
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        effective_port = None

    host_netloc = f"[{host}]" if ":" in host else host
    netloc = f"{host_netloc}:{effective_port}" if effective_port is not None else host_netloc

    filtered_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if not _is_tracking_param(k)
    ]
    clean_query = urlencode(filtered_query, doseq=True)
    clean_path = parsed.path or "/"

    normalized_url = urlunsplit((scheme, netloc, clean_path, clean_query, ""))
    return ValidatedUrl(
        normalized_url=normalized_url,
        scheme=scheme,
        host=host,
        port=effective_port,
        path=clean_path,
        url_hash=compute_url_hash(normalized_url),
    )


def resolve_and_validate_public_ip(host: str) -> str:
    """Layer L5 anti-SSRF: resolve DNS and verify EVERY resolved IP is globally public."""
    normalized = host.strip().rstrip(".").lower()
    if not normalized:
        raise AppProblemException(ErrorCode.INVALID_URL_FORMAT)

    if (
        normalized == "localhost"
        or normalized.endswith(".localhost")
        or normalized.endswith(".local")
        or normalized.endswith(".internal")
    ):
        raise AppProblemException(ErrorCode.PRIVATE_ADDRESS)

    # Direct IPv4/IPv6 literal check
    try:
        ip = ipaddress.ip_address(normalized)
        if not is_ip_public(str(ip)):
            raise AppProblemException(ErrorCode.PRIVATE_ADDRESS)
        return str(ip)
    except ValueError:
        pass

    # Obfuscated decimal / hex / octal IPv4 literal check
    obfuscated = _parse_obfuscated_ipv4(normalized)
    if obfuscated is not None:
        if not is_ip_public(str(obfuscated)):
            raise AppProblemException(ErrorCode.PRIVATE_ADDRESS)
        return str(obfuscated)

    try:
        infos = socket.getaddrinfo(normalized, None, type=socket.SOCK_STREAM)
    except (socket.gaierror, OSError) as exc:
        raise AppProblemException(ErrorCode.DNS_FAILED) from exc

    valid_ips: list[str] = []
    for info in infos:
        sockaddr = info[4]
        ip_str = str(sockaddr[0])
        if not is_ip_public(ip_str):
            raise AppProblemException(ErrorCode.PRIVATE_ADDRESS)
        if ip_str not in valid_ips:
            valid_ips.append(ip_str)

    if not valid_ips:
        raise AppProblemException(ErrorCode.DNS_FAILED)

    return valid_ips[0]
