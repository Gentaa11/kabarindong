"""Unit tests for T14: JWT verification, API keys, rate limiter, atomic credits, and deps."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Annotated, Any
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.api.deps import (
    Principal,
    get_current_principal,
    get_current_web_user,
    require_admin,
    require_scope,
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
from app.billing.rate_limit import (
    check_and_increment_rate_limit,
    compute_sliding_window_estimate,
)
from app.core.errors import AppProblemException, ErrorCode, register_exception_handlers
from app.core.security import (
    constant_time_equals,
    generate_api_key,
    hash_api_key,
    is_disposable_email,
    verify_supabase_jwt,
)
from app.db.models import ApiKey, Organization, Plan, User
from app.db.session import get_db

TEST_HS256_SECRET = "unit-test-super-secret-jwt-key-32-bytes"
READ_SCOPE_DEP = require_scope("analyses:read")
WRITE_SCOPE_DEP = require_scope("analyses:write")


class _FakeResult:
    def __init__(self, row: Any = None, scalar: Any = None) -> None:
        self._row = row
        self._scalar = scalar

    def first(self) -> Any:
        return self._row

    def scalar_one_or_none(self) -> Any:
        return self._scalar


class _FakeSession:
    """Lightweight SQLAlchemy Session double for offline unit testing."""

    def __init__(
        self,
        *,
        execute_results: list[_FakeResult] | None = None,
        objects: dict[tuple[type[Any], Any], Any] | None = None,
    ) -> None:
        self._queue = list(execute_results or [])
        self._objects = dict(objects or {})
        self.committed = 0
        self.rolled_back = 0
        self.executed_sql: list[str] = []

    def execute(self, statement: Any, params: Any = None) -> _FakeResult:
        self.executed_sql.append(str(statement))
        if self._queue:
            return self._queue.pop(0)
        return _FakeResult()

    def get(self, model: type[Any], ident: Any) -> Any:
        return self._objects.get((model, ident))

    def commit(self) -> None:
        self.committed += 1

    def rollback(self) -> None:
        self.rolled_back += 1


def _make_hs256_token(
    sub: uuid.UUID,
    *,
    email: str = "user@example.com",
    exp_delta_seconds: int = 3600,
    aud: str = "authenticated",
    secret: str = TEST_HS256_SECRET,
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(sub),
        "email": email,
        "role": "authenticated",
        "aud": aud,
        "exp": int((now + timedelta(seconds=exp_delta_seconds)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def test_jwt_hs256_and_rs256_verification_and_rejection() -> None:
    uid = uuid.uuid4()
    valid_token = _make_hs256_token(uid, email="Rina@Kampus.ac.id")
    claims = verify_supabase_jwt(valid_token, jwt_secret=TEST_HS256_SECRET)
    assert claims.sub == uid
    assert claims.email == "rina@kampus.ac.id"

    # Expired token -> 401 UNAUTHORIZED
    expired = _make_hs256_token(uid, exp_delta_seconds=-60)
    with pytest.raises(AppProblemException) as e_exp:
        verify_supabase_jwt(expired, jwt_secret=TEST_HS256_SECRET)
    assert e_exp.value.code == ErrorCode.UNAUTHORIZED

    # Wrong audience -> 401
    wrong_aud = _make_hs256_token(uid, aud="wrong")
    with pytest.raises(AppProblemException) as e_aud:
        verify_supabase_jwt(wrong_aud, jwt_secret=TEST_HS256_SECRET)
    assert e_aud.value.code == ErrorCode.UNAUTHORIZED

    # Wrong signature -> 401
    bad_sig = _make_hs256_token(uid, secret="another-wrong-secret-key-32-bytes")
    with pytest.raises(AppProblemException) as e_sig:
        verify_supabase_jwt(bad_sig, jwt_secret=TEST_HS256_SECRET)
    assert e_sig.value.code == ErrorCode.UNAUTHORIZED

    # RS256 via mocked PyJWKClient
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    rs_token = jwt.encode(
        {
            "sub": str(uid),
            "email": "rs@example.com",
            "aud": "authenticated",
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-kid-1"},
    )

    class _FakeJwksClient:
        def get_signing_key_from_jwt(self, _tok: str) -> Any:
            return SimpleNamespace(key=public_key)

    with patch("app.core.security.get_jwks_client", return_value=_FakeJwksClient()):
        rs_claims = verify_supabase_jwt(rs_token, jwks_url="https://example.supabase.co/jwks.json")
    assert rs_claims.sub == uid
    assert rs_claims.email == "rs@example.com"


def test_api_key_generation_hashing_and_disposable_email() -> None:
    live_key = generate_api_key("live")
    test_key = generate_api_key("test")
    assert live_key.raw_key.startswith("sk_live_")
    assert test_key.raw_key.startswith("sk_test_")
    assert live_key.key_prefix == live_key.raw_key[:12]
    assert len(live_key.key_hash) == 64
    assert live_key.key_hash == hash_api_key(live_key.raw_key)
    assert live_key.raw_key != test_key.raw_key
    assert constant_time_equals("secret-a", "secret-a") is True
    assert constant_time_equals("secret-a", "secret-b") is False

    assert is_disposable_email("spam@mailinator.com") is True
    assert is_disposable_email("sub@x.yopmail.com") is True
    assert is_disposable_email("mahasiswa@kampus.ac.id") is False


def test_sliding_window_rate_limiter_allows_and_blocks_429() -> None:
    est = compute_sliding_window_estimate(curr_count=5, prev_count=10, elapsed_seconds=30.0)
    assert est == 10.0

    fixed_now = datetime(2026, 12, 16, 10, 0, 30, tzinfo=UTC)
    ok_db = _FakeSession(execute_results=[_FakeResult(row=(3,)), _FakeResult(row=(4,))])
    res = check_and_increment_rate_limit(
        ok_db,  # type: ignore[arg-type]
        bucket_key="user:123",
        limit=10,
        now=fixed_now,
    )
    assert res.allowed is True
    assert res.remaining == 5
    headers = res.to_headers()
    assert headers["X-RateLimit-Limit"] == "10"
    assert headers["X-RateLimit-Remaining"] == "5"
    assert ok_db.committed == 1

    # Exceeds limit -> 429 RATE_LIMITED with Retry-After
    over_db = _FakeSession(execute_results=[_FakeResult(row=(9,)), _FakeResult(row=(6,))])
    with pytest.raises(AppProblemException) as exc_info:
        check_and_increment_rate_limit(
            over_db,  # type: ignore[arg-type]
            bucket_key="user:123",
            limit=10,
            now=fixed_now,
        )
    assert exc_info.value.code == ErrorCode.RATE_LIMITED
    assert exc_info.value.status_code == 429
    assert exc_info.value.headers["Retry-After"] == "30"


def test_atomic_credit_lifecycle_and_api_quota() -> None:
    uid = uuid.uuid4()
    rid = uuid.uuid4()
    org_id = uuid.uuid4()

    # Sweep stale reservations
    sweep_db = _FakeSession(execute_results=[_FakeResult(row=(2,))])
    assert sweep_expired_reservations(sweep_db, user_id=uid) == 2  # type: ignore[arg-type]
    assert sweep_db.committed == 1

    # Reserve success (sweep=0, update returns balance=2, insert returns rid)
    res_db = _FakeSession(
        execute_results=[_FakeResult(row=(0,)), _FakeResult(row=(2,)), _FakeResult(row=(rid,))]
    )
    reserved = reserve_credit(res_db, user_id=uid)  # type: ignore[arg-type]
    assert reserved.reservation_id == rid
    assert reserved.remaining_balance == 2
    assert res_db.committed == 1

    # Reserve insufficient credit -> 402
    empty_db = _FakeSession(execute_results=[_FakeResult(row=(0,)), _FakeResult(row=None)])
    with pytest.raises(AppProblemException) as e_402:
        reserve_credit(empty_db, user_id=uid)  # type: ignore[arg-type]
    assert e_402.value.code == ErrorCode.INSUFFICIENT_CREDIT
    assert e_402.value.status_code == 402

    # Commit success & idempotency
    commit_db = _FakeSession(execute_results=[_FakeResult(row=(rid, uid, "RESERVED"))])
    assert commit_credit(commit_db, reservation_id=rid, analysis_id="anl_01") is True  # type: ignore[arg-type]
    assert commit_db.committed == 1

    dup_commit_db = _FakeSession(execute_results=[_FakeResult(row=(rid, uid, "COMMITTED"))])
    assert commit_credit(dup_commit_db, reservation_id=rid, analysis_id="anl_01") is False  # type: ignore[arg-type]

    # Release success & idempotency
    rel_db = _FakeSession(execute_results=[_FakeResult(row=(rid, uid, "RESERVED"))])
    assert release_credit(rel_db, reservation_id=rid) is True  # type: ignore[arg-type]
    assert rel_db.committed == 1

    dup_rel_db = _FakeSession(execute_results=[_FakeResult(row=(rid, uid, "RELEASED"))])
    assert release_credit(dup_rel_db, reservation_id=rid) is False  # type: ignore[arg-type]

    # API quota consume & refund
    api_db = _FakeSession(execute_results=[_FakeResult(row=(99,))])
    assert consume_api_quota(api_db, org_id=org_id) == 99  # type: ignore[arg-type]
    refund_api_quota(api_db, org_id=org_id)  # type: ignore[arg-type]

    api_empty_db = _FakeSession(execute_results=[_FakeResult(row=None)])
    with pytest.raises(AppProblemException) as e_api:
        consume_api_quota(api_empty_db, org_id=org_id)  # type: ignore[arg-type]
    assert e_api.value.code == ErrorCode.INSUFFICIENT_CREDIT


def test_fastapi_deps_dual_channel_rbac_and_cron_secret() -> None:
    user_id = uuid.uuid4()
    admin_id = uuid.uuid4()
    org_id = uuid.uuid4()
    plan_id = uuid.uuid4()
    key_id = uuid.uuid4()
    generated = generate_api_key("live")

    regular_user = User(id=user_id, email="user@kampus.ac.id", role="user", credit_balance=3)
    admin_user = User(id=admin_id, email="admin@kampus.ac.id", role="admin", credit_balance=10)
    approved_org = Organization(
        id=org_id,
        name="Humas Kampus",
        org_type="humas",
        use_case_summary="Monitoring berita kampus",
        pic_contact="pic@kampus.ac.id",
        status="APPROVED",
        plan_id=plan_id,
        api_quota_total=100,
        api_quota_used=0,
    )
    api_plan = Plan(
        id=plan_id,
        code="api_sandbox",
        name="API Sandbox",
        channel="api",
        price_idr=0,
        credits_or_quota=100,
        rate_limit_per_min=25,
    )
    active_key = ApiKey(
        id=key_id,
        org_id=org_id,
        created_by=user_id,
        label="Main Key",
        environment="live",
        key_prefix=generated.key_prefix,
        key_hash=generated.key_hash,
        scopes=["analyses:read", "usage:read"],
        revoked_at=None,
    )

    state: dict[str, Any] = {"db": None}

    mini = FastAPI()
    register_exception_handlers(mini)

    def _override_db() -> Any:
        yield state["db"]

    mini.dependency_overrides[get_db] = _override_db

    @mini.get("/me-test")
    def me_route(u: Annotated[User, Depends(get_current_web_user)]) -> dict[str, str]:
        return {"email": u.email}

    @mini.get("/admin-test")
    def admin_route(u: Annotated[User, Depends(require_admin)]) -> dict[str, str]:
        return {"admin": u.email}

    @mini.get("/v1-read")
    def v1_read(p: Annotated[Principal, Depends(READ_SCOPE_DEP)]) -> dict[str, Any]:
        return {
            "channel": p.channel,
            "bucket": p.rate_limit_bucket_key,
            "limit": p.rate_limit_per_min,
        }

    @mini.get("/v1-write")
    def v1_write(p: Annotated[Principal, Depends(WRITE_SCOPE_DEP)]) -> dict[str, str]:
        return {"channel": p.channel}

    @mini.get("/v1-any")
    def v1_any(p: Annotated[Principal, Depends(get_current_principal)]) -> dict[str, str]:
        return {"channel": p.channel}

    @mini.post("/cron-test")
    def cron_route(_: Annotated[None, Depends(verify_internal_cron_secret)]) -> dict[str, bool]:
        return {"ok": True}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", TEST_HS256_SECRET),
        patch("app.api.deps.settings.INTERNAL_CRON_SECRET", "cron-secret-xyz"),
        TestClient(mini) as client,
    ):
        user_jwt = _make_hs256_token(user_id, email="user@kampus.ac.id")
        admin_jwt = _make_hs256_token(admin_id, email="admin@kampus.ac.id")

        # 1. Web user authenticated
        state["db"] = _FakeSession(objects={(User, user_id): regular_user})
        r1 = client.get("/me-test", headers={"Authorization": f"Bearer {user_jwt}"})
        assert r1.status_code == 200
        assert r1.json()["email"] == "user@kampus.ac.id"

        # 2. Non-admin denied on admin route -> 403
        state["db"] = _FakeSession(objects={(User, user_id): regular_user})
        r2 = client.get("/admin-test", headers={"Authorization": f"Bearer {user_jwt}"})
        assert r2.status_code == 403
        assert r2.json()["code"] == ErrorCode.FORBIDDEN.value

        # 3. Admin allowed
        state["db"] = _FakeSession(objects={(User, admin_id): admin_user})
        r3 = client.get("/admin-test", headers={"Authorization": f"Bearer {admin_jwt}"})
        assert r3.status_code == 200

        # 4. API key valid with scope analyses:read, denied on analyses:write
        state["db"] = _FakeSession(
            execute_results=[_FakeResult(scalar=active_key)],
            objects={(Organization, org_id): approved_org, (Plan, plan_id): api_plan},
        )
        r4 = client.get("/v1-read", headers={"X-API-Key": generated.raw_key})
        assert r4.status_code == 200
        assert r4.json() == {"channel": "api", "bucket": f"api:{key_id}", "limit": 25}

        state["db"] = _FakeSession(
            execute_results=[_FakeResult(scalar=active_key)],
            objects={(Organization, org_id): approved_org, (Plan, plan_id): api_plan},
        )
        r5 = client.get("/v1-write", headers={"X-API-Key": generated.raw_key})
        assert r5.status_code == 403

        # 5. Missing credentials -> 401
        state["db"] = _FakeSession()
        r6 = client.get("/v1-any")
        assert r6.status_code == 401

        # 6. Cron secret check
        r_bad_cron = client.post("/cron-test", headers={"X-Internal-Cron-Secret": "wrong"})
        assert r_bad_cron.status_code == 401
        r_ok_cron = client.post(
            "/cron-test", headers={"X-Internal-Cron-Secret": "cron-secret-xyz"}
        )
        assert r_ok_cron.status_code == 200
