"""Security & PostgreSQL integration tests: Auth, RBAC, IDOR, Trigger & Atomic Credits (T16)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from unittest.mock import patch

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import (
    Principal,
    get_current_principal,
    get_current_web_user,
    require_admin,
    verify_internal_cron_secret,
)
from app.billing.credits import (
    commit_credit,
    consume_api_quota,
    refund_api_quota,
    release_credit,
    reserve_credit,
    sweep_expired_reservations,
)
from app.billing.rate_limit import check_and_increment_rate_limit
from app.core.errors import AppProblemException, ErrorCode, register_exception_handlers
from app.core.security import generate_api_key
from app.db.models import ApiKey, Organization, User
from app.db.session import get_db

SEC_TEST_JWT_SECRET = "security-suite-hs256-secret-key-32-bytes"


class _StubResult:
    def __init__(self, scalar: Any = None) -> None:
        self._scalar = scalar

    def scalar_one_or_none(self) -> Any:
        return self._scalar


class _StubSession:
    def __init__(
        self,
        *,
        objects: dict[tuple[type[Any], Any], Any] | None = None,
        scalar_result: Any = None,
    ) -> None:
        self._objects = dict(objects or {})
        self._scalar = scalar_result

    def get(self, model: type[Any], ident: Any) -> Any:
        return self._objects.get((model, ident))

    def execute(self, _stmt: Any, _params: Any = None) -> _StubResult:
        return _StubResult(self._scalar)

    def commit(self) -> None:
        return None


def _sign_jwt(
    sub: uuid.UUID,
    *,
    email: str = "mahasiswa@kampus.ac.id",
    exp_seconds: int = 3600,
) -> str:
    payload = {
        "sub": str(sub),
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": int((datetime.now(UTC) + timedelta(seconds=exp_seconds)).timestamp()),
    }
    return jwt.encode(payload, SEC_TEST_JWT_SECRET, algorithm="HS256")


def test_auth_rbac_disposable_email_revoked_key_and_idor_isolation() -> None:
    user_a_id = uuid.uuid4()
    user_b_id = uuid.uuid4()
    unverified_id = uuid.uuid4()
    org_pending_id = uuid.uuid4()

    user_a = User(id=user_a_id, email="rina@kampus.ac.id", role="user", credit_balance=3)
    pending_org = Organization(
        id=org_pending_id,
        name="Org Pending",
        org_type="riset",
        use_case_summary="Riset komunikasi",
        pic_contact="pic@riset.id",
        status="PENDING",
    )
    pending_key_gen = generate_api_key("test")
    pending_key = ApiKey(
        id=uuid.uuid4(),
        org_id=org_pending_id,
        created_by=user_a_id,
        label="Pending Org Key",
        environment="test",
        key_prefix=pending_key_gen.key_prefix,
        key_hash=pending_key_gen.key_hash,
        scopes=["analyses:read"],
        revoked_at=None,
    )

    # Mock analysis ownership store for IDOR verification
    analyses_store: dict[str, uuid.UUID] = {"anl_USER_B_PRIVATE": user_b_id}
    state: dict[str, Any] = {"db": _StubSession()}

    app = FastAPI()
    register_exception_handlers(app)

    def _override_db() -> Any:
        yield state["db"]

    app.dependency_overrides[get_db] = _override_db

    @app.get("/admin/orders")
    def admin_orders(u: Annotated[User, Depends(require_admin)]) -> dict[str, str]:
        return {"admin": u.email}

    @app.get("/v1/analyses/{analysis_id}")
    def get_analysis(
        analysis_id: str,
        principal: Annotated[Principal, Depends(get_current_principal)],
    ) -> dict[str, str]:
        owner_id = analyses_store.get(analysis_id)
        if owner_id is None or owner_id != principal.user_id:
            raise AppProblemException(ErrorCode.NOT_FOUND)
        return {"id": analysis_id}

    @app.get("/web-only")
    def web_only(u: Annotated[User, Depends(get_current_web_user)]) -> dict[str, str]:
        return {"email": u.email}

    @app.post("/internal/cleanup")
    def internal_cleanup(
        _: Annotated[None, Depends(verify_internal_cron_secret)],
    ) -> dict[str, bool]:
        return {"ok": True}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", SEC_TEST_JWT_SECRET),
        patch("app.api.deps.settings.INTERNAL_CRON_SECRET", "super-cron-secret"),
        TestClient(app) as client,
    ):
        jwt_a = _sign_jwt(user_a_id, email=user_a.email)

        # 1. IDOR: User A cannot view User B's analysis -> 404 NOT_FOUND (no existence leak)
        state["db"] = _StubSession(objects={(User, user_a_id): user_a})
        r_idor = client.get(
            "/v1/analyses/anl_USER_B_PRIVATE",
            headers={"Authorization": f"Bearer {jwt_a}"},
        )
        assert r_idor.status_code == 404
        assert r_idor.json()["code"] == ErrorCode.NOT_FOUND.value

        # 2. Non-admin denied on /admin/* -> 403 FORBIDDEN
        r_admin = client.get("/admin/orders", headers={"Authorization": f"Bearer {jwt_a}"})
        assert r_admin.status_code == 403
        assert r_admin.json()["code"] == ErrorCode.FORBIDDEN.value

        # 3. Unverified user (missing from public.users) -> 403 EMAIL_NOT_VERIFIED
        jwt_unverified = _sign_jwt(unverified_id, email="baru@kampus.ac.id")
        state["db"] = _StubSession(objects={})
        r_unv = client.get("/web-only", headers={"Authorization": f"Bearer {jwt_unverified}"})
        assert r_unv.status_code == 403
        assert r_unv.json()["code"] == ErrorCode.EMAIL_NOT_VERIFIED.value

        # 4. Disposable email blocked -> 403 FORBIDDEN
        jwt_disp = _sign_jwt(user_a_id, email="burner@mailinator.com")
        r_disp = client.get("/web-only", headers={"Authorization": f"Bearer {jwt_disp}"})
        assert r_disp.status_code == 403
        assert r_disp.json()["code"] == ErrorCode.FORBIDDEN.value

        # 5. Revoked or unknown API key -> 401 UNAUTHORIZED
        state["db"] = _StubSession(scalar_result=None)
        r_revoked = client.get(
            "/v1/analyses/anl_USER_B_PRIVATE",
            headers={"X-API-Key": "sk_live_revoked_or_unknown"},
        )
        assert r_revoked.status_code == 401
        assert r_revoked.json()["code"] == ErrorCode.UNAUTHORIZED.value

        # 6. API key belonging to PENDING org -> 403 FORBIDDEN
        state["db"] = _StubSession(
            objects={(Organization, org_pending_id): pending_org},
            scalar_result=pending_key,
        )
        r_pending = client.get(
            "/v1/analyses/anl_USER_B_PRIVATE",
            headers={"X-API-Key": pending_key_gen.raw_key},
        )
        assert r_pending.status_code == 403
        assert r_pending.json()["code"] == ErrorCode.FORBIDDEN.value

        # 7. Unsigned alg=none JWT rejected -> 401
        unsigned = jwt.encode(
            {"sub": str(user_a_id), "aud": "authenticated", "exp": 9999999999},
            key="",
            algorithm="none",
        )
        r_none = client.get("/web-only", headers={"Authorization": f"Bearer {unsigned}"})
        assert r_none.status_code == 401

        # 8. Internal cron endpoint rejects missing/wrong secret
        assert client.post("/internal/cleanup").status_code == 401
        assert (
            client.post("/internal/cleanup", headers={"X-Internal-Cron-Secret": "bad"}).status_code
            == 401
        )
        assert (
            client.post(
                "/internal/cleanup", headers={"X-Internal-Cron-Secret": "super-cron-secret"}
            ).status_code
            == 200
        )


def test_postgres_trigger_auto_provisions_three_credits_and_atomic_lifecycle(
    pg_session: Session,
) -> None:
    """Real PostgreSQL 15 integration test (CI & when TEST_DATABASE_URL is configured)."""
    uid = uuid.uuid4()

    # Step 1: Unverified auth.users insert MUST NOT provision public.users yet
    pg_session.execute(
        text(
            """
            INSERT INTO auth.users (
                id, email, email_confirmed_at, raw_app_meta_data, raw_user_meta_data
            )
            VALUES (
                :uid, 'Rina@Kampus.ac.id', NULL,
                '{"provider": "email"}'::jsonb, '{"full_name": "Rina"}'::jsonb
            )
            """
        ),
        {"uid": uid},
    )
    pg_session.commit()
    assert pg_session.get(User, uid) is None

    # Step 2: Confirm email -> Trigger creates public.users (3 credits) + SIGNUP_BONUS ledger
    pg_session.execute(
        text("UPDATE auth.users SET email_confirmed_at = NOW() WHERE id = :uid"),
        {"uid": uid},
    )
    pg_session.commit()

    user = pg_session.get(User, uid)
    assert user is not None
    assert user.email == "rina@kampus.ac.id"
    assert user.credit_balance == 3
    assert user.credit_reserved == 0

    bonus_count = pg_session.execute(
        text(
            "SELECT COUNT(*) FROM public.credit_transactions "
            "WHERE user_id = :uid AND reason = 'SIGNUP_BONUS' AND amount = 3"
        ),
        {"uid": uid},
    ).scalar_one()
    assert bonus_count == 1

    # Step 3: Reserve -> Commit (balance 3 -> 2, idempotent double commit returns False)
    r1 = reserve_credit(pg_session, user_id=uid)
    assert r1.remaining_balance == 2
    assert (
        commit_credit(pg_session, reservation_id=r1.reservation_id, analysis_id="anl_PG_01")
        is True
    )
    assert (
        commit_credit(pg_session, reservation_id=r1.reservation_id, analysis_id="anl_PG_01")
        is False
    )

    # Step 4: Reserve -> Release (balance 2 -> 1 -> 2, idempotent double release returns False)
    r2 = reserve_credit(pg_session, user_id=uid)
    assert r2.remaining_balance == 1
    assert release_credit(pg_session, reservation_id=r2.reservation_id) is True
    assert release_credit(pg_session, reservation_id=r2.reservation_id) is False

    pg_session.expire_all()
    refreshed = pg_session.get(User, uid)
    assert refreshed is not None
    assert refreshed.credit_balance == 2
    assert refreshed.credit_reserved == 0

    # Step 5: Stale reservation (> 5 min) auto-released by lazy sweeper
    r3 = reserve_credit(pg_session, user_id=uid)
    pg_session.execute(
        text(
            "UPDATE public.credit_reservations "
            "SET expires_at = NOW() - INTERVAL '10 minutes' WHERE id = :rid"
        ),
        {"rid": r3.reservation_id},
    )
    pg_session.commit()
    assert sweep_expired_reservations(pg_session, user_id=uid) == 1

    pg_session.expire_all()
    after_sweep = pg_session.get(User, uid)
    assert after_sweep is not None
    assert after_sweep.credit_balance == 2
    assert after_sweep.credit_reserved == 0


def test_postgres_rate_limiter_and_api_quota_atomic(pg_session: Session) -> None:
    """Verify Postgres sliding-window rate limiter & B2B API quota deduction against Postgres 15."""
    fixed_now = datetime(2026, 12, 16, 12, 0, 20, tzinfo=UTC)
    bucket = f"test:{uuid.uuid4()}"

    first = check_and_increment_rate_limit(pg_session, bucket_key=bucket, limit=2, now=fixed_now)
    second = check_and_increment_rate_limit(pg_session, bucket_key=bucket, limit=2, now=fixed_now)
    assert first.remaining == 1
    assert second.remaining == 0

    with pytest.raises(AppProblemException) as exc_429:
        check_and_increment_rate_limit(pg_session, bucket_key=bucket, limit=2, now=fixed_now)
    assert exc_429.value.code == ErrorCode.RATE_LIMITED
    assert exc_429.value.status_code == 429
    assert int(exc_429.value.headers["Retry-After"]) == 40

    # Organization API quota consume & refund
    org = Organization(
        name="Mitra Uji",
        org_type="humas",
        use_case_summary="Pengujian API",
        pic_contact="pic@mitra.id",
        status="APPROVED",
        api_quota_total=1,
        api_quota_used=0,
    )
    pg_session.add(org)
    pg_session.commit()
    pg_session.refresh(org)

    assert consume_api_quota(pg_session, org_id=org.id) == 0
    with pytest.raises(AppProblemException) as exc_402:
        consume_api_quota(pg_session, org_id=org.id)
    assert exc_402.value.code == ErrorCode.INSUFFICIENT_CREDIT

    refund_api_quota(pg_session, org_id=org.id)
    assert consume_api_quota(pg_session, org_id=org.id) == 0
