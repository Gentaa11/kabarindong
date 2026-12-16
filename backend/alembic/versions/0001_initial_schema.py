"""Initial 14-table Kabarindong schema, Trigger 3 credits & RLS deny-all (TRD §4.2-4.4, T07).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-16
"""

from __future__ import annotations

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: tuple[str, ...] | None = None
depends_on: tuple[str, ...] | None = None

UPGRADE_STATEMENTS: tuple[str, ...] = (
    'CREATE EXTENSION IF NOT EXISTS "pgcrypto";',
    # 1. USERS
    """
    CREATE TABLE public.users (
        id              UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
        email           TEXT NOT NULL UNIQUE,
        name            TEXT NOT NULL DEFAULT '',
        auth_provider   TEXT NOT NULL DEFAULT 'email',
        role            TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
        credit_balance  INTEGER NOT NULL DEFAULT 3 CHECK (credit_balance >= 0),
        credit_reserved INTEGER NOT NULL DEFAULT 0 CHECK (credit_reserved >= 0),
        created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    # 2. PLANS
    """
    CREATE TABLE public.plans (
        id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        code               TEXT NOT NULL UNIQUE,
        name               TEXT NOT NULL,
        channel            TEXT NOT NULL CHECK (channel IN ('web', 'api')),
        price_idr          INTEGER NOT NULL CHECK (price_idr >= 0),
        credits_or_quota   INTEGER NOT NULL CHECK (credits_or_quota > 0),
        validity_days      INTEGER NULL CHECK (validity_days IS NULL OR validity_days > 0),
        rate_limit_per_min INTEGER NOT NULL DEFAULT 10 CHECK (rate_limit_per_min > 0),
        description        TEXT NOT NULL DEFAULT '',
        is_active          BOOLEAN NOT NULL DEFAULT TRUE,
        created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    # 3. ORGANIZATIONS
    """
    CREATE TABLE public.organizations (
        id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        name             TEXT NOT NULL,
        org_type         TEXT NOT NULL CHECK (
                             org_type IN ('humas', 'kampus', 'media', 'riset', 'swasta', 'lainnya')
                         ),
        use_case_summary TEXT NOT NULL,
        pic_contact      TEXT NOT NULL,
        status           TEXT NOT NULL DEFAULT 'PENDING' CHECK (
                             status IN ('PENDING', 'APPROVED', 'REJECTED', 'SUSPENDED')
                         ),
        rejection_reason TEXT NULL,
        plan_id          UUID NULL REFERENCES public.plans(id),
        api_quota_total  INTEGER NOT NULL DEFAULT 0 CHECK (api_quota_total >= 0),
        api_quota_used   INTEGER NOT NULL DEFAULT 0 CHECK (api_quota_used >= 0),
        quota_expires_at TIMESTAMPTZ NULL,
        created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    # 4. ORG_MEMBERS
    """
    CREATE TABLE public.org_members (
        user_id    UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
        org_id     UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
        role       TEXT NOT NULL DEFAULT 'owner' CHECK (role IN ('owner', 'developer', 'viewer')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        PRIMARY KEY (user_id, org_id)
    );
    """,
    # 5. API_KEYS
    """
    CREATE TABLE public.api_keys (
        id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        org_id       UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
        created_by   UUID NOT NULL REFERENCES public.users(id),
        label        TEXT NOT NULL DEFAULT 'Default Key',
        environment  TEXT NOT NULL DEFAULT 'live' CHECK (environment IN ('test', 'live')),
        key_prefix   TEXT NOT NULL,
        key_hash     CHAR(64) NOT NULL UNIQUE,
        scopes       TEXT[] NOT NULL DEFAULT ARRAY['analyses:write', 'analyses:read', 'usage:read'],
        revoked_at   TIMESTAMPTZ NULL,
        last_used_at TIMESTAMPTZ NULL,
        created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    """
    CREATE INDEX idx_api_keys_org_active
        ON public.api_keys(org_id)
        WHERE revoked_at IS NULL;
    """,
    # 6. ORDERS
    """
    CREATE TABLE public.orders (
        id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        order_code           TEXT NOT NULL UNIQUE,
        user_id              UUID NOT NULL REFERENCES public.users(id),
        org_id               UUID NULL REFERENCES public.organizations(id),
        plan_id              UUID NOT NULL REFERENCES public.plans(id),
        provider             TEXT NOT NULL DEFAULT 'manual_qris'
                                 CHECK (provider IN ('manual_qris', 'midtrans')),
        provider_reference   TEXT NULL,
        base_amount          INTEGER NOT NULL CHECK (base_amount > 0),
        unique_code          INTEGER NOT NULL DEFAULT 0 CHECK (unique_code BETWEEN 0 AND 99),
        payable_amount       INTEGER NOT NULL CHECK (payable_amount > 0),
        status               TEXT NOT NULL DEFAULT 'MENUNGGU_PEMBAYARAN' CHECK (
                                 status IN (
                                     'MENUNGGU_PEMBAYARAN',
                                     'MENUNGGU_VERIFIKASI',
                                     'DISETUJUI',
                                     'DITOLAK',
                                     'KEDALUWARSA'
                                 )
                             ),
        proof_storage_path   TEXT NULL,
        rejection_reason     TEXT NULL,
        expires_at           TIMESTAMPTZ NOT NULL,
        confirmed_by_user_at TIMESTAMPTZ NULL,
        reviewed_at          TIMESTAMPTZ NULL,
        created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    """
    CREATE UNIQUE INDEX uq_orders_active_payable_amount
        ON public.orders(payable_amount)
        WHERE status IN ('MENUNGGU_PEMBAYARAN', 'MENUNGGU_VERIFIKASI');
    """,
    "CREATE INDEX idx_orders_status_created ON public.orders(status, created_at ASC);",
    "CREATE INDEX idx_orders_user_created ON public.orders(user_id, created_at DESC);",
    # 7. CREDIT_RESERVATIONS
    """
    CREATE TABLE public.credit_reservations (
        id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id     UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
        status      TEXT NOT NULL DEFAULT 'RESERVED'
                        CHECK (status IN ('RESERVED', 'COMMITTED', 'RELEASED')),
        expires_at  TIMESTAMPTZ NOT NULL,
        created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        resolved_at TIMESTAMPTZ NULL
    );
    """,
    """
    CREATE INDEX idx_credit_res_active_exp
        ON public.credit_reservations(expires_at)
        WHERE status = 'RESERVED';
    """,
    # 8. CREDIT_TRANSACTIONS
    """
    CREATE TABLE public.credit_transactions (
        id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id      UUID NOT NULL REFERENCES public.users(id),
        amount       INTEGER NOT NULL CHECK (amount <> 0),
        reason       TEXT NOT NULL CHECK (
                         reason IN (
                             'SIGNUP_BONUS',
                             'ANALYSIS_USAGE',
                             'ORDER_TOPUP',
                             'ADMIN_ADJUSTMENT',
                             'REFUND'
                         )
                     ),
        reference_id TEXT NULL,
        note         TEXT NULL,
        created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    """
    CREATE INDEX idx_credit_tx_user_created
        ON public.credit_transactions(user_id, created_at DESC);
    """,
    # 9. AUDIT_LOGS
    """
    CREATE TABLE public.audit_logs (
        id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        actor_id    UUID NOT NULL REFERENCES public.users(id),
        action      TEXT NOT NULL,
        target_type TEXT NOT NULL,
        target_id   TEXT NOT NULL,
        note        TEXT NULL,
        metadata    JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    "CREATE INDEX idx_audit_logs_created ON public.audit_logs(created_at DESC);",
    # 10. ANALYSES
    """
    CREATE TABLE public.analyses (
        id             TEXT PRIMARY KEY,
        user_id        UUID NULL REFERENCES public.users(id),
        org_id         UUID NULL REFERENCES public.organizations(id),
        api_key_id     UUID NULL REFERENCES public.api_keys(id),
        channel        TEXT NOT NULL CHECK (channel IN ('web', 'api')),
        input_type     TEXT NOT NULL CHECK (input_type IN ('url', 'text')),
        canonical_url  TEXT NULL,
        url_hash       CHAR(64) NULL,
        portal         TEXT NULL,
        title          TEXT NOT NULL,
        label          TEXT NOT NULL CHECK (label IN ('positive', 'neutral', 'negative')),
        confidence     REAL NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
        net_tone       REAL NOT NULL CHECK (net_tone >= -1 AND net_tone <= 1),
        intensity      REAL NOT NULL CHECK (intensity >= 0 AND intensity <= 1),
        is_mixed       BOOLEAN NOT NULL DEFAULT FALSE,
        low_confidence BOOLEAN NOT NULL DEFAULT FALSE,
        result         JSONB NOT NULL,
        schema_version TEXT NOT NULL DEFAULT '1.0',
        model_version  TEXT NOT NULL,
        processing_ms  INTEGER NOT NULL CHECK (processing_ms >= 0),
        created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        CONSTRAINT chk_analyses_owner CHECK (user_id IS NOT NULL OR org_id IS NOT NULL)
    );
    """,
    "CREATE INDEX idx_analyses_user_created ON public.analyses(user_id, created_at DESC);",
    "CREATE INDEX idx_analyses_org_created ON public.analyses(org_id, created_at DESC);",
    """
    CREATE INDEX idx_analyses_user_urlhash_created
        ON public.analyses(user_id, url_hash, created_at DESC)
        WHERE url_hash IS NOT NULL;
    """,
    """
    CREATE INDEX idx_analyses_org_urlhash_created
        ON public.analyses(org_id, url_hash, created_at DESC)
        WHERE url_hash IS NOT NULL;
    """,
    "CREATE INDEX idx_analyses_user_label ON public.analyses(user_id, label, created_at DESC);",
    # 11. ANALYSIS_CACHE
    """
    CREATE TABLE public.analysis_cache (
        url_hash        CHAR(64) PRIMARY KEY,
        canonical_url   TEXT NOT NULL,
        model_version   TEXT NOT NULL,
        result_snapshot JSONB NOT NULL,
        expires_at      TIMESTAMPTZ NOT NULL,
        created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    "CREATE INDEX idx_analysis_cache_exp ON public.analysis_cache(expires_at);",
    # 12. JOBS
    """
    CREATE TABLE public.jobs (
        id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id     UUID NULL REFERENCES public.users(id),
        org_id      UUID NULL REFERENCES public.organizations(id),
        job_type    TEXT NOT NULL DEFAULT 'single_analysis',
        status      TEXT NOT NULL DEFAULT 'QUEUED'
                        CHECK (status IN ('QUEUED', 'RUNNING', 'COMPLETED', 'FAILED')),
        payload     JSONB NOT NULL DEFAULT '{}'::jsonb,
        analysis_id TEXT NULL REFERENCES public.analyses(id),
        error_code  TEXT NULL,
        created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    # 13. RATE_LIMIT_BUCKETS
    """
    CREATE TABLE public.rate_limit_buckets (
        bucket_key    TEXT NOT NULL,
        window_start  TIMESTAMPTZ NOT NULL,
        request_count INTEGER NOT NULL DEFAULT 1,
        PRIMARY KEY (bucket_key, window_start)
    );
    """,
    "CREATE INDEX idx_rl_window_start ON public.rate_limit_buckets(window_start);",
    # 14. USAGE_LOGS
    """
    CREATE TABLE public.usage_logs (
        id          BIGSERIAL PRIMARY KEY,
        user_id     UUID NULL REFERENCES public.users(id),
        api_key_id  UUID NULL REFERENCES public.api_keys(id),
        endpoint    TEXT NOT NULL,
        status_code SMALLINT NOT NULL,
        error_code  TEXT NULL,
        latency_ms  INTEGER NOT NULL,
        created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    """,
    "CREATE INDEX idx_usage_logs_created ON public.usage_logs(created_at DESC);",
    # Trigger function: Auto-provision public.users + 3 SIGNUP_BONUS credits
    """
    CREATE OR REPLACE FUNCTION public.handle_verified_auth_user()
    RETURNS TRIGGER
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = public
    AS $$
    DECLARE
        v_provider TEXT;
        v_name     TEXT;
        v_inserted UUID;
    BEGIN
        IF NEW.email_confirmed_at IS NULL THEN
            RETURN NEW;
        END IF;

        v_provider := COALESCE(NEW.raw_app_meta_data ->> 'provider', 'email');
        v_name := COALESCE(
            NEW.raw_user_meta_data ->> 'full_name',
            NEW.raw_user_meta_data ->> 'name',
            split_part(NEW.email, '@', 1)
        );

        INSERT INTO public.users (
            id, email, name, auth_provider, role, credit_balance, credit_reserved
        )
        VALUES (NEW.id, lower(NEW.email), v_name, v_provider, 'user', 3, 0)
        ON CONFLICT (id) DO NOTHING
        RETURNING id INTO v_inserted;

        IF v_inserted IS NOT NULL THEN
            INSERT INTO public.credit_transactions (user_id, amount, reason, note)
            VALUES (v_inserted, 3, 'SIGNUP_BONUS', '3 kredit gratis aktivasi akun baru');
        END IF;

        RETURN NEW;
    END;
    $$;
    """,
    "DROP TRIGGER IF EXISTS trg_auth_user_verified ON auth.users;",
    """
    CREATE TRIGGER trg_auth_user_verified
        AFTER INSERT OR UPDATE OF email_confirmed_at ON auth.users
        FOR EACH ROW
        EXECUTE FUNCTION public.handle_verified_auth_user();
    """,
    # RLS deny-all on all 14 public tables (FastAPI is sole gateway)
    """
    DO $$
    DECLARE
        tbl TEXT;
    BEGIN
        FOREACH tbl IN ARRAY ARRAY[
            'users', 'plans', 'organizations', 'org_members', 'api_keys',
            'orders', 'credit_reservations', 'credit_transactions', 'audit_logs',
            'analyses', 'analysis_cache', 'jobs', 'rate_limit_buckets', 'usage_logs'
        ]
        LOOP
            EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY;', tbl);
            EXECUTE format('REVOKE ALL ON public.%I FROM anon, authenticated;', tbl);
        END LOOP;
    END $$;
    """,
)

DOWNGRADE_STATEMENTS: tuple[str, ...] = (
    "DROP TRIGGER IF EXISTS trg_auth_user_verified ON auth.users;",
    "DROP FUNCTION IF EXISTS public.handle_verified_auth_user();",
    "DROP TABLE IF EXISTS public.usage_logs CASCADE;",
    "DROP TABLE IF EXISTS public.rate_limit_buckets CASCADE;",
    "DROP TABLE IF EXISTS public.jobs CASCADE;",
    "DROP TABLE IF EXISTS public.analysis_cache CASCADE;",
    "DROP TABLE IF EXISTS public.analyses CASCADE;",
    "DROP TABLE IF EXISTS public.audit_logs CASCADE;",
    "DROP TABLE IF EXISTS public.credit_transactions CASCADE;",
    "DROP TABLE IF EXISTS public.credit_reservations CASCADE;",
    "DROP TABLE IF EXISTS public.orders CASCADE;",
    "DROP TABLE IF EXISTS public.api_keys CASCADE;",
    "DROP TABLE IF EXISTS public.org_members CASCADE;",
    "DROP TABLE IF EXISTS public.organizations CASCADE;",
    "DROP TABLE IF EXISTS public.plans CASCADE;",
    "DROP TABLE IF EXISTS public.users CASCADE;",
)


def upgrade() -> None:
    for stmt in UPGRADE_STATEMENTS:
        op.execute(stmt)


def downgrade() -> None:
    for stmt in DOWNGRADE_STATEMENTS:
        op.execute(stmt)
