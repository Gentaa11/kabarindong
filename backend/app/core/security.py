"""Local Supabase JWT verification, SHA-256 API keys, and disposable email guard (TRD §6, T14)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

import jwt
from jwt import PyJWKClient, PyJWTError

from app.core.config import settings
from app.core.errors import AppProblemException, ErrorCode

ASYMMETRIC_ALGS: frozenset[str] = frozenset({"ES256", "RS256", "PS256"})

DISPOSABLE_EMAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "10minutemail.com",
        "10minutemail.net",
        "burnermail.io",
        "dispostable.com",
        "fakeinbox.com",
        "getnada.com",
        "guerrillamail.com",
        "guerrillamail.org",
        "maildrop.cc",
        "mailinator.com",
        "mailnesia.com",
        "mintemail.com",
        "mohmal.com",
        "sharklasers.com",
        "temp-mail.org",
        "tempmail.com",
        "throwawaymail.com",
        "trashmail.com",
        "yopmail.com",
        "yopmail.fr",
    }
)


@dataclass(frozen=True)
class JwtClaims:
    """Validated Supabase Auth JWT claims."""

    sub: uuid.UUID
    email: str
    role: str
    aud: str


@dataclass(frozen=True)
class GeneratedApiKey:
    """Newly minted Partner API key (raw_key is shown exactly once to the caller)."""

    raw_key: str
    key_prefix: str
    key_hash: str
    environment: Literal["test", "live"]


def is_disposable_email(email: str) -> bool:
    """Return True if the email address uses a known disposable/temporary email domain."""
    cleaned = (email or "").strip().lower()
    if "@" not in cleaned:
        return False
    domain = cleaned.rsplit("@", 1)[1]
    return any(
        domain == blocked or domain.endswith(f".{blocked}")
        for blocked in DISPOSABLE_EMAIL_DOMAINS
    )


@lru_cache(maxsize=4)
def get_jwks_client(jwks_url: str) -> PyJWKClient:
    """Return cached PyJWKClient (1-hour JWK set TTL per TRD §6.1)."""
    return PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=3600)


def verify_supabase_jwt(
    token: str,
    *,
    jwks_url: str | None = None,
    jwt_secret: str | None = None,
    expected_audience: str = "authenticated",
) -> JwtClaims:
    """Verify a Supabase Auth access token locally via JWKS (ES256/RS256) or HS256 fallback."""
    raw = (token or "").strip()
    if not raw:
        raise AppProblemException(ErrorCode.UNAUTHORIZED)

    try:
        header = jwt.get_unverified_header(raw)
    except PyJWTError as exc:
        raise AppProblemException(ErrorCode.UNAUTHORIZED) from exc

    alg = str(header.get("alg", "")).upper()
    try:
        if alg in ASYMMETRIC_ALGS:
            effective_jwks = (jwks_url or settings.SUPABASE_JWKS_URL).strip()
            if not effective_jwks:
                raise AppProblemException(ErrorCode.UNAUTHORIZED)
            signing_key = get_jwks_client(effective_jwks).get_signing_key_from_jwt(raw).key
            payload = jwt.decode(
                raw,
                signing_key,
                algorithms=[alg],
                audience=expected_audience,
                options={"require": ["sub", "exp", "aud"]},
            )
        elif alg == "HS256":
            effective_secret = (
                jwt_secret if jwt_secret is not None else settings.SUPABASE_JWT_SECRET
            )
            if not effective_secret:
                raise AppProblemException(ErrorCode.UNAUTHORIZED)
            payload = jwt.decode(
                raw,
                effective_secret,
                algorithms=["HS256"],
                audience=expected_audience,
                options={"require": ["sub", "exp", "aud"]},
            )
        else:
            raise AppProblemException(ErrorCode.UNAUTHORIZED)
    except AppProblemException:
        raise
    except (PyJWTError, ValueError, OSError) as exc:
        raise AppProblemException(ErrorCode.UNAUTHORIZED) from exc

    try:
        user_uuid = uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise AppProblemException(ErrorCode.UNAUTHORIZED) from exc

    return JwtClaims(
        sub=user_uuid,
        email=str(payload.get("email", "")).strip().lower(),
        role=str(payload.get("role", "authenticated")),
        aud=expected_audience,
    )


def hash_api_key(raw_key: str) -> str:
    """Compute SHA-256 hex digest (64 chars) of a Partner API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_api_key(environment: Literal["test", "live"] = "live") -> GeneratedApiKey:
    """Mint a 256-bit cryptographically secure Partner API key (`sk_test_` or `sk_live_`)."""
    prefix = "sk_test_" if environment == "test" else "sk_live_"
    raw_key = f"{prefix}{secrets.token_urlsafe(32)}"
    return GeneratedApiKey(
        raw_key=raw_key,
        key_prefix=raw_key[:12],
        key_hash=hash_api_key(raw_key),
        environment=environment,
    )


def constant_time_equals(a: str, b: str) -> bool:
    """Compare two secrets in constant time to prevent timing side-channels."""
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))
