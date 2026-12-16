"""Atomic credit ledger (reserve -> commit/release) and B2B API quota deduction (TRD §9.1, T14)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.errors import AppProblemException, ErrorCode

DEFAULT_RESERVATION_TTL_MINUTES = 5


@dataclass(frozen=True)
class CreditReservationResult:
    """Result returned after atomically reserving 1 credit for an in-flight analysis."""

    reservation_id: uuid.UUID
    remaining_balance: int
    expires_at: datetime


def sweep_expired_reservations(db: Session, *, user_id: uuid.UUID) -> int:
    """Lazy-release stale RESERVED holds (> 5 min) for a single user (TRD §9.1 Step 0)."""
    sweep_sql = text(
        """
        WITH expired AS (
            UPDATE public.credit_reservations
            SET status = 'RELEASED', resolved_at = NOW()
            WHERE user_id = :uid AND status = 'RESERVED' AND expires_at < NOW()
            RETURNING id
        ),
        restored AS (
            UPDATE public.users
            SET credit_balance = credit_balance + (SELECT COUNT(*) FROM expired),
                credit_reserved = GREATEST(0, credit_reserved - (SELECT COUNT(*) FROM expired)),
                updated_at = NOW()
            WHERE id = :uid AND EXISTS (SELECT 1 FROM expired)
            RETURNING id
        )
        SELECT COUNT(*) FROM expired
        """
    )
    row = db.execute(sweep_sql, {"uid": user_id}).first()
    released_count = int(row[0]) if row is not None else 0
    if released_count > 0:
        db.commit()
    return released_count


def reserve_credit(
    db: Session,
    *,
    user_id: uuid.UUID,
    ttl_minutes: int = DEFAULT_RESERVATION_TTL_MINUTES,
) -> CreditReservationResult:
    """Atomically reserve 1 credit for `user_id` or raise 402 INSUFFICIENT_CREDIT."""
    sweep_expired_reservations(db, user_id=user_id)

    reserve_user_sql = text(
        """
        UPDATE public.users
        SET credit_balance = credit_balance - 1,
            credit_reserved = credit_reserved + 1,
            updated_at = NOW()
        WHERE id = :uid AND credit_balance >= 1
        RETURNING credit_balance
        """
    )
    user_row = db.execute(reserve_user_sql, {"uid": user_id}).first()
    if user_row is None:
        db.rollback()
        raise AppProblemException(ErrorCode.INSUFFICIENT_CREDIT)

    remaining_balance = int(user_row[0])
    expires_at = datetime.now(UTC) + timedelta(minutes=ttl_minutes)

    insert_res_sql = text(
        """
        INSERT INTO public.credit_reservations (user_id, status, expires_at)
        VALUES (:uid, 'RESERVED', :expires_at)
        RETURNING id
        """
    )
    res_row = db.execute(insert_res_sql, {"uid": user_id, "expires_at": expires_at}).first()
    if res_row is None:
        db.rollback()
        raise AppProblemException(ErrorCode.INTERNAL_ERROR)

    reservation_id = res_row[0] if isinstance(res_row[0], uuid.UUID) else uuid.UUID(str(res_row[0]))
    db.commit()
    return CreditReservationResult(
        reservation_id=reservation_id,
        remaining_balance=remaining_balance,
        expires_at=expires_at,
    )


def commit_credit(
    db: Session,
    *,
    reservation_id: uuid.UUID,
    analysis_id: str,
) -> bool:
    """Idempotently commit a RESERVED hold and record an append-only ANALYSIS_USAGE ledger row."""
    lock_sql = text(
        """
        SELECT id, user_id, status
        FROM public.credit_reservations
        WHERE id = :rid
        FOR UPDATE
        """
    )
    row = db.execute(lock_sql, {"rid": reservation_id}).first()
    if row is None or str(row[2]) != "RESERVED":
        db.rollback()
        return False

    user_id = row[1] if isinstance(row[1], uuid.UUID) else uuid.UUID(str(row[1]))

    db.execute(
        text(
            """
            UPDATE public.credit_reservations
            SET status = 'COMMITTED', resolved_at = NOW()
            WHERE id = :rid
            """
        ),
        {"rid": reservation_id},
    )
    db.execute(
        text(
            """
            UPDATE public.users
            SET credit_reserved = GREATEST(0, credit_reserved - 1),
                updated_at = NOW()
            WHERE id = :uid
            """
        ),
        {"uid": user_id},
    )
    db.execute(
        text(
            """
            INSERT INTO public.credit_transactions (user_id, amount, reason, reference_id, note)
            VALUES (:uid, -1, 'ANALYSIS_USAGE', :ref_id, 'Pemakaian 1 kredit analisis berita')
            """
        ),
        {"uid": user_id, "ref_id": analysis_id},
    )
    db.commit()
    return True


def release_credit(db: Session, *, reservation_id: uuid.UUID) -> bool:
    """Idempotently release a RESERVED hold back to credit_balance when analysis fails."""
    lock_sql = text(
        """
        SELECT id, user_id, status
        FROM public.credit_reservations
        WHERE id = :rid
        FOR UPDATE
        """
    )
    row = db.execute(lock_sql, {"rid": reservation_id}).first()
    if row is None or str(row[2]) != "RESERVED":
        db.rollback()
        return False

    user_id = row[1] if isinstance(row[1], uuid.UUID) else uuid.UUID(str(row[1]))

    db.execute(
        text(
            """
            UPDATE public.credit_reservations
            SET status = 'RELEASED', resolved_at = NOW()
            WHERE id = :rid
            """
        ),
        {"rid": reservation_id},
    )
    db.execute(
        text(
            """
            UPDATE public.users
            SET credit_balance = credit_balance + 1,
                credit_reserved = GREATEST(0, credit_reserved - 1),
                updated_at = NOW()
            WHERE id = :uid
            """
        ),
        {"uid": user_id},
    )
    db.commit()
    return True


def consume_api_quota(db: Session, *, org_id: uuid.UUID) -> int:
    """Atomically increment B2B organization API quota usage or raise 402 INSUFFICIENT_CREDIT."""
    sql = text(
        """
        UPDATE public.organizations
        SET api_quota_used = api_quota_used + 1,
            updated_at = NOW()
        WHERE id = :org_id
          AND status = 'APPROVED'
          AND api_quota_used < api_quota_total
          AND (quota_expires_at IS NULL OR quota_expires_at > NOW())
        RETURNING api_quota_total - api_quota_used
        """
    )
    row = db.execute(sql, {"org_id": org_id}).first()
    if row is None:
        db.rollback()
        raise AppProblemException(
            ErrorCode.INSUFFICIENT_CREDIT,
            detail="Kuota Partner API organisasi habis atau masa aktif telah berakhir.",
        )
    db.commit()
    return int(row[0])


def refund_api_quota(db: Session, *, org_id: uuid.UUID) -> None:
    """Refund 1 unit of B2B organization API quota if analysis fails before completion."""
    db.execute(
        text(
            """
            UPDATE public.organizations
            SET api_quota_used = GREATEST(0, api_quota_used - 1),
                updated_at = NOW()
            WHERE id = :org_id
            """
        ),
        {"org_id": org_id},
    )
    db.commit()
