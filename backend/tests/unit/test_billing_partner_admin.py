"""Unit & PostgreSQL 15 integration tests for T21 Billing, QRIS, Partner, Admin & Cleanup."""

from __future__ import annotations

import re
import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import Principal, get_current_principal, get_current_web_user
from app.billing.manual_qris import (
    build_whatsapp_url,
    generate_order_code,
)
from app.billing.rate_limit import RateLimitResult
from app.billing.storage import MAX_PROOF_BYTES, detect_image_magic_bytes
from app.core.errors import AppProblemException, ErrorCode
from app.db.models import Organization, Plan, User
from app.db.session import get_db
from app.main import create_app

T21_JWT_SECRET = "t21-billing-partner-admin-jwt-secret-32b"
T21_CRON_SECRET = "t21-super-secret-cron-token"

VALID_JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 64
VALID_PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
VALID_WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBP" + b"\x00" * 64


def _sign_jwt(sub: uuid.UUID, email: str) -> str:
    payload = {
        "sub": str(sub),
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
    }
    return jwt.encode(payload, T21_JWT_SECRET, algorithm="HS256")


def _ok_rl(limit: int = 30) -> RateLimitResult:
    return RateLimitResult(
        allowed=True,
        limit=limit,
        remaining=limit - 1,
        reset_unix=int((datetime.now(UTC) + timedelta(minutes=1)).timestamp()),
        retry_after=60,
        estimated_count=1.0,
    )


def test_magic_bytes_validation_and_size_limit() -> None:
    assert detect_image_magic_bytes(VALID_JPEG_BYTES).extension == "jpg"
    assert detect_image_magic_bytes(VALID_PNG_BYTES).extension == "png"
    assert detect_image_magic_bytes(VALID_WEBP_BYTES).extension == "webp"

    for invalid in (b"", b"<?php echo 'pwn'; ?>", b"<html>not an image</html>", b"RIFF1234AVI "):
        with pytest.raises(AppProblemException) as exc:
            detect_image_magic_bytes(invalid)
        assert exc.value.code == ErrorCode.VALIDATION_ERROR
        assert exc.value.status_code == 422

    oversize = VALID_JPEG_BYTES + (b"x" * (MAX_PROOF_BYTES + 1))
    with pytest.raises(AppProblemException) as exc_big:
        detect_image_magic_bytes(oversize)
    assert exc_big.value.code == ErrorCode.VALIDATION_ERROR


def test_order_code_and_whatsapp_url_format() -> None:
    fixed = datetime(2026, 12, 16, 10, 0, tzinfo=UTC)
    code = generate_order_code(fixed)
    assert re.match(r"^ORD-20261216-[A-Z0-9]{4}$", code)

    with patch("app.billing.manual_qris.settings.ADMIN_WHATSAPP_NUMBER", "6281234567890"):
        wa = build_whatsapp_url(
            order_code=code,
            payable_amount=9953,
            plan_name="Paket Hemat",
            user_email="user@kampus.ac.id",
        )
    assert wa.startswith("https://wa.me/6281234567890?text=")
    assert "Rp9.953" in wa or "Rp9.953".replace(".", "%2E") in wa
    assert code in wa


def test_openapi_registers_all_stage0_paths() -> None:
    app = create_app()
    paths = app.openapi()["paths"]
    expected = {
        "/v1/health",
        "/v1/analyses",
        "/v1/analyses/text",
        "/v1/analyses/{id}",
        "/v1/usage",
        "/me",
        "/plans",
        "/orders",
        "/orders/{id}",
        "/orders/{id}/confirm-payment",
        "/partner/applications",
        "/partner/applications/me",
        "/partner/keys",
        "/partner/keys/{key_id}",
        "/admin/orders",
        "/admin/orders/{id}/approve",
        "/admin/orders/{id}/reject",
        "/admin/partners",
        "/admin/partners/{org_id}/approve",
        "/admin/partners/{org_id}/reject",
        "/admin/audit-logs",
        "/internal/maintenance/cleanup",
    }
    missing = expected - set(paths.keys())
    assert not missing, f"Missing routes in FastAPI OpenAPI: {missing}"


