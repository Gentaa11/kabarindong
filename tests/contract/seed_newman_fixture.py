"""Bootstrap isolated local/CI PostgreSQL 15 and seed Partner API keys for Newman (T23).

Safety guard: strictly refuses any Supabase or non-localhost DATABASE_URL.
Outputs shell-evaluable KEY=VALUE lines for `tests/contract/run_newman.sh`.
"""

from __future__ import annotations

import os
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from alembic import command  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.security import generate_api_key  # noqa: E402
from app.db.models import ApiKey, Organization, OrgMember, Plan  # noqa: E402
from app.db.seed import seed_plans  # noqa: E402

ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}

BOOTSTRAP_SQL = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        CREATE ROLE anon NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        CREATE ROLE authenticated NOLOGIN;
    END IF;
END $$;

CREATE SCHEMA IF NOT EXISTS auth;
CREATE TABLE IF NOT EXISTS auth.users (
    id                 UUID PRIMARY KEY,
    email              TEXT NOT NULL,
    email_confirmed_at TIMESTAMPTZ NULL,
    raw_app_meta_data  JSONB NOT NULL DEFAULT '{}'::jsonb,
    raw_user_meta_data JSONB NOT NULL DEFAULT '{}'::jsonb
);
"""


def _validate_local_db_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url:
        raise RuntimeError("DATABASE_URL must be set to a local/CI Postgres 15 instance.")
    lowered = url.lower()
    if "supabase.co" in lowered or "pooler.supabase.com" in lowered:
        raise RuntimeError("REFUSED: Newman fixture script must NEVER run against Supabase!")
    parsed = urlsplit(url.replace("postgresql+psycopg://", "postgresql://"))
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise RuntimeError(f"REFUSED: Host '{host}' is not local ({sorted(ALLOWED_HOSTS)}).")
    return url


def main() -> None:
    db_url = _validate_local_db_url(os.getenv("DATABASE_URL", ""))
    engine = create_engine(db_url, pool_pre_ping=True)

    with engine.begin() as conn:
        conn.execute(text(BOOTSTRAP_SQL))

    settings.DATABASE_URL = db_url
    settings.DATABASE_MIGRATION_URL = db_url
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(alembic_cfg, "head")

    SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with SessionFactory() as db:
        seed_plans(db)

        # Create verified owner user via auth.users trigger
        owner_id = uuid.uuid4()
        db.execute(
            text(
                "INSERT INTO auth.users (id, email, email_confirmed_at) "
                "VALUES (:uid, :email, NOW())"
            ),
            {"uid": owner_id, "email": f"newman-{owner_id.hex[:8]}@kampus.ac.id"},
        )
        db.commit()

        api_plan = db.query(Plan).filter_by(code="api_basic_2000").one()

        # 1. Active APPROVED organization with plenty of quota
        active_org = Organization(
            name="Newman Contract Partner",
            org_type="riset",
            use_case_summary="CI Newman contract verification",
            pic_contact="qa@kabarindong.id",
            status="APPROVED",
            plan_id=api_plan.id,
            api_quota_total=500,
            api_quota_used=0,
            quota_expires_at=datetime.now(UTC) + timedelta(days=30),
        )
        db.add(active_org)
        db.flush()
        db.add(OrgMember(user_id=owner_id, org_id=active_org.id, role="owner"))

        active_key_gen = generate_api_key("test")
        db.add(
            ApiKey(
                org_id=active_org.id,
                created_by=owner_id,
                label="Newman Active Key",
                environment="test",
                key_prefix=active_key_gen.key_prefix,
                key_hash=active_key_gen.key_hash,
                scopes=["analyses:write", "analyses:read", "usage:read"],
            )
        )

        # 2. Exhausted-quota APPROVED organization for 402 INSUFFICIENT_CREDIT test
        empty_org = Organization(
            name="Newman Empty Quota Partner",
            org_type="riset",
            use_case_summary="CI 402 contract verification",
            pic_contact="qa-empty@kabarindong.id",
            status="APPROVED",
            plan_id=api_plan.id,
            api_quota_total=1,
            api_quota_used=1,
            quota_expires_at=datetime.now(UTC) + timedelta(days=30),
        )
        db.add(empty_org)
        db.flush()

        empty_key_gen = generate_api_key("test")
        db.add(
            ApiKey(
                org_id=empty_org.id,
                created_by=owner_id,
                label="Newman Exhausted Key",
                environment="test",
                key_prefix=empty_key_gen.key_prefix,
                key_hash=empty_key_gen.key_hash,
                scopes=["analyses:write", "analyses:read", "usage:read"],
            )
        )
        db.commit()

    engine.dispose()
    print(f"NEWMAN_API_KEY={active_key_gen.raw_key}")
    print(f"NEWMAN_EMPTY_API_KEY={empty_key_gen.raw_key}")


if __name__ == "__main__":
    main()
