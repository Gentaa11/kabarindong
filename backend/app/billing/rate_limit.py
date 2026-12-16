"""PostgreSQL sliding-window counter rate limiter without Redis (TRD §5.5, T14)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.errors import AppProblemException, ErrorCode


@dataclass(frozen=True)
class RateLimitResult:
    """Outcome and standard rate-limit response headers for a single request."""

    allowed: bool
    limit: int
    remaining: int
    reset_unix: int
    retry_after: int
    estimated_count: float

    def to_headers(self, *, include_retry_after: bool = False) -> dict[str, str]:
        """Build standard `X-RateLimit-*` (and optional `Retry-After`) response headers."""
        headers = {
            "X-RateLimit-Limit": str(self.limit),
            "X-RateLimit-Remaining": str(self.remaining),
            "X-RateLimit-Reset": str(self.reset_unix),
        }
        if include_retry_after:
            headers["Retry-After"] = str(self.retry_after)
        return headers


def compute_sliding_window_estimate(
    curr_count: int,
    prev_count: int,
    elapsed_seconds: float,
) -> float:
    """Approximate 1-minute sliding window count per TRD §5.5."""
    weight = max(0.0, min(1.0, 1.0 - (elapsed_seconds / 60.0)))
    return float(curr_count) + float(prev_count) * weight


def check_and_increment_rate_limit(
    db: Session,
    *,
    bucket_key: str,
    limit: int,
    now: datetime | None = None,
) -> RateLimitResult:
    """Atomically increment bucket in Postgres and raise 429 RATE_LIMITED if limit is exceeded."""
    effective_limit = max(1, int(limit))
    current_time = (now or datetime.now(UTC)).astimezone(UTC)
    window_start = current_time.replace(second=0, microsecond=0)
    prev_window_start = window_start - timedelta(minutes=1)
    elapsed_seconds = current_time.second + (current_time.microsecond / 1_000_000.0)
    reset_unix = int((window_start + timedelta(minutes=1)).timestamp())
    retry_after = max(1, math.ceil(60.0 - elapsed_seconds))

    upsert_sql = text(
        """
        INSERT INTO public.rate_limit_buckets (bucket_key, window_start, request_count)
        VALUES (:bucket_key, :window_start, 1)
        ON CONFLICT (bucket_key, window_start)
        DO UPDATE SET request_count = public.rate_limit_buckets.request_count + 1
        RETURNING request_count
        """
    )
    curr_row = db.execute(
        upsert_sql, {"bucket_key": bucket_key, "window_start": window_start}
    ).first()
    curr_count = int(curr_row[0]) if curr_row is not None else 1

    prev_sql = text(
        """
        SELECT request_count
        FROM public.rate_limit_buckets
        WHERE bucket_key = :bucket_key AND window_start = :prev_window_start
        """
    )
    prev_row = db.execute(
        prev_sql, {"bucket_key": bucket_key, "prev_window_start": prev_window_start}
    ).first()
    prev_count = int(prev_row[0]) if prev_row is not None else 0

    db.commit()

    estimated = compute_sliding_window_estimate(curr_count, prev_count, elapsed_seconds)
    allowed = estimated <= float(effective_limit)
    remaining = max(0, effective_limit - math.ceil(estimated))

    result = RateLimitResult(
        allowed=allowed,
        limit=effective_limit,
        remaining=remaining,
        reset_unix=reset_unix,
        retry_after=retry_after,
        estimated_count=round(estimated, 4),
    )
    if not allowed:
        raise AppProblemException(
            ErrorCode.RATE_LIMITED,
            headers=result.to_headers(include_retry_after=True),
        )
    return result