def test_usage_endpoint_web_and_api_unit() -> None:
    uid = uuid.uuid4()
    org_id = uuid.uuid4()
    user_obj = User(
        id=uid, email="web@kampus.ac.id", role="user", credit_balance=5, credit_reserved=1
    )
    org_obj = Organization(
        id=org_id,
        name="Humas Kampus",
        org_type="humas",
        use_case_summary="Monitoring berita kampus",
        pic_contact="humas@kampus.ac.id",
        status="APPROVED",
        api_quota_total=2000,
        api_quota_used=125,
    )

    class _StubDb:
        def get(self, model: type[Any], ident: Any) -> Any:
            if model is User and ident == uid:
                return user_obj
            if model is Organization and ident == org_id:
                return org_obj
            return None

    stub_db = _StubDb()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: stub_db

    web_principal = Principal(
        channel="web",
        user_id=uid,
        org_id=None,
        api_key_id=None,
        role="user",
        email="web@kampus.ac.id",
        scopes=("analyses:write", "analyses:read", "usage:read"),
        rate_limit_per_min=10,
    )
    app.dependency_overrides[get_current_principal] = lambda: web_principal

    with (
        patch("app.api.v1.usage.check_and_increment_rate_limit", return_value=_ok_rl()),
        patch("app.api.v1.usage.sweep_expired_reservations", return_value=0),
        TestClient(app) as client,
    ):
        r_web = client.get("/v1/usage")
        assert r_web.status_code == 200
        b_web = r_web.json()
        assert b_web["channel"] == "web"
        assert b_web["credit_balance"] == 5
        assert b_web["credit_reserved"] == 1
        assert r_web.headers["X-Quota-Remaining"] == "5"

    api_principal = Principal(
        channel="api",
        user_id=None,
        org_id=org_id,
        api_key_id=uuid.uuid4(),
        role="partner",
        email=None,
        scopes=("usage:read",),
        rate_limit_per_min=30,
    )
    app.dependency_overrides[get_current_principal] = lambda: api_principal

    with (
        patch("app.api.v1.usage.check_and_increment_rate_limit", return_value=_ok_rl(30)),
        TestClient(app) as client,
    ):
        r_api = client.get("/v1/usage")
        assert r_api.status_code == 200
        b_api = r_api.json()
        assert b_api["channel"] == "api"
        assert b_api["api_quota_total"] == 2000
        assert b_api["api_quota_used"] == 125
        assert b_api["api_quota_remaining"] == 1875
        assert r_api.headers["X-Quota-Remaining"] == "1875"


def test_admin_rbac_and_cron_secret_guards_unit() -> None:
    regular_user = User(
        id=uuid.uuid4(),
        email="biasa@kampus.ac.id",
        role="user",
        credit_balance=3,
        credit_reserved=0,
    )
    app = create_app()
    app.dependency_overrides[get_current_web_user] = lambda: regular_user

    with (
        patch("app.api.deps.settings.INTERNAL_CRON_SECRET", T21_CRON_SECRET),
        TestClient(app) as client,
    ):
        assert client.get("/admin/orders").status_code == 403
        assert client.get("/admin/partners").status_code == 403
        assert client.get("/admin/audit-logs").status_code == 403
        assert client.post("/internal/maintenance/cleanup").status_code == 401
        assert (
            client.post(
                "/internal/maintenance/cleanup",
                headers={"X-Internal-Cron-Secret": "wrong-secret"},
            ).status_code
            == 401
        )


def _provision_pg_user(pg_session: Session, *, email: str, role: str = "user") -> uuid.UUID:
    uid = uuid.uuid4()
    pg_session.execute(
        text(
            "INSERT INTO auth.users (id, email, email_confirmed_at) VALUES (:uid, :email, NOW())"
        ),
        {"uid": uid, "email": email},
    )
    if role == "admin":
        pg_session.execute(
            text("UPDATE public.users SET role = 'admin' WHERE id = :uid"),
            {"uid": uid},
        )
    pg_session.commit()
    return uid


