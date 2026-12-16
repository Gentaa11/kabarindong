"""Account profile (`GET /me`) and active plans catalog (`GET /plans`) endpoints (T21)."""

from __future__ import annotations

from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import DEFAULT_API_RATE_LIMIT, get_current_web_user
from app.billing.credits import sweep_expired_reservations
from app.db.models import Organization, OrgMember, Plan, User
from app.db.session import get_db
from app.schemas.billing import (
    OrganizationResponse,
    PlanItem,
    PlanListResponse,
    UserProfileResponse,
)
from app.schemas.common import OrganizationStatus

router = APIRouter(tags=["Account & Plans"])


def serialize_organization(db: Session, org: Organization) -> OrganizationResponse:
    """Serialize an Organization ORM row including its effective rate_limit_per_minute."""
    rate_limit = DEFAULT_API_RATE_LIMIT
    if org.plan_id is not None:
        plan = db.get(Plan, org.plan_id)
        if plan is not None and plan.rate_limit_per_min > 0:
            rate_limit = int(plan.rate_limit_per_min)

    return OrganizationResponse(
        id=org.id,
        name=org.name,
        status=cast(OrganizationStatus, org.status),
        api_quota_total=int(org.api_quota_total),
        api_quota_used=int(org.api_quota_used),
        quota_expires_at=org.quota_expires_at,
        rate_limit_per_minute=rate_limit,
        rejection_reason=org.rejection_reason,
        created_at=org.created_at,
    )


def get_user_primary_organization(
    db: Session, user_id: object
) -> tuple[Organization, OrgMember] | None:
    """Return the user's primary Partner API organization and membership if any."""
    row = db.execute(
        select(Organization, OrgMember)
        .join(OrgMember, OrgMember.org_id == Organization.id)
        .where(OrgMember.user_id == user_id)
        .order_by(OrgMember.created_at.desc())
        .limit(1)
    ).first()
    if row is None:
        return None
    return row[0], row[1]


@router.get("/me", response_model=UserProfileResponse, operation_id="getCurrentUser")
def get_me(
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserProfileResponse:
    """Return verified user profile, role, fresh credit balance, and organization membership."""
    sweep_expired_reservations(db, user_id=user.id)
    fresh_user = db.get(User, user.id) or user

    org_pair = get_user_primary_organization(db, fresh_user.id)
    org_resp = serialize_organization(db, org_pair[0]) if org_pair is not None else None

    return UserProfileResponse(
        id=fresh_user.id,
        email=fresh_user.email,
        role=cast(Literal["user", "admin"], fresh_user.role),
        credit_balance=int(fresh_user.credit_balance),
        credit_reserved=int(fresh_user.credit_reserved),
        organization=org_resp,
    )


@router.get("/plans", response_model=PlanListResponse, operation_id="listPlans")
def list_plans(
    db: Annotated[Session, Depends(get_db)],
    channel: Annotated[Literal["web", "api"] | None, Query()] = None,
) -> PlanListResponse:
    """Return active B2C credit packages and B2B Partner API quota plans."""
    stmt = select(Plan).where(Plan.is_active.is_(True))
    if channel is not None:
        stmt = stmt.where(Plan.channel == channel)
    stmt = stmt.order_by(Plan.channel.asc(), Plan.price_idr.asc())

    plans = db.execute(stmt).scalars().all()
    items = [
        PlanItem(
            id=p.id,
            code=p.code,
            name=p.name,
            channel=cast(Literal["web", "api"], p.channel),
            price_idr=int(p.price_idr),
            credits_or_quota=int(p.credits_or_quota),
            validity_days=p.validity_days,
            rate_limit_per_minute=int(p.rate_limit_per_min),
            description=p.description or None,
            is_active=bool(p.is_active),
        )
        for p in plans
    ]
    return PlanListResponse(items=items)
