"""FastAPI authentication, RBAC, scope, and internal cron dependencies (TRD §6, T14)."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppProblemException, ErrorCode
from app.core.security import (
    constant_time_equals,
    hash_api_key,
    is_disposable_email,
    verify_supabase_jwt,
)
from app.db.models import ApiKey, Organization, Plan, User
from app.db.session import get_db

DbSessionDep = Annotated[Session, Depends(get_db)]

DEFAULT_WEB_RATE_LIMIT = 10
DEFAULT_API_RATE_LIMIT = 10
WEB_DEFAULT_SCOPES: tuple[str, ...] = ("analyses:write", "analyses:read", "usage:read")


@dataclass(frozen=True)
class Principal:
    """Unified authenticated caller representing either a Web JWT user or B2B Partner API key."""

    channel: Literal["web", "api"]
    user_id: uuid.UUID | None
    org_id: uuid.UUID | None
    api_key_id: uuid.UUID | None
    role: str
    email: str | None
    scopes: tuple[str, ...]
    rate_limit_per_min: int

    @property
    def rate_limit_bucket_key(self) -> str:
        if self.channel == "api" and self.api_key_id is not None:
            return f"api:{self.api_key_id}"
        return f"user:{self.user_id}"


def extract_bearer_token(authorization: str | None) -> str | None:
    """Parse `Authorization: Bearer <token>` header safely."""
    if not authorization:
        return None
    parts = authorization.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


def get_current_web_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    """Authenticate a Web user via Supabase Bearer JWT and ensure verified `public.users` row."""
    token = extract_bearer_token(authorization)
    if not token:
        raise AppProblemException(ErrorCode.UNAUTHORIZED)

    claims = verify_supabase_jwt(token)
    if claims.email and is_disposable_email(claims.email):
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Domain email sekali pakai tidak diizinkan.",
        )

    user = db.get(User, claims.sub)
    if user is None:
        raise AppProblemException(ErrorCode.EMAIL_NOT_VERIFIED)

    if is_disposable_email(user.email):
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Domain email sekali pakai tidak diizinkan.",
        )

    request.state.principal_type = "web"
    return user


def require_admin(user: Annotated[User, Depends(get_current_web_user)]) -> User:
    """Require `role == 'admin'` on authenticated Web user."""
    if user.role != "admin":
        raise AppProblemException(ErrorCode.FORBIDDEN)
    return user


def _authenticate_api_key(request: Request, raw_api_key: str, db: Session) -> Principal:
    hashed = hash_api_key(raw_api_key.strip())
    stmt = select(ApiKey).where(ApiKey.key_hash == hashed, ApiKey.revoked_at.is_(None))
    api_key = db.execute(stmt).scalar_one_or_none()
    if api_key is None:
        raise AppProblemException(ErrorCode.UNAUTHORIZED)

    org = db.get(Organization, api_key.org_id)
    if org is None or org.status != "APPROVED":
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Organisasi Partner API belum disetujui atau sedang ditangguhkan.",
        )

    rate_limit = DEFAULT_API_RATE_LIMIT
    if org.plan_id is not None:
        plan = db.get(Plan, org.plan_id)
        if plan is not None and plan.rate_limit_per_min > 0:
            rate_limit = plan.rate_limit_per_min

    api_key.last_used_at = datetime.now(UTC)
    db.commit()

    request.state.principal_type = "api"
    return Principal(
        channel="api",
        user_id=None,
        org_id=org.id,
        api_key_id=api_key.id,
        role="partner",
        email=None,
        scopes=tuple(api_key.scopes or ()),
        rate_limit_per_min=rate_limit,
    )


def get_current_principal(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> Principal:
    """Authenticate dual-channel `/v1/*` callers via `X-API-Key` or `Authorization: Bearer`."""
    if x_api_key and x_api_key.strip():
        return _authenticate_api_key(request, x_api_key, db)

    if authorization:
        user = get_current_web_user(request=request, authorization=authorization, db=db)
        return Principal(
            channel="web",
            user_id=user.id,
            org_id=None,
            api_key_id=None,
            role=user.role,
            email=user.email,
            scopes=WEB_DEFAULT_SCOPES,
            rate_limit_per_min=DEFAULT_WEB_RATE_LIMIT,
        )

    raise AppProblemException(ErrorCode.UNAUTHORIZED)


class _ScopeChecker:
    """Module-level callable FastAPI dependency enforcing an API scope on Principal."""

    def __init__(self, scope: str) -> None:
        self._scope = scope

    def __call__(
        self,
        principal: Annotated[Principal, Depends(get_current_principal)],
    ) -> Principal:
        if self._scope not in principal.scopes:
            raise AppProblemException(
                ErrorCode.FORBIDDEN,
                detail=f"API key tidak memiliki izin scope '{self._scope}'.",
            )
        return principal


def require_scope(scope: str) -> Callable[..., Principal]:
    """Return a FastAPI dependency asserting `scope` is present on the active Principal."""
    return _ScopeChecker(scope)


def verify_internal_cron_secret(
    x_internal_cron_secret: Annotated[str | None, Header(alias="X-Internal-Cron-Secret")] = None,
) -> None:
    """Validate `X-Internal-Cron-Secret` header in constant time for maintenance endpoint."""
    expected = settings.INTERNAL_CRON_SECRET.strip()
    if not x_internal_cron_secret or not expected:
        raise AppProblemException(ErrorCode.UNAUTHORIZED)
    if not constant_time_equals(x_internal_cron_secret.strip(), expected):
        raise AppProblemException(ErrorCode.UNAUTHORIZED)