def test_postgres_qris_order_lifecycle_approve_reject_and_idempotency(
    pg_session: Session,
) -> None:
    """Full PostgreSQL 15 integration test for /plans, /orders*, and /admin/orders*."""
    user_id = _provision_pg_user(pg_session, email="pembeli@kampus.ac.id", role="user")
    admin_id = _provision_pg_user(pg_session, email="admin@kabarindong.id", role="admin")

    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        yield pg_session

    app.dependency_overrides[get_db] = _override_db
    user_hdr = {"Authorization": f"Bearer {_sign_jwt(user_id, 'pembeli@kampus.ac.id')}"}
    admin_hdr = {"Authorization": f"Bearer {_sign_jwt(admin_id, 'admin@kabarindong.id')}"}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", T21_JWT_SECRET),
        TestClient(app) as client,
    ):
        # 1. GET /plans public catalog
        r_plans = client.get("/plans")
        assert r_plans.status_code == 200
        plans = {p["code"]: p for p in r_plans.json()["items"]}
        assert {"web_hemat_10", "web_reguler_50", "api_sandbox", "api_basic_2000"} <= set(plans)

        r_web_plans = client.get("/plans?channel=web")
        assert r_web_plans.status_code == 200
        assert all(p["channel"] == "web" for p in r_web_plans.json()["items"])

        # 2. Free api_sandbox cannot be ordered via QRIS checkout
        r_free = client.post(
            "/orders",
            json={"plan_id": plans["api_sandbox"]["id"]},
            headers=user_hdr,
        )
        assert r_free.status_code == 422

        # 3. Create 2 concurrent/sequential orders for Paket Hemat -> distinct payable_amount_idr
        r_ord1 = client.post(
            "/orders",
            json={"plan_id": plans["web_hemat_10"]["id"]},
            headers=user_hdr,
        )
        assert r_ord1.status_code == 201
        ord1 = r_ord1.json()
        assert ord1["status"] == "MENUNGGU_PEMBAYARAN"
        assert 1 <= ord1["unique_code"] <= 99
        assert ord1["payable_amount_idr"] == 10000 - ord1["unique_code"]
        assert ord1["whatsapp_url"].startswith("https://wa.me/")

        r_ord2 = client.post(
            "/orders",
            json={"plan_id": plans["web_hemat_10"]["id"]},
            headers=user_hdr,
        )
        assert r_ord2.status_code == 201
        ord2 = r_ord2.json()
        assert ord2["payable_amount_idr"] != ord1["payable_amount_idr"]

        # 4. Spoofed PHP file rejected on confirm-payment (422), status unchanged
        r_spoof = client.post(
            f"/orders/{ord1['id']}/confirm-payment",
            files={"proof": ("shell.jpg", b"<?php system($_GET['c']); ?>", "image/jpeg")},
            headers=user_hdr,
        )
        assert r_spoof.status_code == 422
        assert r_spoof.json()["code"] == ErrorCode.VALIDATION_ERROR.value

        # 5. Valid PNG proof accepted -> MENUNGGU_VERIFIKASI, NO temporary credit granted
        r_conf = client.post(
            f"/orders/{ord1['id']}/confirm-payment",
            files={"proof": ("bukti.png", VALID_PNG_BYTES, "image/png")},
            data={"notes": "Sudah transfer via BCA"},
            headers=user_hdr,
        )
        assert r_conf.status_code == 200
        assert r_conf.json()["status"] == "MENUNGGU_VERIFIKASI"

        r_me_before = client.get("/me", headers=user_hdr)
        assert r_me_before.status_code == 200
        assert r_me_before.json()["credit_balance"] == 3

        # 6. Admin FIFO queue lists ord1
        r_queue = client.get("/admin/orders?status=MENUNGGU_VERIFIKASI", headers=admin_hdr)
        assert r_queue.status_code == 200
        assert r_queue.json()["total_items"] == 1
        assert r_queue.json()["items"][0]["id"] == ord1["id"]

        # 7. Admin approves ord1 -> balance 3 -> 13 + idempotent second click returns 409
        r_app1 = client.post(f"/admin/orders/{ord1['id']}/approve", headers=admin_hdr)
        assert r_app1.status_code == 200
        assert r_app1.json()["status"] == "DISETUJUI"

        r_app2 = client.post(f"/admin/orders/{ord1['id']}/approve", headers=admin_hdr)
        assert r_app2.status_code == 409

        r_me_after = client.get("/me", headers=user_hdr)
        assert r_me_after.json()["credit_balance"] == 13

        # 8. Admin rejects ord2 with mandatory reason
        r_rej = client.post(
            f"/admin/orders/{ord2['id']}/reject",
            json={"reason": "Mutasi belum masuk ke rekening QRIS."},
            headers=admin_hdr,
        )
        assert r_rej.status_code == 200
        assert r_rej.json()["status"] == "DITOLAK"
        assert "Mutasi" in r_rej.json()["rejection_reason"]

        # 9. User sees both orders in GET /orders and can view detail
        r_list = client.get("/orders", headers=user_hdr)
        assert r_list.status_code == 200
        assert len(r_list.json()["items"]) == 2

        r_det = client.get(f"/orders/{ord1['id']}", headers=user_hdr)
        assert r_det.status_code == 200
        assert r_det.json()["status"] == "DISETUJUI"


