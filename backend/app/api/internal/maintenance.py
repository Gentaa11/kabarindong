"""Scheduled internal maintenance cleanup endpoint (`POST /internal/maintenance/cleanup`)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import verify_internal_cron_secret
from app.db.session import get_db
from app.schemas.billing import MaintenanceCleanupResponse

router = APIRouter(prefix="/internal/maintenance", tags=["Internal"])


@router.post(
    "/cleanup",
    response_model=MaintenanceCleanupResponse,
    operation_id="runMaintenanceCleanup",
)
def run_maintenance_cleanup(
    _: Annotated[None, Depends(verify_internal_cron_secret)],
    db: Annotated[Session, Depends(get_db)],
) -> MaintenanceCleanupResponse:
    """Atomically clean stale credit holds, expired QRIS orders, cache & rate limit buckets."""
    # 1. Release stale credit reservations (> 5 min) across all users & restore balances
    res_row = db.execute(
        text(
            """
            WITH expired AS (
                UPDATE public.credit_reservations
                SET status = 'RELEASED', resolved_at = NOW()
                WHERE status = 'RESERVED' AND expires_at < NOW()
                RETURNING user_id
            ),
            per_user AS (
                SELECT user_id, COUNT(*)::int AS cnt
                FROM expired
                GROUP BY user_id
            ),
            restored AS (
                UPDATE public.users AS u
                SET credit_balance = u.credit_balance + p.cnt,
                    credit_reserved = GREATEST(0, u.credit_reserved - p.cnt),
                    updated_at = NOW()
                FROM per_user AS p
                WHERE u.id = p.user_id
                RETURNING u.id
            )
            SELECT COUNT(*)::int FROM expired
            """
        )
    ).first()
    released_reservations = int(res_row[0]) if res_row is not None else 0

    # 2. Expire unpaid QRIS orders (> 24h)
    expired_orders_res = db.execute(
        text(
            """
            UPDATE public.orders
            SET status = 'KEDALUWARSA'
            WHERE status = 'MENUNGGU_PEMBAYARAN' AND expires_at < NOW()
            """
        )
    )
    expired_orders = int(getattr(expired_orders_res, "rowcount", 0) or 0)

    # 3. Purge expired 24h analysis cache entries
    purged_cache_res = db.execute(
        text("DELETE FROM public.analysis_cache WHERE expires_at < NOW()")
    )
    purged_cache_entries = int(getattr(purged_cache_res, "rowcount", 0) or 0)

    # 4. Purge old rate-limit sliding-window buckets (> 1h)
    purged_rl_res = db.execute(
        text(
            "DELETE FROM public.rate_limit_buckets "
            "WHERE window_start < NOW() - INTERVAL '1 hour'"
        )
    )
    purged_rate_limit_buckets = int(getattr(purged_rl_res, "rowcount", 0) or 0)

    db.commit()
    return MaintenanceCleanupResponse(
        released_reservations=released_reservations,
        expired_orders=expired_orders,
        purged_cache_entries=purged_cache_entries,
        purged_rate_limit_buckets=purged_rate_limit_buckets,
    )
