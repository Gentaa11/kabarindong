"""Admin Partner API approval/rejection & audit-logs endpoints (`/admin/*`) (T21)."""

from __future__ import annotations

import math
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.api.web.account import serialize_organization
from app.core.errors import AppProblemException, ErrorCode
from app.db.models import AuditLog, Organization, Plan, User
from app.db.session import get_db
from app.schemas.billing import (
    ApprovePartnerRequest,
    AuditLogItem,
    OrganizationResponse,
    PaginatedAdminPartnersResponse,
    PaginatedAuditLogsResponse,
    RejectReasonRequest,
)
from app.schemas.common import OrganizationStatus

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/partners",
    response_model=PaginatedAdminPartnersResponse,
    operation_id="listAdminPartners",
)
def list_admin_partners(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    status: Annotated[OrganizationStatus | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedAdminPartnersResponse:
    """List Partner API organization applications with optional status filter."""
    count_stmt = select(func.count()).select_from(Organization)
    list_stmt = select(Organization)
    if status is not None:
        count_stmt = count_stmt.where(Organization.status == status)
        list_stmt = list_stmt.where(Organization.status == status)

    total_items = int(db.execute(count_stmt).scalar_one())
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 0

    orgs = (
        db.execute(
            list_stmt.order_by(Organization.created_at.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    items = [serialize_organization(db, org) for org in orgs]
    return PaginatedAdminPartnersResponse(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )


@router.post(
    "/partners/{org_id}/approve",
    response_model=OrganizationResponse,
    operation_id="approveAdminPartner",
)
def approve_admin_partner(
    org_id: uuid.UUID,
    payload: ApprovePartnerRequest,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> OrganizationResponse:
    """Approve a Partner API organization, assign plan & initial quota, and log audit."""
    org = db.execute(
        select(Organization).where(Organization.id == org_id).with_for_update()
    ).scalar_one_or_none()
    if org is None:
        db.rollback()
        raise AppProblemException(ErrorCode.NOT_FOUND, detail="Organisasi mitra tidak ditemukan.")

    plan = db.get(Plan, payload.plan_id)
    if plan is None or not plan.is_active or plan.channel != "api":
        db.rollback()
        raise AppProblemException(
            ErrorCode.VALIDATION_ERROR,
            detail="Paket Partner API yang dipilih tidak valid atau tidak aktif.",
        )

    now = datetime.now(UTC)
    quota_total = (
        int(payload.api_quota_total)
        if payload.api_quota_total is not None
        else int(plan.credits_or_quota)
    )
    validity_days = int(plan.validity_days or 30)
    quota_expires_at = payload.quota_expires_at or (now + timedelta(days=validity_days))

    org.status = "APPROVED"
    org.plan_id = plan.id
    org.api_quota_total = quota_total
    org.quota_expires_at = quota_expires_at
    org.rejection_reason = None
    org.updated_at = now

    db.add(
        AuditLog(
            actor_id=admin.id,
            action="PARTNER_APPROVED",
            target_type="organization",
            target_id=str(org.id),
            note=f"Persetujuan mitra API {org.name} ({plan.code})",
            metadata_={
                "org_name": org.name,
                "plan_code": plan.code,
                "api_quota_total": quota_total,
                "quota_expires_at": quota_expires_at.isoformat(),
            },
        )
    )
    db.commit()
    db.refresh(org)
    return serialize_organization(db, org)


@router.post(
    "/partners/{org_id}/reject",
    response_model=OrganizationResponse,
    operation_id="rejectAdminPartner",
)
def reject_admin_partner(
    org_id: uuid.UUID,
    payload: RejectReasonRequest,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> OrganizationResponse:
    """Reject a Partner API application with mandatory reason and immutable audit log."""
    org = db.execute(
        select(Organization).where(Organization.id == org_id).with_for_update()
    ).scalar_one_or_none()
    if org is None:
        db.rollback()
        raise AppProblemException(ErrorCode.NOT_FOUND, detail="Organisasi mitra tidak ditemukan.")

    clean_reason = payload.reason.strip()
    org.status = "REJECTED"
    org.rejection_reason = clean_reason
    org.updated_at = datetime.now(UTC)

    db.add(
        AuditLog(
            actor_id=admin.id,
            action="PARTNER_REJECTED",
            target_type="organization",
            target_id=str(org.id),
            note=clean_reason,
            metadata_={
                "org_name": org.name,
                "reason": clean_reason,
            },
        )
    )
    db.commit()
    db.refresh(org)
    return serialize_organization(db, org)


@router.get(
    "/audit-logs",
    response_model=PaginatedAuditLogsResponse,
    operation_id="listAdminAuditLogs",
)
def list_admin_audit_logs(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedAuditLogsResponse:
    """Return paginated immutable admin audit logs ordered newest first."""
    total_items = int(db.execute(select(func.count()).select_from(AuditLog)).scalar_one())
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 0

    logs = (
        db.execute(
            select(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )

    items = [
        AuditLogItem(
            id=entry.id,
            actor_user_id=entry.actor_id,
            action=entry.action,
            target_type=entry.target_type,
            target_id=entry.target_id,
            metadata=dict(entry.metadata_ or {}),
            created_at=entry.created_at,
        )
        for entry in logs
    ]
    return PaginatedAuditLogsResponse(
        items=items,
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )
