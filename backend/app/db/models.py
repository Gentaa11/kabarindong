"""SQLAlchemy 2.0 ORM models for all 14 Kabarindong PostgreSQL tables (TRD §4.2, T07)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base declarative class for all Kabarindong ORM models."""


class User(Base):
    """1. public.users — synced from auth.users via trg_auth_user_verified."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
        CheckConstraint("credit_balance >= 0", name="ck_users_credit_balance_nonneg"),
        CheckConstraint("credit_reserved >= 0", name="ck_users_credit_reserved_nonneg"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    name: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default=text("''"))
    auth_provider: Mapped[str] = mapped_column(
        Text, nullable=False, default="email", server_default=text("'email'")
    )
    role: Mapped[str] = mapped_column(
        Text, nullable=False, default="user", server_default=text("'user'")
    )
    credit_balance: Mapped[int] = mapped_column(
        Integer, nullable=False, default=3, server_default=text("3")
    )
    credit_reserved: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class Plan(Base):
    """2. public.plans — B2C one-time credit packages & B2B API quota plans."""

    __tablename__ = "plans"
    __table_args__ = (
        CheckConstraint("channel IN ('web', 'api')", name="ck_plans_channel"),
        CheckConstraint("price_idr >= 0", name="ck_plans_price_nonneg"),
        CheckConstraint("credits_or_quota > 0", name="ck_plans_credits_pos"),
        CheckConstraint(
            "validity_days IS NULL OR validity_days > 0", name="ck_plans_validity_pos"
        ),
        CheckConstraint("rate_limit_per_min > 0", name="ck_plans_rate_limit_pos"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    code: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[str] = mapped_column(Text, nullable=False)
    price_idr: Mapped[int] = mapped_column(Integer, nullable=False)
    credits_or_quota: Mapped[int] = mapped_column(Integer, nullable=False)
    validity_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rate_limit_per_min: Mapped[int] = mapped_column(
        Integer, nullable=False, default=10, server_default=text("10")
    )
    description: Mapped[str] = mapped_column(
        Text, nullable=False, default="", server_default=text("''")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("TRUE")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class Organization(Base):
    """3. public.organizations — B2B Partner API organizations (by-approval)."""

    __tablename__ = "organizations"
    __table_args__ = (
        CheckConstraint(
            "org_type IN ('humas', 'kampus', 'media', 'riset', 'swasta', 'lainnya')",
            name="ck_organizations_org_type",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED', 'SUSPENDED')",
            name="ck_organizations_status",
        ),
        CheckConstraint("api_quota_total >= 0", name="ck_organizations_quota_total"),
        CheckConstraint("api_quota_used >= 0", name="ck_organizations_quota_used"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    org_type: Mapped[str] = mapped_column(Text, nullable=False)
    use_case_summary: Mapped[str] = mapped_column(Text, nullable=False)
    pic_contact: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="PENDING", server_default=text("'PENDING'")
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.plans.id"), nullable=True
    )
    api_quota_total: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    api_quota_used: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    quota_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class OrgMember(Base):
    """4. public.org_members — multi-role organization membership."""

    __tablename__ = "org_members"
    __table_args__ = (
        CheckConstraint("role IN ('owner', 'developer', 'viewer')", name="ck_org_members_role"),
        {"schema": "public"},
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id", ondelete="CASCADE"), primary_key=True
    )
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.organizations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    role: Mapped[str] = mapped_column(
        Text, nullable=False, default="owner", server_default=text("'owner'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class ApiKey(Base):
    """5. public.api_keys — SHA-256 hashed Partner API keys."""

    __tablename__ = "api_keys"
    __table_args__ = (
        CheckConstraint("environment IN ('test', 'live')", name="ck_api_keys_env"),
        Index(
            "idx_api_keys_org_active",
            "org_id",
            postgresql_where=text("revoked_at IS NULL"),
        ),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("public.organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id"), nullable=False
    )
    label: Mapped[str] = mapped_column(
        Text, nullable=False, default="Default Key", server_default=text("'Default Key'")
    )
    environment: Mapped[str] = mapped_column(
        Text, nullable=False, default="live", server_default=text("'live'")
    )
    key_prefix: Mapped[str] = mapped_column(Text, nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    scopes: Mapped[list[str]] = mapped_column(
        ARRAY(Text),
        nullable=False,
        server_default=text("ARRAY['analyses:write', 'analyses:read', 'usage:read']"),
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class Order(Base):
    """6. public.orders — provider-agnostic orders (manual_qris / midtrans)."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("provider IN ('manual_qris', 'midtrans')", name="ck_orders_provider"),
        CheckConstraint("base_amount > 0", name="ck_orders_base_amount"),
        CheckConstraint("unique_code BETWEEN 0 AND 99", name="ck_orders_unique_code"),
        CheckConstraint("payable_amount > 0", name="ck_orders_payable_amount"),
        CheckConstraint(
            "status IN ('MENUNGGU_PEMBAYARAN', 'MENUNGGU_VERIFIKASI', "
            "'DISETUJUI', 'DITOLAK', 'KEDALUWARSA')",
            name="ck_orders_status",
        ),
        Index(
            "uq_orders_active_payable_amount",
            "payable_amount",
            unique=True,
            postgresql_where=text("status IN ('MENUNGGU_PEMBAYARAN', 'MENUNGGU_VERIFIKASI')"),
        ),
        Index("idx_orders_status_created", "status", "created_at"),
        Index("idx_orders_user_created", "user_id", "created_at"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    order_code: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id"), nullable=False
    )
    org_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.organizations.id"), nullable=True
    )
    plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.plans.id"), nullable=False
    )
    provider: Mapped[str] = mapped_column(
        Text, nullable=False, default="manual_qris", server_default=text("'manual_qris'")
    )
    provider_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    base_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    unique_code: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    payable_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="MENUNGGU_PEMBAYARAN",
        server_default=text("'MENUNGGU_PEMBAYARAN'"),
    )
    proof_storage_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confirmed_by_user_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class CreditReservation(Base):
    """7. public.credit_reservations — 5-minute TTL atomic credit holds."""

    __tablename__ = "credit_reservations"
    __table_args__ = (
        CheckConstraint(
            "status IN ('RESERVED', 'COMMITTED', 'RELEASED')",
            name="ck_credit_reservations_status",
        ),
        Index(
            "idx_credit_res_active_exp",
            "expires_at",
            postgresql_where=text("status = 'RESERVED'"),
        ),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="RESERVED", server_default=text("'RESERVED'")
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CreditTransaction(Base):
    """8. public.credit_transactions — append-only credit ledger."""

    __tablename__ = "credit_transactions"
    __table_args__ = (
        CheckConstraint("amount <> 0", name="ck_credit_tx_nonzero"),
        CheckConstraint(
            "reason IN ('SIGNUP_BONUS', 'ANALYSIS_USAGE', 'ORDER_TOPUP', "
            "'ADMIN_ADJUSTMENT', 'REFUND')",
            name="ck_credit_tx_reason",
        ),
        Index("idx_credit_tx_user_created", "user_id", "created_at"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id"), nullable=False
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    reference_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class AuditLog(Base):
    """9. public.audit_logs — permanent trail for admin QRIS & partner actions."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_audit_logs_created", "created_at"),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(Text, nullable=False)
    target_type: Mapped[str] = mapped_column(Text, nullable=False)
    target_id: Mapped[str] = mapped_column(Text, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class Analysis(Base):
    """10. public.analyses — versioned JSONB K1-K8 analysis records."""

    __tablename__ = "analyses"
    __table_args__ = (
        CheckConstraint("channel IN ('web', 'api')", name="ck_analyses_channel"),
        CheckConstraint("input_type IN ('url', 'text')", name="ck_analyses_input_type"),
        CheckConstraint("label IN ('positive', 'neutral', 'negative')", name="ck_analyses_label"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_analyses_confidence"),
        CheckConstraint("net_tone >= -1 AND net_tone <= 1", name="ck_analyses_net_tone"),
        CheckConstraint("intensity >= 0 AND intensity <= 1", name="ck_analyses_intensity"),
        CheckConstraint("processing_ms >= 0", name="ck_analyses_processing_ms"),
        CheckConstraint("user_id IS NOT NULL OR org_id IS NOT NULL", name="chk_analyses_owner"),
        Index("idx_analyses_user_created", "user_id", "created_at"),
        Index("idx_analyses_org_created", "org_id", "created_at"),
        Index(
            "idx_analyses_user_urlhash_created",
            "user_id",
            "url_hash",
            "created_at",
            postgresql_where=text("url_hash IS NOT NULL"),
        ),
        Index(
            "idx_analyses_org_urlhash_created",
            "org_id",
            "url_hash",
            "created_at",
            postgresql_where=text("url_hash IS NOT NULL"),
        ),
        Index("idx_analyses_user_label", "user_id", "label", "created_at"),
        {"schema": "public"},
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id"), nullable=True
    )
    org_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.organizations.id"), nullable=True
    )
    api_key_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.api_keys.id"), nullable=True
    )
    channel: Mapped[str] = mapped_column(Text, nullable=False)
    input_type: Mapped[str] = mapped_column(Text, nullable=False)
    canonical_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    url_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    portal: Mapped[str | None] = mapped_column(Text, nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    net_tone: Mapped[float] = mapped_column(Float, nullable=False)
    intensity: Mapped[float] = mapped_column(Float, nullable=False)
    is_mixed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("FALSE")
    )
    low_confidence: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("FALSE")
    )
    result: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    schema_version: Mapped[str] = mapped_column(
        Text, nullable=False, default="1.0", server_default=text("'1.0'")
    )
    model_version: Mapped[str] = mapped_column(Text, nullable=False)
    processing_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class AnalysisCache(Base):
    """11. public.analysis_cache — strict 24-hour TTL cache."""

    __tablename__ = "analysis_cache"
    __table_args__ = (
        Index("idx_analysis_cache_exp", "expires_at"),
        {"schema": "public"},
    )

    url_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    canonical_url: Mapped[str] = mapped_column(Text, nullable=False)
    model_version: Mapped[str] = mapped_column(Text, nullable=False)
    result_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class Job(Base):
    """12. public.jobs — Upgrade 1 ready table for async/batch processing."""

    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED')",
            name="ck_jobs_status",
        ),
        {"schema": "public"},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id"), nullable=True
    )
    org_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.organizations.id"), nullable=True
    )
    job_type: Mapped[str] = mapped_column(
        Text, nullable=False, default="single_analysis", server_default=text("'single_analysis'")
    )
    status: Mapped[str] = mapped_column(
        Text, nullable=False, default="QUEUED", server_default=text("'QUEUED'")
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    analysis_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("public.analyses.id"), nullable=True
    )
    error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )


class RateLimitBucket(Base):
    """13. public.rate_limit_buckets — Postgres sliding-window rate limit counters."""

    __tablename__ = "rate_limit_buckets"
    __table_args__ = (
        Index("idx_rl_window_start", "window_start"),
        {"schema": "public"},
    )

    bucket_key: Mapped[str] = mapped_column(Text, primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    request_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )


class UsageLog(Base):
    """14. public.usage_logs — API request telemetry and latency log."""

    __tablename__ = "usage_logs"
    __table_args__ = (
        Index("idx_usage_logs_created", "created_at"),
        {"schema": "public"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.users.id"), nullable=True
    )
    api_key_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("public.api_keys.id"), nullable=True
    )
    endpoint: Mapped[str] = mapped_column(Text, nullable=False)
    status_code: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("NOW()")
    )
