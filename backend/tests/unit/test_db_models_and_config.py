"""Unit tests for T07: Settings, 14 SQLAlchemy ORM models, and seed plan definitions."""

from __future__ import annotations

from app.core.config import Settings
from app.db.models import Base
from app.db.seed import INITIAL_PLANS

EXPECTED_14_TABLES: set[str] = {
    "public.users",
    "public.plans",
    "public.organizations",
    "public.org_members",
    "public.api_keys",
    "public.orders",
    "public.credit_reservations",
    "public.credit_transactions",
    "public.audit_logs",
    "public.analyses",
    "public.analysis_cache",
    "public.jobs",
    "public.rate_limit_buckets",
    "public.usage_logs",
}


def test_all_14_orm_tables_registered() -> None:
    actual = set(Base.metadata.tables.keys())
    assert actual == EXPECTED_14_TABLES
    assert len(actual) == 14


def test_settings_defaults_and_cors_parsing() -> None:
    cfg = Settings(
        _env_file=None,  # type: ignore[call-arg]
        CORS_ALLOWED_ORIGINS="http://localhost:3000, https://kabarindong.pages.dev/",
        DATABASE_URL="postgresql+psycopg://u:p@host:6543/postgres",
        DATABASE_MIGRATION_URL="postgresql+psycopg://u:p@host:5432/postgres",
    )
    assert cfg.cors_origins_list == ["http://localhost:3000", "https://kabarindong.pages.dev"]
    assert cfg.effective_migration_url.endswith(":5432/postgres")
    assert cfg.ENABLE_ENTITIES is False
    assert cfg.ENABLE_BATCH is False
    assert cfg.ENABLE_TITLE_VS_BODY is False


def test_initial_seed_plans_match_kickoff_pricing() -> None:
    by_code = {str(p["code"]): p for p in INITIAL_PLANS}
    assert set(by_code.keys()) == {
        "web_hemat_10",
        "web_reguler_50",
        "api_sandbox",
        "api_basic_2000",
    }
    assert by_code["web_hemat_10"]["price_idr"] == 10000
    assert by_code["web_hemat_10"]["credits_or_quota"] == 10
    assert by_code["web_reguler_50"]["price_idr"] == 35000
    assert by_code["web_reguler_50"]["credits_or_quota"] == 50
    assert by_code["api_sandbox"]["price_idr"] == 0
    assert by_code["api_sandbox"]["credits_or_quota"] == 100
    assert by_code["api_basic_2000"]["price_idr"] == 149000
    assert by_code["api_basic_2000"]["credits_or_quota"] == 2000
