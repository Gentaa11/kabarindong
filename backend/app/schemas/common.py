"""Shared Pydantic v2 schemas aligned with docs/openapi.yaml (T06)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.core.errors import ErrorCode

SentimentLabel = Literal["positive", "neutral", "negative"]
OrderStatus = Literal[
    "MENUNGGU_PEMBAYARAN",
    "MENUNGGU_VERIFIKASI",
    "DISETUJUI",
    "DITOLAK",
    "KEDALUWARSA",
]
OrganizationStatus = Literal["PENDING", "APPROVED", "REJECTED", "SUSPENDED"]


class ProblemDetails(BaseModel):
    """RFC 7807 `application/problem+json` response schema."""

    type: str = Field(..., examples=["https://kabarindong.docs/errors/source-blocked"])
    title: str
    status: int = Field(..., ge=400, le=599)
    detail: str
    instance: str
    code: ErrorCode
    credit_charged: bool = False
    request_id: str


class HealthResponse(BaseModel):
    """Response schema for `GET /v1/health`."""

    status: Literal["ok", "degraded"]
    database: Literal["connected", "disconnected"]
    model_backend: Literal["dummy", "svm", "indobert"]
    model_version: str
    uptime_seconds: int = Field(..., ge=0)


class UsageResponse(BaseModel):
    """Response schema for `GET /v1/usage`."""

    channel: Literal["web", "api"]
    credit_balance: int | None = Field(default=None, ge=0)
    credit_reserved: int | None = Field(default=None, ge=0)
    api_quota_total: int | None = Field(default=None, ge=0)
    api_quota_used: int | None = Field(default=None, ge=0)
    api_quota_remaining: int | None = Field(default=None, ge=0)
    quota_expires_at: datetime | None = None
    rate_limit_per_minute: int = Field(..., ge=1)