def test_postgres_partner_approval_api_keys_usage_and_maintenance_cleanup(
    pg_session: Session,
) -> None:
    """Full PostgreSQL 15 integration test for Partner API, API keys, Audit Logs & Cleanup."""
    user_id = _provision_pg_user(pg_session, email="mitra@kampus.ac.id", role="user")
    admin_id = _provision_pg_user(pg_session, email="admin2@kabarindong.id", role="admin")

    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        yield pg_session

    app.dependency_overrides[get_db] = _override_db
    user_hdr = {"Authorization": f"Bearer {_sign_jwt(user_id, 'mitra@kampus.ac.id')}"}
    admin_hdr = {"Authorization": f"Bearer {_sign_jwt(admin_id, 'admin2@kabarindong.id')}"}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", T21_JWT_SECRET),
        patch("app.api.deps.settings.INTERNAL_CRON_SECRET", T21_CRON_SECRET),
        TestClient(app) as client,
    ):
        # 1. No application yet -> 404
        assert client.get("/partner/applications/me", headers=user_hdr).status_code == 404

        # 2. Submit partner application -> 201 PENDING; duplicate -> 409
        r_apply = client.post(
            "/partner/applications",
            json={
                "name": "Humas Universitas Uji",
                "website": "https://humas.kampus.ac.id",
                "use_case": "Pemantauan sentimen berita pemberitaan kampus harian.",
                "contact_email": "humas@kampus.ac.id",
                "requested_plan_code": "api_sandbox",
            },
            headers=user_hdr,
        )
        assert r_apply.status_code == 201
        org = r_apply.json()
        assert org["status"] == "PENDING"

        assert (
            client.post(
                "/partner/applications",
                json={
                    "name": "Duplikat Org",
                    "use_case": "Pemantauan sentimen berita duplikat.",
                    "contact_email": "dup@kampus.ac.id",
                },
                headers=user_hdr,
            ).status_code
            == 409
        )

        # 3. Cannot create API key while PENDING -> 403
        assert (
            client.post(
                "/partner/keys",
                json={"label": "Key Awal", "environment": "test"},
                headers=user_hdr,
            ).status_code
            == 403
        )

        # 4. Admin lists & approves partner with api_sandbox
        r_p_list = client.get("/admin/partners?status=PENDING", headers=admin_hdr)
        assert r_p_list.status_code == 200
        assert r_p_list.json()["total_items"] == 1

        sandbox_plan = pg_session.execute(
            text("SELECT id FROM public.plans WHERE code = 'api_sandbox'")
        ).scalar_one()

        r_p_app = client.post(
            f"/admin/partners/{org['id']}/approve",
            json={"plan_id": str(sandbox_plan)},
            headers=admin_hdr,
        )
        assert r_p_app.status_code == 200
        assert r_p_app.json()["status"] == "APPROVED"
        assert r_p_app.json()["api_quota_total"] == 100

        # 5. User profile reflects APPROVED org; user creates, uses, lists & revokes API key
        r_me = client.get("/me", headers=user_hdr)
        assert r_me.status_code == 200
        assert r_me.json()["organization"]["status"] == "APPROVED"

        r_key = client.post(
            "/partner/keys",
            json={"label": "Dashboard Humas", "environment": "test"},
            headers=user_hdr,
        )
        assert r_key.status_code == 201
        key_data = r_key.json()
        raw_key = key_data["raw_key"]
        assert raw_key.startswith("sk_test_")

        r_usage = client.get("/v1/usage", headers={"X-API-Key": raw_key})
        assert r_usage.status_code == 200
        assert r_usage.json()["channel"] == "api"
        assert r_usage.json()["api_quota_remaining"] == 100
        assert r_usage.headers["X-Quota-Remaining"] == "100"

        r_keys = client.get("/partner/keys", headers=user_hdr)
        assert r_keys.status_code == 200
        assert len(r_keys.json()["items"]) == 1
        assert "raw_key" not in r_keys.json()["items"][0]

        r_rev = client.delete(f"/partner/keys/{key_data['id']}", headers=user_hdr)
        assert r_rev.status_code == 200
        assert r_rev.json()["revoked_at"] is not None

        assert client.get("/v1/usage", headers={"X-API-Key": raw_key}).status_code == 401

        # 6. Admin audit logs contain PARTNER_APPROVED
        r_logs = client.get("/admin/audit-logs", headers=admin_hdr)
        assert r_logs.status_code == 200
        actions = [item["action"] for item in r_logs.json()["items"]]
        assert "PARTNER_APPROVED" in actions

        # 7. Maintenance cleanup clears expired reservation, order, cache & rate-limit bucket
        web_plan = pg_session.query(Plan).filter_by(code="web_hemat_10").one()
        pg_session.execute(
            text(
                "UPDATE public.users SET credit_balance = 2, credit_reserved = 1 WHERE id = :uid"
            ),
            {"uid": user_id},
        )
        pg_session.execute(
            text(
                """
                INSERT INTO public.credit_reservations (user_id, status, expires_at)
                VALUES (:uid, 'RESERVED', NOW() - INTERVAL '15 minutes')
                """
            ),
            {"uid": user_id},
        )
        pg_session.execute(
            text(
                """
                INSERT INTO public.orders (
                    order_code, user_id, plan_id, base_amount, unique_code,
                    payable_amount, status, expires_at
                )
                VALUES (
                    'ORD-20260101-EXPD', :uid, :pid, 10000, 77, 9923,
                    'MENUNGGU_PEMBAYARAN', NOW() - INTERVAL '2 hours'
                )
                """
            ),
            {"uid": user_id, "pid": web_plan.id},
        )
        pg_session.execute(
            text(
                """
                INSERT INTO public.analysis_cache (
                    url_hash, canonical_url, model_version, result_snapshot, expires_at
                )
                VALUES (
                    :h, 'https://contoh.id/lama', 'dummy-keyword-v0.1', '{}'::jsonb,
                    NOW() - INTERVAL '1 hour'
                )
                """
            ),
            {"h": "b" * 64},
        )
        pg_session.execute(
            text(
                """
                INSERT INTO public.rate_limit_buckets (bucket_key, window_start, request_count)
                VALUES ('user:old', NOW() - INTERVAL '3 hours', 5)
                """
            )
        )
        pg_session.commit()

        r_clean = client.post(
            "/internal/maintenance/cleanup",
            headers={"X-Internal-Cron-Secret": T21_CRON_SECRET},
        )
        assert r_clean.status_code == 200
        clean = r_clean.json()
        assert clean["released_reservations"] == 1
        assert clean["expired_orders"] == 1
        assert clean["purged_cache_entries"] == 1
        assert clean["purged_rate_limit_buckets"] >= 1

        pg_session.expire_all()
        restored = pg_session.get(User, user_id)
        assert restored is not None
        assert restored.credit_balance == 3
        assert restored.credit_reserved == 0
