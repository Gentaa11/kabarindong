"""PostgreSQL 15 concurrency & race-condition tests using ThreadPoolExecutor (TRD §12.1, T23)."""

from __future__ import annotations

import threading
import uuid
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ErrorCode
from app.db.models import Order, User
from app.db.session import get_db
from app.main import create_app

T23_CONC_JWT_SECRET = "t23-concurrency-race-test-jwt-secret-32b"

INDONESIAN_ARTICLE = (
    "Pemerintah daerah resmi meresmikan layanan transportasi umum terintegrasi di kawasan "
    "pusat kota guna mengurangi kemacetan lalu lintas pada jam berangkat kerja masyarakat. "
    "Warga menyambut positif kehadiran armada bus listrik baru tersebut karena tarifnya "
    "terjangkau dan jadwal keberangkatannya dinilai lebih tepat waktu dibandingkan sebelumnya. "
    "Dinas perhubungan menyatakan seluruh halte telah dilengkapi papan informasi digital "
    "sehingga penumpang dapat memantau posisi kendaraan secara langsung melalui ponsel. "
    "Pengamat tata kota menilai langkah modernisasi angkutan massal ini akan mendorong "
    "penurunan emisi karbon sekaligus meningkatkan produktivitas ekonomi wilayah perkotaan. "
    "Pemerintah berjanji memperluas rute layanan hingga kawasan pemukiman penyangga pada "
    "kuartal berikutnya berdasarkan evaluasi tingkat keterisian penumpang setiap bulan."
)


def _sign_jwt(sub: uuid.UUID, email: str) -> str:
    payload = {
        "sub": str(sub),
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
    }
    return jwt.encode(payload, T23_CONC_JWT_SECRET, algorithm="HS256")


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


def test_concurrent_analyses_with_single_credit_zero_race_condition(
    pg_engine: Engine,
    pg_session: Session,
) -> None:
    """2 parallel POST /v1/analyses/text on credit_balance=1 -> strictly 1x 200 & 1x 402."""
    uid = _provision_user(pg_session, "race-credit@kampus.ac.id")
    pg_session.execute(
        text("UPDATE public.users SET credit_balance = 1, credit_reserved = 0 WHERE id = :uid"),
        {"uid": uid},
    )
    pg_session.commit()

    session_factory = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    headers = {"Authorization": f"Bearer {_sign_jwt(uid, 'race-credit@kampus.ac.id')}"}
    barrier = threading.Barrier(2)

    def _worker(idx: int) -> tuple[int, dict[str, object]]:
        with TestClient(app) as client:
            barrier.wait(timeout=10.0)
            resp = client.post(
                "/v1/analyses/text",
                json={
                    "title": f"Uji Konkurensi Kredit Artikel {idx}",
                    "content": INDONESIAN_ARTICLE,
                    "portal": "uji-konkurensi.id",
                },
                headers=headers,
            )
            return resp.status_code, resp.json()

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", T23_CONC_JWT_SECRET),
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        futures = [pool.submit(_worker, i) for i in range(2)]
        results = [f.result(timeout=30.0) for f in futures]

    statuses = sorted(code for code, _ in results)
    assert statuses == [200, 402], f"Expected [200, 402], got {results}"

    failed_body = next(body for code, body in results if code == 402)
    assert failed_body["code"] == ErrorCode.INSUFFICIENT_CREDIT.value
    assert failed_body["credit_charged"] is False

    pg_session.expire_all()
    user = pg_session.get(User, uid)
    assert user is not None
    assert user.credit_balance == 0
    assert user.credit_reserved == 0

    usage_tx_count = pg_session.execute(
        text(
            "SELECT COUNT(*) FROM public.credit_transactions "
            "WHERE user_id = :uid AND reason = 'ANALYSIS_USAGE'"
        ),
        {"uid": uid},
    ).scalar_one()
    assert usage_tx_count == 1


def test_concurrent_admin_order_approve_idempotent_zero_double_credit(
    pg_engine: Engine,
    pg_session: Session,
) -> None:
    """2 parallel POST /admin/orders/{id}/approve -> strictly 1x 200 & 1x 409, +10 credits once."""
    user_id = _provision_user(pg_session, "race-buyer@kampus.ac.id", role="user")
    admin_id = _provision_user(pg_session, "race-admin@kabarindong.id", role="admin")

    session_factory = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    app = create_app()

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    user_hdr = {"Authorization": f"Bearer {_sign_jwt(user_id, 'race-buyer@kampus.ac.id')}"}
    admin_hdr = {"Authorization": f"Bearer {_sign_jwt(admin_id, 'race-admin@kabarindong.id')}"}

    with patch("app.core.security.settings.SUPABASE_JWT_SECRET", T23_CONC_JWT_SECRET):
        # Create and confirm an order for Paket Hemat (+10 credits)
        with TestClient(app) as setup_client:
            plans = {p["code"]: p for p in setup_client.get("/plans").json()["items"]}
            r_ord = setup_client.post(
                "/orders",
                json={"plan_id": plans["web_hemat_10"]["id"]},
                headers=user_hdr,
            )
            assert r_ord.status_code == 201
            order_id = r_ord.json()["id"]

            r_conf = setup_client.post(f"/orders/{order_id}/confirm-payment", headers=user_hdr)
            assert r_conf.status_code == 200
            assert r_conf.json()["status"] == "MENUNGGU_VERIFIKASI"

        barrier = threading.Barrier(2)

        def _approve_worker() -> tuple[int, dict[str, object]]:
            with TestClient(app) as client:
                barrier.wait(timeout=10.0)
                resp = client.post(f"/admin/orders/{order_id}/approve", headers=admin_hdr)
                return resp.status_code, resp.json()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(_approve_worker) for _ in range(2)]
            results = [f.result(timeout=30.0) for f in futures]

    statuses = sorted(code for code, _ in results)
    assert statuses == [200, 409], f"Expected [200, 409], got {results}"

    pg_session.expire_all()
    user = pg_session.get(User, user_id)
    order = pg_session.get(Order, uuid.UUID(order_id))
    assert user is not None
    assert order is not None
    assert order.status == "DISETUJUI"
    assert user.credit_balance == 13  # 3 signup + 10 topup EXACTLY ONCE

    topup_count = pg_session.execute(
        text(
            "SELECT COUNT(*) FROM public.credit_transactions "
            "WHERE user_id = :uid AND reason = 'ORDER_TOPUP'"
        ),
        {"uid": user_id},
    ).scalar_one()
    assert topup_count == 1

    audit_count = pg_session.execute(
        text(
            "SELECT COUNT(*) FROM public.audit_logs "
            "WHERE action = 'ORDER_APPROVED' AND target_id = :oid"
        ),
        {"oid": order_id},
    ).scalar_one()
    assert audit_count == 1
