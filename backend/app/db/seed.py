"""Idempotent database seed for initial Stage 0 plans & optional admin promotion (T07).

Usage:
    cd backend
    uv run python -m app.db.seed
    uv run python -m app.db.seed --promote-admin admin@example.com
"""

from __future__ import annotations

import argparse

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import SessionLocal

INITIAL_PLANS: list[dict[str, object]] = [
    {
        "code": "web_hemat_10",
        "name": "Paket Hemat",
        "channel": "web",
        "price_idr": 10000,
        "credits_or_quota": 10,
        "validity_days": None,
        "rate_limit_per_min": 10,
        "description": "10 kredit analisis artikel berita sekali beli untuk pengguna Web B2C.",
        "is_active": True,
    },
    {
        "code": "web_reguler_50",
        "name": "Paket Reguler",
        "channel": "web",
        "price_idr": 35000,
        "credits_or_quota": 50,
        "validity_days": None,
        "rate_limit_per_min": 15,
        "description": "50 kredit analisis artikel berita sekali beli (lebih hemat 30%).",
        "is_active": True,
    },
    {
        "code": "api_sandbox",
        "name": "API Sandbox",
        "channel": "api",
        "price_idr": 0,
        "credits_or_quota": 100,
        "validity_days": 30,
        "rate_limit_per_min": 10,
        "description": (
            "Kuota gratis 100 permintaan/bulan khusus uji coba & evaluasi mitra (by approval)."
        ),
        "is_active": True,
    },
    {
        "code": "api_basic_2000",
        "name": "API Basic",
        "channel": "api",
        "price_idr": 149000,
        "credits_or_quota": 2000,
        "validity_days": 30,
        "rate_limit_per_min": 30,
        "description": "Kuota 2.000 permintaan/bulan untuk akses penuh Partner REST API /v1.",
        "is_active": True,
    },
]


def seed_plans(db: Session) -> int:
    """Upsert all 4 initial Stage 0 plans idempotently."""
    upsert_sql = text(
        """
        INSERT INTO public.plans (
            code, name, channel, price_idr, credits_or_quota,
            validity_days, rate_limit_per_min, description, is_active
        )
        VALUES (
            :code, :name, :channel, :price_idr, :credits_or_quota,
            :validity_days, :rate_limit_per_min, :description, :is_active
        )
        ON CONFLICT (code) DO UPDATE SET
            name = EXCLUDED.name,
            channel = EXCLUDED.channel,
            price_idr = EXCLUDED.price_idr,
            credits_or_quota = EXCLUDED.credits_or_quota,
            validity_days = EXCLUDED.validity_days,
            rate_limit_per_min = EXCLUDED.rate_limit_per_min,
            description = EXCLUDED.description,
            is_active = EXCLUDED.is_active
        """
    )
    for plan in INITIAL_PLANS:
        db.execute(upsert_sql, plan)
    db.commit()
    return len(INITIAL_PLANS)


def promote_admin(db: Session, email: str) -> bool:
    """Promote an existing verified user in public.users to role='admin'."""
    res = db.execute(
        text(
            "UPDATE public.users SET role = 'admin', updated_at = NOW() "
            "WHERE email = :email RETURNING id"
        ),
        {"email": email.strip().lower()},
    )
    row = res.first()
    db.commit()
    return row is not None


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed initial Stage 0 Kabarindong plans.")
    parser.add_argument(
        "--promote-admin",
        type=str,
        default="",
        help="Optional email of an existing verified user to promote to admin.",
    )
    args = parser.parse_args()

    with SessionLocal() as db:
        count = seed_plans(db)
        print(f"Seeded {count} plans into public.plans.")
        if args.promote_admin:
            ok = promote_admin(db, args.promote_admin)
            if ok:
                print(f"Promoted {args.promote_admin} to role='admin'.")
            else:
                print(f"User {args.promote_admin} not found in public.users yet.")


if __name__ == "__main__":
    main()
