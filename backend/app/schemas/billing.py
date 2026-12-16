"""Pydantic v2 schemas for Account, Plans, Orders, Partner API, Admin & Maintenance (T21)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import OrderStatus, OrganizationStatus


class OrganizationResponse(BaseModel):
    """Partner API organization details (`docs/openapi.yaml` OrganizationResponse)."""

    id: uuid.UUID
    name: str
    status: OrganizationStatus
    api_quota_total: int = Field(..., ge=0)
    api_quota_used: int = Field(..., ge=0)
    quota_expires_at: datetime | None = None
    rate_limit_per_minute: int = Field(..., ge=1)
    rejection_reason: str | None = None
    created_at: datetime


class UserProfileResponse(BaseModel):
    """Authenticated user profile returned by `GET /me`."""

    id: uuid.UUID
    email: str
    role: Literal["user", "admin"]
    credit_balance: int = Field(..., ge=0)
    credit_reserved: int = Field(..., ge=0)
    organization: OrganizationResponse | None = None


class PlanItem(BaseModel):
    """Active B2C credit package or B2B Partner API plan."""

    id: uuid.UUID
    code: str
    name: str
    channel: Literal["web", "api"]
    price_idr: int = Field(..., ge=0)
    credits_or_quota: int = Field(..., ge=1)
    validity_days: int | None = Field(default=None, ge=1)
    rate_limit_per_minute: int = Field(..., ge=1)
    description: str | None = None
    is_active: bool


class PlanListResponse(BaseModel):
    """Wrapper for `GET /plans`."""

    items: list[PlanItem]


class CreateOrderRequest(BaseModel):
    """Payload for `POST /orders`."""

    plan_id: uuid.UUID
    org_id: uuid.UUID | None = None


class OrderSummary(BaseModel):
    """Summary order representation for `GET /orders`."""

    id: uuid.UUID
    order_code: str
    plan_name: str
    status: OrderStatus
    base_amount_idr: int = Field(..., ge=0)
    unique_code: int = Field(..., ge=1, le=99)
    payable_amount_idr: int = Field(..., ge=0)
    expires_at: datetime
    created_at: datetime


class OrderListResponse(BaseModel):
    """Wrapper for `GET /orders`."""

    items: list[OrderSummary]


class OrderDetailResponse(OrderSummary):
    """Detailed QRIS payment instructions and verification status."""

    merchant_name: str
    qris_image_url: str | None = None
    whatsapp_url: str
    operational_hours: str
    proof_url: str | None = None
    rejection_reason: str | None = None


class PartnerApplicationRequest(BaseModel):
    """Payload for `POST /partner/applications`."""

    name: str = Field(..., min_length=2, max_length=150)
    website: str | None = Field(default=None, max_length=300)
    use_case: str = Field(..., min_length=10, max_length=1000)
    contact_email: str = Field(..., min_length=5, max_length=254)
    requested_plan_code: str | None = Field(default=None, max_length=64)


class CreateApiKeyRequest(BaseModel):
    """Payload for `POST /partner/keys`."""

    label: str = Field(..., min_length=2, max_length=80)
    environment: Literal["test", "live"]


class ApiKeyMetadata(BaseModel):
    """Non-secret metadata for an organization API key."""

    id: uuid.UUID
    label: str
    environment: Literal["test", "live"]
    key_prefix: str
    created_at: datetime
    revoked_at: datetime | None = None
    last_used_at: datetime | None = None


class ApiKeyListResponse(BaseModel):
    """Wrapper for `GET /partner/keys`."""

    items: list[ApiKeyMetadata]


class CreateApiKeyResponse(ApiKeyMetadata):
    """One-time response including `raw_key` when creating a new Partner API key."""

    raw_key: str


class RejectReasonRequest(BaseModel):
    """Payload for admin order/partner rejection."""

    reason: str = Field(..., min_length=5, max_length=500)


class ApprovePartnerRequest(BaseModel):
    """Payload for `POST /admin/partners/{org_id}/approve`."""

    plan_id: uuid.UUID
    api_quota_total: int | None = Field(default=None, ge=1)
    quota_expires_at: datetime | None = None


class PaginatedAdminOrdersResponse(BaseModel):
    """Paginated FIFO queue returned by `GET /admin/orders`."""

    items: list[OrderDetailResponse]
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total_items: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)


class PaginatedAdminPartnersResponse(BaseModel):
    """Paginated organization applications returned by `GET /admin/partners`."""

    items: list[OrganizationResponse]
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total_items: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)


class AuditLogItem(BaseModel):
    """Single immutable admin audit trail record."""

    id: uuid.UUID
    actor_user_id: uuid.UUID
    action: str
    target_type: str
    target_id: str
    metadata: dict[str, Any]
    created_at: datetime


class PaginatedAuditLogsResponse(BaseModel):
    """Paginated audit trail returned by `GET /admin/audit-logs`."""

    items: list[AuditLogItem]
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total_items: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)


class MaintenanceCleanupResponse(BaseModel):
    """Summary returned by `POST /internal/maintenance/cleanup`."""

    released_reservations: int = Field(..., ge=0)
    expired_orders: int = Field(..., ge=0)
    purged_cache_entries: int = Field(..., ge=0)
    purged_rate_limit_buckets: int = Field(..., ge=0)
