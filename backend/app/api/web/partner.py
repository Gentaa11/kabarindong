"""Partner API application and `X-API-Key` lifecycle endpoints (`/partner/*`) (T21)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_web_user
from app.api.web.account import get_user_primary_organization, serialize_organization
from app.core.errors import AppProblemException, ErrorCode
from app.core.security import generate_api_key
from app.db.models import ApiKey, Organization, OrgMember, Plan, User
from app.db.session import get_db
from app.schemas.billing import (
    ApiKeyListResponse,
    ApiKeyMetadata,
    CreateApiKeyRequest,
    CreateApiKeyResponse,
    OrganizationResponse,
    PartnerApplicationRequest,
)

DEFAULT_PARTNER_SCOPES: list[str] = ["analyses:write", "analyses:read", "usage:read"]

router = APIRouter(prefix="/partner", tags=["Partner"])


def _to_api_key_metadata(key: ApiKey) -> ApiKeyMetadata:
    return ApiKeyMetadata(
        id=key.id,
        label=key.label,
        environment=cast(Literal["test", "live"], key.environment),
        key_prefix=key.key_prefix,
        created_at=key.created_at,
        revoked_at=key.revoked_at,
        last_used_at=key.last_used_at,
    )


@router.post(
    "/applications",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="submitPartnerApplication",
)
def submit_partner_application(
    payload: PartnerApplicationRequest,
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrganizationResponse:
    """Submit a by-approval B2B Partner API organization application (`status = PENDING`)."""
    existing = get_user_primary_organization(db, user.id)
    if existing is not None:
        raise AppProblemException(
            ErrorCode.CONFLICT,
            detail="Akun Anda sudah terhubung dengan pengajuan atau organisasi Partner API.",
        )

    requested_plan_id: uuid.UUID | None = None
    if payload.requested_plan_code and payload.requested_plan_code.strip():
        plan = db.execute(
            select(Plan).where(
                Plan.code == payload.requested_plan_code.strip(),
                Plan.channel == "api",
                Plan.is_active.is_(True),
            )
        ).scalar_one_or_none()
        if plan is not None:
            requested_plan_id = plan.id

    summary_parts = [payload.use_case.strip()]
    if payload.website and payload.website.strip():
        summary_parts.append(f"Website: {payload.website.strip()}")
    if payload.requested_plan_code and payload.requested_plan_code.strip():
        summary_parts.append(f"Paket diminta: {payload.requested_plan_code.strip()}")

    org = Organization(
        name=payload.name.strip(),
        org_type="lainnya",
        use_case_summary="\n".join(summary_parts),
        pic_contact=payload.contact_email.strip().lower(),
        status="PENDING",
        plan_id=requested_plan_id,
        api_quota_total=0,
        api_quota_used=0,
    )
    db.add(org)
    db.flush()

    db.add(OrgMember(user_id=user.id, org_id=org.id, role="owner"))
    db.commit()
    db.refresh(org)
    return serialize_organization(db, org)


@router.get(
    "/applications/me",
    response_model=OrganizationResponse,
    operation_id="getMyPartnerApplication",
)
def get_my_partner_application(
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrganizationResponse:
    """Return the Partner API organization status for the authenticated user."""
    org_pair = get_user_primary_organization(db, user.id)
    if org_pair is None:
        raise AppProblemException(
            ErrorCode.NOT_FOUND,
            detail="Anda belum mengajukan pendaftaran Partner API.",
        )
    return serialize_organization(db, org_pair[0])


@router.post(
    "/keys",
    response_model=CreateApiKeyResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="createPartnerApiKey",
)
def create_partner_api_key(
    payload: CreateApiKeyRequest,
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CreateApiKeyResponse:
    """Issue a new SHA-256 hashed API key for an APPROVED organization (raw_key shown once)."""
    org_pair = get_user_primary_organization(db, user.id)
    if org_pair is None:
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Anda belum tergabung dalam organisasi Partner API.",
        )
    org, membership = org_pair
    if org.status != "APPROVED":
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Organisasi harus berstatus APPROVED sebelum menerbitkan API key.",
        )
    if membership.role not in {"owner", "developer"}:
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Hanya peran owner atau developer yang dapat menerbitkan API key.",
        )

    generated = generate_api_key(payload.environment)
    api_key = ApiKey(
        org_id=org.id,
        created_by=user.id,
        label=payload.label.strip(),
        environment=payload.environment,
        key_prefix=generated.key_prefix,
        key_hash=generated.key_hash,
        scopes=list(DEFAULT_PARTNER_SCOPES),
    )
    db.add(api_key)
    db.commit()
    db.refresh(api_key)

    return CreateApiKeyResponse(
        id=api_key.id,
        label=api_key.label,
        environment=cast(Literal["test", "live"], api_key.environment),
        key_prefix=api_key.key_prefix,
        created_at=api_key.created_at,
        revoked_at=api_key.revoked_at,
        last_used_at=api_key.last_used_at,
        raw_key=generated.raw_key,
    )


@router.get("/keys", response_model=ApiKeyListResponse, operation_id="listPartnerApiKeys")
def list_partner_api_keys(
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ApiKeyListResponse:
    """List non-secret API key metadata for the user's organization."""
    org_pair = get_user_primary_organization(db, user.id)
    if org_pair is None:
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Anda belum tergabung dalam organisasi Partner API.",
        )
    org, _ = org_pair

    keys = (
        db.execute(
            select(ApiKey).where(ApiKey.org_id == org.id).order_by(ApiKey.created_at.desc())
        )
        .scalars()
        .all()
    )
    return ApiKeyListResponse(items=[_to_api_key_metadata(k) for k in keys])


@router.delete(
    "/keys/{key_id}",
    response_model=ApiKeyMetadata,
    operation_id="revokePartnerApiKey",
)
def revoke_partner_api_key(
    key_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_web_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ApiKeyMetadata:
    """Permanently revoke an organization's API key (owner/developer only)."""
    org_pair = get_user_primary_organization(db, user.id)
    if org_pair is None:
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Anda belum tergabung dalam organisasi Partner API.",
        )
    org, membership = org_pair
    if membership.role not in {"owner", "developer"}:
        raise AppProblemException(
            ErrorCode.FORBIDDEN,
            detail="Hanya peran owner atau developer yang dapat mencabut API key.",
        )

    api_key = db.execute(
        select(ApiKey).where(ApiKey.id == key_id, ApiKey.org_id == org.id)
    ).scalar_one_or_none()
    if api_key is None:
        raise AppProblemException(ErrorCode.NOT_FOUND, detail="API key tidak ditemukan.")

    if api_key.revoked_at is None:
        api_key.revoked_at = datetime.now(UTC)
        db.commit()
        db.refresh(api_key)

    return _to_api_key_metadata(api_key)
