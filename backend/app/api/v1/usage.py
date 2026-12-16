"""Dual-channel usage & quota endpoint `GET /v1/usage` (TRD §5.1, T21)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import Principal, require_scope
from app.billing.credits import sweep_expired_reservations
from app.billing.rate_limit import check_and_increment_rate_limit
from app.core.errors import AppProblemException, ErrorCode
from app.db.models import Organization, User
from app.db.session import get_db
from app.schemas.common import UsageResponse

USAGE_RATE_LIMIT = 30

router = APIRouter(prefix="/v1", tags=["Usage"])


@router.get("/usage", response_model=UsageResponse, operation_id="getUsage")
def get_usage(
    response: Response,
    principal: Annotated[Principal, Depends(require_scope("usage:read"))],
    db: Annotated[Session, Depends(get_db)],
) -> UsageResponse:
    """Return Web credit balance/reserved or B2B Partner API quota & rate limit."""
    rl = check_and_increment_rate_limit(
        db,
        bucket_key=f"usage:{principal.rate_limit_bucket_key}",
        limit=max(USAGE_RATE_LIMIT, principal.rate_limit_per_min),
    )
    for key, value in rl.to_headers().items():
        response.headers[key] = value

    if principal.channel == "api":
        if principal.org_id is None:
            raise AppProblemException(ErrorCode.FORBIDDEN)
        org = db.get(Organization, principal.org_id)
        if org is None:
            raise AppProblemException(ErrorCode.NOT_FOUND, detail="Organisasi tidak ditemukan.")
        remaining = max(0, int(org.api_quota_total) - int(org.api_quota_used))
        response.headers["X-Quota-Remaining"] = str(remaining)
        return UsageResponse(
            channel="api",
            api_quota_total=int(org.api_quota_total),
            api_quota_used=int(org.api_quota_used),
            api_quota_remaining=remaining,
            quota_expires_at=org.quota_expires_at,
            rate_limit_per_minute=principal.rate_limit_per_min,
        )

    if principal.user_id is None:
        raise AppProblemException(ErrorCode.UNAUTHORIZED)
    sweep_expired_reservations(db, user_id=principal.user_id)
    user = db.get(User, principal.user_id)
    if user is None:
        raise AppProblemException(ErrorCode.EMAIL_NOT_VERIFIED)
    response.headers["X-Quota-Remaining"] = str(max(0, int(user.credit_balance)))
    return UsageResponse(
        channel="web",
        credit_balance=int(user.credit_balance),
        credit_reserved=int(user.credit_reserved),
        rate_limit_per_minute=principal.rate_limit_per_min,
    )
