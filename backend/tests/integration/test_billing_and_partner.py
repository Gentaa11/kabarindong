"""Full PostgreSQL 15 integration tests for QRIS billing, Partner API & Cleanup (T23)."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ErrorCode
from app.db.session import get_db
from app.main import create_app

T23_BILLING_JWT_SECRET = "t23-integration-billing-partner-secret-32"
T23_CRON_SECRET = "t23-integration-cron-secret"
VALID_JPEG_BYTES = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"\x00" * 48

INDONESIAN_NEWS_TEXT = (
    "Kementerian pendidikan meluncurkan program beasiswa riset bagi mahasiswa tingkat akhir "
    "di seluruh perguruan tinggi negeri dan swasta pada awal semester ini. "
    "Program tersebut dirancang untuk mendorong inovasi teknologi tepat guna serta membantu "
    "penelitian terapan yang bermanfaat langsung bagi masyarakat di berbagai daerah. "
    "Para dosen pembimbing menyambut baik dukungan pendanaan tersebut karena memudahkan tim "
    "peneliti mengakses perangkat lunak ilmiah dan publikasi jurnal nasional terakreditasi. "
    "Mahasiswa penerima beasiswa mengaku sangat terbantu dalam menyelesaikan tugas akhir "
    "secara tepat waktu tanpa terkendala biaya pengumpulan data lapangan. "
    "Pihak panitia memastikan proses seleksi berlangsung objektif dan transparan melalui "
    "penilaian proposal oleh dewan pakar independen dari berbagai universitas."
)


def _sign_jwt(sub: uuid.UUID, email: str) -> str:
    payload = {
        "sub": str(sub),
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
    }
    return jwt.encode(payload, T23_BILLING_JWT_SECRET, algorithm="HS256")


def _provision_user(db: Session, email: str, *, role: str = "user") -> uuid.UUID:
    uid = uuid.uuid4()
    db.execute(
        text("INSERT INTO auth.users (id, email, email_confirmed_at) VALUES (:uid, :email, NOW())"),
        {"uid": uid, "email": email},
    )
    if role == "admin":
        db.execute(text("UPDATE public.users SET role = 'admin' WHERE id = :uid"), {"uid": uid})
    db.commit()
    return uid


def test_qris_unique_codes_magic_bytes_and_admin_workflow(
    pg_engine: Engine,
    pg_session: Session,
) -> None:
    """Verify collision-free QRIS amounts across 5 orders, proof upload guard & admin approval."""
    user_id = _provision_user(pg_session, "buyer@kampus.ac.id", role="user")
    admin_id = _provision_user(pg_session, "admin@kabarindong.id", role="admin")
    session_factory = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    user_hdr = {"Authorization": f"Bearer {_sign_jwt(user_id, 'buyer@kampus.ac.id')}"}
    admin_hdr = {"Authorization": f"Bearer {_sign_jwt(admin_id, 'admin@kabarindong.id')}"}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", T23_BILLING_JWT_SECRET),
        TestClient(app) as client,
    ):
        plans = {p["code"]: p for p in client.get("/plans").json()["items"]}
        plan_id = plans["web_hemat_10"]["id"]

        # Create 5 active orders -> all payable_amount_idr must be unique
        created_orders = [
            client.post("/orders", json={"plan_id": plan_id}, headers=user_hdr)
            for _ in range(5)
        ]
        assert all(r.status_code == 201 for r in created_orders)
        payables = [r.json()["payable_amount_idr"] for r in created_orders]
        assert len(set(payables)) == 5

        first_order_id = created_orders[0].json()["id"]

        # Fake .php file with spoofed image/jpeg Content-Type rejected (422)
        r_bad = client.post(
            f"/orders/{first_order_id}/confirm-payment",
            files={"proof": ("hack.jpg", b"<?php phpinfo(); ?>", "image/jpeg")},
            headers=user_hdr,
        )
        assert r_bad.status_code == 422
        assert r_bad.json()["code"] == ErrorCode.VALIDATION_ERROR.value

        # Valid JPEG accepted -> MENUNGGU_VERIFIKASI (balance still 3)
        r_ok = client.post(
            f"/orders/{first_order_id}/confirm-payment",
            files={"proof": ("struk.jpg", VALID_JPEG_BYTES, "image/jpeg")},
            headers=user_hdr,
        )
        assert r_ok.status_code == 200
        assert r_ok.json()["status"] == "MENUNGGU_VERIFIKASI"
        assert client.get("/me", headers=user_hdr).json()["credit_balance"] == 3

        # Admin approves -> +10 credits (3 -> 13)
        r_approve = client.post(f"/admin/orders/{first_order_id}/approve", headers=admin_hdr)
        assert r_approve.status_code == 200
        assert r_approve.json()["status"] == "DISETUJUI"
        assert client.get("/me", headers=user_hdr).json()["credit_balance"] == 13


def test_partner_api_end_to_end_and_revoke_key(
    pg_engine: Engine,
    pg_session: Session,
) -> None:
    """Verify Partner by-approval -> API key -> /v1/analyses/text -> quota -> revoke -> 401."""
    user_id = _provision_user(pg_session, "partner@kampus.ac.id", role="user")
    admin_id = _provision_user(pg_session, "admin-p@kabarindong.id", role="admin")
    session_factory = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    user_hdr = {"Authorization": f"Bearer {_sign_jwt(user_id, 'partner@kampus.ac.id')}"}
    admin_hdr = {"Authorization": f"Bearer {_sign_jwt(admin_id, 'admin-p@kabarindong.id')}"}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", T23_BILLING_JWT_SECRET),
        patch("app.api.deps.settings.INTERNAL_CRON_SECRET", T23_CRON_SECRET),
        TestClient(app) as client,
    ):
        # 1. Submit partner application
        r_apply = client.post(
            "/partner/applications",
            json={
                "name": "LPM Kampus Integrasi",
                "use_case": "Analisis sentimen berita kampus otomatis melalui API.",
                "contact_email": "lpm@kampus.ac.id",
                "requested_plan_code": "api_sandbox",
            },
            headers=user_hdr,
        )
        assert r_apply.status_code == 201
        org_id = r_apply.json()["id"]

        # 2. Admin approves with api_sandbox (100 req/month)
        plans = {p["code"]: p for p in client.get("/plans?channel=api").json()["items"]}
        r_app = client.post(
            f"/admin/partners/{org_id}/approve",
            json={"plan_id": plans["api_sandbox"]["id"]},
            headers=admin_hdr,
        )
        assert r_app.status_code == 200
        assert r_app.json()["status"] == "APPROVED"

        # 3. Partner issues X-API-Key
        r_key = client.post(
            "/partner/keys",
            json={"label": "Pipeline LPM", "environment": "live"},
            headers=user_hdr,
        )
        assert r_key.status_code == 201
        raw_key = r_key.json()["raw_key"]
        key_id = r_key.json()["id"]
        assert raw_key.startswith("sk_live_")

        # 4. Call /v1/analyses/text with X-API-Key -> quota 100 -> 99
        r_anl = client.post(
            "/v1/analyses/text",
            json={
                "title": "Program Beasiswa Riset Mahasiswa Diluncurkan",
                "content": INDONESIAN_NEWS_TEXT,
                "portal": "kampus.ac.id",
            },
            headers={"X-API-Key": raw_key},
        )
        assert r_anl.status_code == 200
        assert r_anl.headers["X-Quota-Remaining"] == "99"

        # 5. Revoke API key -> subsequent request rejected with 401
        r_rev = client.delete(f"/partner/keys/{key_id}", headers=user_hdr)
        assert r_rev.status_code == 200
        assert client.get("/v1/usage", headers={"X-API-Key": raw_key}).status_code == 401

        # 6. Internal maintenance cleanup responds 200 with valid cron secret
        r_clean = client.post(
            "/internal/maintenance/cleanup",
            headers={"X-Internal-Cron-Secret": T23_CRON_SECRET},
        )
        assert r_clean.status_code == 200
        assert set(r_clean.json().keys()) == {
            "released_reservations",
            "expired_orders",
            "purged_cache_entries",
            "purged_rate_limit_buckets",
        }
