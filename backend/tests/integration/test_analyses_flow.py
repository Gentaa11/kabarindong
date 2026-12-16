"""PostgreSQL 15 integration tests for `/v1/analyses*` URL, text, errors, cache & IDOR (T23)."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import PROBLEM_MEDIA_TYPE, ErrorCode
from app.db.models import User
from app.db.session import get_db
from app.main import create_app
from tests.conftest import MockNewsServer

T23_JWT_SECRET = "t23-integration-analyses-flow-secret-32b"

INDONESIAN_NEWS_TEXT = (
    "Pemerintah kota bersama dinas perdagangan menggelar operasi pasar murah di lima titik "
    "pasar tradisional guna menjaga keterjangkauan harga bahan pokok masyarakat. "
    "Warga menyambut positif kebijakan tersebut karena harga beras medium dan minyak goreng "
    "kembali stabil setelah sempat meningkat selama dua pekan terakhir. "
    "Kepala dinas menjelaskan bahwa stok pangan di gudang logistik daerah dalam kondisi aman "
    "hingga tiga bulan ke depan berkat kelancaran distribusi dari sentra produksi pertanian. "
    "Para pedagang pasar menyatakan daya beli masyarakat mulai pulih secara bertahap dan "
    "pasokan barang harian tidak lagi mengalami keterlambatan berarti di tingkat distributor. "
    "Selain operasi pasar, tim pengendali inflasi daerah melakukan pemantauan harga harian "
    "untuk memastikan tidak terjadi praktik penimbunan yang merugikan konsumen maupun petani. "
    "Masyarakat berharap langkah stabilisasi pangan ini terus dilanjutkan secara berkala."
)


def _sign_jwt(sub: uuid.UUID, email: str) -> str:
    payload = {
        "sub": str(sub),
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
    }
    return jwt.encode(payload, T23_JWT_SECRET, algorithm="HS256")


def _provision_user(db: Session, email: str) -> uuid.UUID:
    uid = uuid.uuid4()
    db.execute(
        text("INSERT INTO auth.users (id, email, email_confirmed_at) VALUES (:uid, :email, NOW())"),
        {"uid": uid, "email": email},
    )
    db.commit()
    return uid


@pytest.mark.parametrize(
    ("route", "expected_status", "expected_code"),
    [
        ("/homepage", 422, ErrorCode.NOT_AN_ARTICLE),
        ("/video", 422, ErrorCode.NOT_AN_ARTICLE),
        ("/too-short", 422, ErrorCode.CONTENT_TOO_SHORT),
        ("/english", 422, ErrorCode.NOT_INDONESIAN),
        ("/paywall", 422, ErrorCode.PAYWALLED),
        ("/js-shell", 422, ErrorCode.JS_REQUIRED),
        ("/status/404", 422, ErrorCode.SOURCE_NOT_FOUND),
        ("/status/403", 502, ErrorCode.SOURCE_BLOCKED),
        ("/antibot", 502, ErrorCode.SOURCE_BLOCKED),
        ("/binary/pdf", 422, ErrorCode.NOT_HTML),
        ("/redirect/to-loopback", 422, ErrorCode.PRIVATE_ADDRESS),
        ("/redirect/loop", 502, ErrorCode.SOURCE_UNREACHABLE),
    ],
)
def test_scraping_errors_return_rfc7807_and_never_charge_credit(
    pg_engine: Engine,
    pg_session: Session,
    mock_news_server: MockNewsServer,
    route: str,
    expected_status: int,
    expected_code: ErrorCode,
) -> None:
    """Every scraping/validation failure must return RFC 7807 and restore reserved credit."""
    uid = _provision_user(pg_session, f"err-{uuid.uuid4().hex[:8]}@kampus.ac.id")
    session_factory = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    app = create_app()
    app.state.allowed_test_origins = mock_news_server.allowed_origins

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    headers = {"Authorization": f"Bearer {_sign_jwt(uid, 'err@kampus.ac.id')}"}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", T23_JWT_SECRET),
        TestClient(app) as client,
    ):
        resp = client.post(
            "/v1/analyses",
            json={"url": f"{mock_news_server.base_url}{route}"},
            headers=headers,
        )
        assert resp.status_code == expected_status
        assert resp.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)
        body = resp.json()
        assert body["code"] == expected_code.value
        assert body["credit_charged"] is False

    pg_session.expire_all()
    user = pg_session.get(User, uid)
    assert user is not None
    assert user.credit_balance == 3
    assert user.credit_reserved == 0


def test_full_url_cache_text_history_and_idor_flow(
    pg_engine: Engine,
    pg_session: Session,
    mock_news_server: MockNewsServer,
) -> None:
    """Verify URL K1-K8, 24h same/cross cache, manual text, history pagination & anti-IDOR."""
    uid_a = _provision_user(pg_session, "user-a@kampus.ac.id")
    uid_b = _provision_user(pg_session, "user-b@kampus.ac.id")
    session_factory = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    app = create_app()
    app.state.allowed_test_origins = mock_news_server.allowed_origins

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    hdr_a = {"Authorization": f"Bearer {_sign_jwt(uid_a, 'user-a@kampus.ac.id')}"}
    hdr_b = {"Authorization": f"Bearer {_sign_jwt(uid_b, 'user-b@kampus.ac.id')}"}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", T23_JWT_SECRET),
        TestClient(app) as client,
    ):
        url_kompas = f"{mock_news_server.base_url}/valid/kompas"

        # 1. User A fresh URL analysis (3 -> 2 credits)
        r1 = client.post("/v1/analyses", json={"url": url_kompas}, headers=hdr_a)
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["cached"] is False
        assert r1.headers["X-Quota-Remaining"] == "2"
        assert all(len(s["text_snippet"]) <= 243 for s in d1["sentences"])

        # 2. User A same URL within 24h -> 0 credits charged (stays 2)
        r2 = client.post("/v1/analyses", json={"url": url_kompas}, headers=hdr_a)
        assert r2.status_code == 200
        assert r2.json()["cached"] is True
        assert r2.json()["id"] == d1["id"]
        assert r2.headers["X-Quota-Remaining"] == "2"

        # 3. User B same URL within 24h -> cross-account cache hit, 1 credit (3 -> 2)
        r3 = client.post("/v1/analyses", json={"url": url_kompas}, headers=hdr_b)
        assert r3.status_code == 200
        d3 = r3.json()
        assert d3["cached"] is True
        assert d3["id"] != d1["id"]
        assert r3.headers["X-Quota-Remaining"] == "2"

        # 4. User A manual text analysis (2 -> 1 credit)
        r_txt = client.post(
            "/v1/analyses/text",
            json={
                "title": "Operasi Pasar Murah Stabilkan Harga Beras",
                "content": INDONESIAN_NEWS_TEXT,
                "portal": "pasar-rakyat.id",
            },
            headers=hdr_a,
        )
        assert r_txt.status_code == 200
        assert r_txt.headers["X-Quota-Remaining"] == "1"

        # 5. Paginated history & search for User A
        r_hist_all = client.get("/v1/analyses?page=1&page_size=10", headers=hdr_a)
        assert r_hist_all.status_code == 200
        assert r_hist_all.json()["total_items"] == 2

        r_hist_q = client.get("/v1/analyses?q=pasar-rakyat", headers=hdr_a)
        assert r_hist_q.status_code == 200
        assert r_hist_q.json()["total_items"] == 1

        # 6. Detail retrieval: 0 credit for owner, 404 anti-IDOR for User B's record
        r_own = client.get(f"/v1/analyses/{d1['id']}", headers=hdr_a)
        assert r_own.status_code == 200
        assert r_own.json()["id"] == d1["id"]

        r_idor = client.get(f"/v1/analyses/{d3['id']}", headers=hdr_a)
        assert r_idor.status_code == 404
        assert r_idor.json()["code"] == ErrorCode.NOT_FOUND.value

    pg_session.expire_all()
    user_a = pg_session.get(User, uid_a)
    assert user_a is not None
    assert user_a.credit_balance == 1
    assert user_a.credit_reserved == 0
