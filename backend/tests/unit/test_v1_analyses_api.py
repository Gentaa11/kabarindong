"""Unit, API & PostgreSQL 15 integration tests for T20 `/v1/analyses*` & `/v1/health`."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock, patch

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.analysis.pipeline import analyze_article
from app.api.deps import Principal, get_current_principal
from app.billing.credits import CreditReservationResult
from app.billing.rate_limit import RateLimitResult
from app.core.errors import ErrorCode
from app.db.models import Analysis, AnalysisCache, User
from app.db.session import get_db
from app.main import create_app
from app.ml.dummy_predictor import DummySentimentPredictor
from tests.conftest import MockNewsServer

TEST_JWT_SECRET = "t20-analyses-suite-hs256-secret-key-32-bytes"

VALID_INDONESIAN_ARTICLE = (
    "Pemerintah daerah bersama dinas ketahanan pangan resmi menyalurkan bantuan beras "
    "kepada ribuan keluarga penerima manfaat di sejumlah kecamatan pada Selasa pagi. "
    "Program bantuan pangan tersebut berjalan tertib dan transparan sehingga warga mengaku "
    "sangat terbantu untuk memenuhi kebutuhan pokok keluarga menjelang akhir bulan. "
    "Kepala dinas menyatakan bahwa stok beras di gudang logistik berada dalam kondisi aman "
    "dan harga bahan pokok di pasar tradisional mulai kembali stabil secara bertahap. "
    "Para pedagang pasar menyambut baik langkah operasi pasar tersebut karena daya beli "
    "masyarakat kembali pulih dan distribusi logistik tidak lagi mengalami hambatan berarti. "
    "Selain bantuan beras, pemerintah daerah juga menyiapkan pemantauan harga harian agar "
    "tidak terjadi lonjakan harga yang merugikan konsumen maupun petani lokal di sekitar kota. "
    "Warga berharap program serupa dapat dilanjutkan secara berkala demi menjaga stabilitas "
    "ekonomi rumah tangga di wilayah perkotaan maupun pedesaan sepanjang tahun ini."
)

VALID_ENGLISH_ARTICLE = (
    "The national economic council announced today that manufacturing output expanded rapidly "
    "across several metropolitan regions during the third quarter of the fiscal year. "
    "Analysts reported that consumer confidence recovered steadily as inflation cooled down "
    "and supply chain bottlenecks eased in major maritime ports throughout the country. "
    "Small business owners noted that borrowing conditions improved slightly compared with "
    "the previous semester, encouraging new investment in clean energy infrastructure and "
    "regional transportation networks. Government officials emphasized that long term fiscal "
    "stability remains a core priority while household purchasing power continues to grow "
    "across both urban centers and rural agricultural districts nationwide in upcoming months."
)


def _ok_rate_limit(limit: int = 10, remaining: int = 9) -> RateLimitResult:
    return RateLimitResult(
        allowed=True,
        limit=limit,
        remaining=remaining,
        reset_unix=int((datetime.now(UTC) + timedelta(minutes=1)).timestamp()),
        retry_after=60,
        estimated_count=1.0,
    )


def _make_principal(
    *,
    channel: str = "web",
    user_id: uuid.UUID | None = None,
    org_id: uuid.UUID | None = None,
    scopes: tuple[str, ...] = ("analyses:write", "analyses:read", "usage:read"),
) -> Principal:
    if channel == "api":
        return Principal(
            channel="api",
            user_id=None,
            org_id=org_id or uuid.uuid4(),
            api_key_id=uuid.uuid4(),
            role="partner",
            email=None,
            scopes=scopes,
            rate_limit_per_min=30,
        )
    return Principal(
        channel="web",
        user_id=user_id or uuid.uuid4(),
        org_id=None,
        api_key_id=None,
        role="user",
        email="tester@kampus.ac.id",
        scopes=scopes,
        rate_limit_per_min=10,
    )


def _sign_jwt(sub: uuid.UUID, email: str) -> str:
    payload = {
        "sub": str(sub),
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
    }
    return jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")


class _MockScalarExecResult:
    def __init__(
        self,
        *,
        scalar_one_or_none: Any = None,
        scalar_one: Any = 0,
        items: list[Any] | None = None,
    ) -> None:
        self._scalar_one_or_none = scalar_one_or_none
        self._scalar_one = scalar_one
        self._items = items or []

    def scalar_one_or_none(self) -> Any:
        return self._scalar_one_or_none

    def scalar_one(self) -> Any:
        return self._scalar_one

    def scalars(self) -> _MockScalarExecResult:
        return self

    def all(self) -> list[Any]:
        return list(self._items)


class _FakeDb:
    """Minimal in-memory SQLAlchemy Session stub for isolated unit API tests."""

    def __init__(self, *, user_balance: int = 3) -> None:
        self.user_balance = user_balance
        self.added: list[Any] = []
        self.commits = 0
        self.rollbacks = 0
        self.exec_queue: list[_MockScalarExecResult] = []

    def get(self, model: type[Any], ident: Any) -> Any:
        if model is User:
            return User(
                id=ident,
                email="u@kampus.ac.id",
                role="user",
                credit_balance=self.user_balance,
            )
        return None

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    def execute(self, _stmt: Any, _params: Any = None) -> _MockScalarExecResult:
        if self.exec_queue:
            return self.exec_queue.pop(0)
        return _MockScalarExecResult()

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


def _build_unit_app(
    principal: Principal,
    db: _FakeDb,
    *,
    allowed_origins: frozenset[tuple[str, int]] = frozenset(),
) -> Any:
    app = create_app()
    app.state.allowed_test_origins = allowed_origins

    def _override_db() -> Generator[_FakeDb, None, None]:
        yield db

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_current_principal] = lambda: principal
    return app


def test_url_analysis_invalid_or_blocked_url_does_not_charge_credit() -> None:
    principal = _make_principal()
    db = _FakeDb()
    app = _build_unit_app(principal, db)

    with (
        patch("app.api.v1.analyses.check_and_increment_rate_limit", return_value=_ok_rate_limit()),
        patch("app.api.v1.analyses.reserve_credit") as mock_reserve,
        TestClient(app) as client,
    ):
        resp_blocked = client.post("/v1/analyses", json={"url": "https://facebook.com/post/123"})
        assert resp_blocked.status_code == 422
        assert resp_blocked.json()["code"] == ErrorCode.BLOCKED_DOMAIN.value
        assert resp_blocked.json()["credit_charged"] is False

        resp_invalid = client.post("/v1/analyses", json={"url": "ftp://news.detik.com/a"})
        assert resp_invalid.status_code == 422
        assert resp_invalid.json()["code"] == ErrorCode.UNSUPPORTED_SCHEME.value
        assert resp_invalid.json()["credit_charged"] is False

        mock_reserve.assert_not_called()


def test_url_analysis_scraping_error_releases_credit(mock_news_server: MockNewsServer) -> None:
    principal = _make_principal()
    db = _FakeDb()
    app = _build_unit_app(principal, db, allowed_origins=mock_news_server.allowed_origins)
    res_id = uuid.uuid4()

    with (
        patch("app.api.v1.analyses.check_and_increment_rate_limit", return_value=_ok_rate_limit()),
        patch(
            "app.api.v1.analyses.reserve_credit",
            return_value=CreditReservationResult(
                reservation_id=res_id,
                remaining_balance=2,
                expires_at=datetime.now(UTC) + timedelta(minutes=5),
            ),
        ) as mock_reserve,
        patch("app.api.v1.analyses.commit_credit") as mock_commit,
        patch("app.api.v1.analyses.release_credit", return_value=True) as mock_release,
        TestClient(app) as client,
    ):
        resp = client.post("/v1/analyses", json={"url": f"{mock_news_server.base_url}/status/403"})
        assert resp.status_code == 502
        body = resp.json()
        assert body["code"] == ErrorCode.SOURCE_BLOCKED.value
        assert body["credit_charged"] is False

        mock_reserve.assert_called_once()
        mock_release.assert_called_once_with(db, reservation_id=res_id)
        mock_commit.assert_not_called()


def test_url_analysis_success_returns_k1_to_k8_and_headers(
    mock_news_server: MockNewsServer,
) -> None:
    principal = _make_principal()
    db = _FakeDb(user_balance=2)
    app = _build_unit_app(principal, db, allowed_origins=mock_news_server.allowed_origins)
    res_id = uuid.uuid4()

    with (
        patch("app.api.v1.analyses.check_and_increment_rate_limit", return_value=_ok_rate_limit()),
        patch(
            "app.api.v1.analyses.reserve_credit",
            return_value=CreditReservationResult(
                reservation_id=res_id,
                remaining_balance=2,
                expires_at=datetime.now(UTC) + timedelta(minutes=5),
            ),
        ),
        patch("app.api.v1.analyses.commit_credit", return_value=True) as mock_commit,
        patch("app.api.v1.analyses._upsert_analysis_cache") as mock_cache_upsert,
        TestClient(app) as client,
    ):
        resp = client.post("/v1/analyses", json={"url": f"{mock_news_server.base_url}/valid/detik"})
        assert resp.status_code == 200
        assert resp.headers["X-RateLimit-Limit"] == "10"
        assert resp.headers["X-RateLimit-Remaining"] == "9"
        assert resp.headers["X-Quota-Remaining"] == "2"
        assert "X-Request-Id" in resp.headers

        data = resp.json()
        assert data["id"].startswith("anl_")
        assert data["cached"] is False
        assert data["article"]["input_type"] == "url"
        assert data["sentiment"]["label"] in {"positive", "neutral", "negative"}
        assert "distribution" in data
        assert "sentiment_flow" in data
        assert "explainability" in data
        assert "representative_sentences" in data
        assert "lexical" in data
        assert len(data["sentences"]) >= 1
        assert all(len(s["text_snippet"]) <= 243 for s in data["sentences"])

        mock_commit.assert_called_once()
        assert mock_cache_upsert.call_count >= 1


def test_url_analysis_same_account_cache_hit_uses_zero_credits() -> None:
    principal = _make_principal()
    db = _FakeDb(user_balance=3)
    app = _build_unit_app(principal, db)

    predictor = DummySentimentPredictor()
    stored_resp = analyze_article(
        title="Berita Cache Lokal",
        content=VALID_INDONESIAN_ARTICLE,
        predictor=predictor,
        input_type="url",
        url="https://news.detik.com/berita/d-123/cache",
        portal="detik.com",
    )
    fake_row = MagicMock(spec=Analysis)
    fake_row.result = stored_resp.model_dump(mode="json")

    with (
        patch("app.api.v1.analyses.check_and_increment_rate_limit", return_value=_ok_rate_limit()),
        patch("app.api.v1.analyses._find_same_account_cache", return_value=fake_row),
        patch("app.api.v1.analyses.reserve_credit") as mock_reserve,
        patch("app.api.v1.analyses.fetch_html") as mock_fetch,
        TestClient(app) as client,
    ):
        resp = client.post(
            "/v1/analyses", json={"url": "https://news.detik.com/berita/d-123/cache"}
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == stored_resp.id
        assert body["cached"] is True
        assert resp.headers["X-Quota-Remaining"] == "3"
        mock_reserve.assert_not_called()
        mock_fetch.assert_not_called()


def test_url_analysis_cross_account_cache_hit_charges_one_credit_without_scraping() -> None:
    principal = _make_principal()
    db = _FakeDb(user_balance=2)
    app = _build_unit_app(principal, db)

    predictor = DummySentimentPredictor()
    snapshot_resp = analyze_article(
        title="Berita Lintas Akun",
        content=VALID_INDONESIAN_ARTICLE,
        predictor=predictor,
        input_type="url",
        url="https://news.detik.com/berita/d-999/lintas",
        portal="detik.com",
    )
    fake_cache = MagicMock(spec=AnalysisCache)
    fake_cache.url_hash = "a" * 64
    fake_cache.canonical_url = "https://news.detik.com/berita/d-999/lintas"
    fake_cache.result_snapshot = snapshot_resp.model_dump(mode="json")
    res_id = uuid.uuid4()

    with (
        patch("app.api.v1.analyses.check_and_increment_rate_limit", return_value=_ok_rate_limit()),
        patch("app.api.v1.analyses._find_same_account_cache", return_value=None),
        patch("app.api.v1.analyses._find_cross_account_cache", return_value=fake_cache),
        patch(
            "app.api.v1.analyses.reserve_credit",
            return_value=CreditReservationResult(
                reservation_id=res_id,
                remaining_balance=2,
                expires_at=datetime.now(UTC) + timedelta(minutes=5),
            ),
        ) as mock_reserve,
        patch("app.api.v1.analyses.commit_credit", return_value=True) as mock_commit,
        patch("app.api.v1.analyses.fetch_html") as mock_fetch,
        TestClient(app) as client,
    ):
        resp = client.post(
            "/v1/analyses", json={"url": "https://news.detik.com/berita/d-999/lintas"}
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["cached"] is True
        assert body["id"] != snapshot_resp.id
        mock_reserve.assert_called_once()
        mock_commit.assert_called_once()
        mock_fetch.assert_not_called()


def test_text_analysis_validation_and_success_for_web_and_api() -> None:
    web_principal = _make_principal(channel="web")
    db = _FakeDb(user_balance=2)
    app = _build_unit_app(web_principal, db)
    res_id = uuid.uuid4()

    with (
        patch("app.api.v1.analyses.check_and_increment_rate_limit", return_value=_ok_rate_limit()),
        patch(
            "app.api.v1.analyses.reserve_credit",
            return_value=CreditReservationResult(
                reservation_id=res_id,
                remaining_balance=2,
                expires_at=datetime.now(UTC) + timedelta(minutes=5),
            ),
        ) as mock_reserve,
        patch("app.api.v1.analyses.commit_credit", return_value=True) as mock_commit,
        TestClient(app) as client,
    ):
        # 1. Too short (< 100 words, > 100 chars) -> 422 CONTENT_TOO_SHORT
        short_content = (
            "Pemerintah mengumumkan kebijakan baru untuk sektor pendidikan nasional. " * 3
        )
        r_short = client.post(
            "/v1/analyses/text",
            json={"title": "Judul Berita Pendek", "content": short_content},
        )
        assert r_short.status_code == 422
        assert r_short.json()["code"] == ErrorCode.CONTENT_TOO_SHORT.value
        assert r_short.json()["credit_charged"] is False
        mock_reserve.assert_not_called()

        # 2. English text -> 422 NOT_INDONESIAN
        r_en = client.post(
            "/v1/analyses/text",
            json={"title": "Economic Outlook Report", "content": VALID_ENGLISH_ARTICLE},
        )
        assert r_en.status_code == 422
        assert r_en.json()["code"] == ErrorCode.NOT_INDONESIAN.value
        assert r_en.json()["credit_charged"] is False
        mock_reserve.assert_not_called()

        # 3. Valid Indonesian text -> 200 OK
        r_ok = client.post(
            "/v1/analyses/text",
            json={
                "title": "Pemerintah Salurkan Bantuan Pangan ke Warga",
                "content": VALID_INDONESIAN_ARTICLE,
                "portal": "antara.com",
            },
        )
        assert r_ok.status_code == 200
        body = r_ok.json()
        assert body["article"]["input_type"] == "text"
        assert body["article"]["portal"] == "antara.com"
        assert r_ok.headers["X-Quota-Remaining"] == "2"
        mock_reserve.assert_called_once()
        mock_commit.assert_called_once()

    # 4. Partner API channel consumes org API quota
    api_principal = _make_principal(channel="api")
    api_app = _build_unit_app(api_principal, db)
    with (
        patch(
            "app.api.v1.analyses.check_and_increment_rate_limit",
            return_value=_ok_rate_limit(30, 29),
        ),
        patch("app.api.v1.analyses.consume_api_quota", return_value=99) as mock_consume,
        TestClient(api_app) as client,
    ):
        r_api = client.post(
            "/v1/analyses/text",
            json={
                "title": "Bantuan Pangan Berhasil Disalurkan",
                "content": VALID_INDONESIAN_ARTICLE,
            },
        )
        assert r_api.status_code == 200
        assert r_api.headers["X-Quota-Remaining"] == "99"
        mock_consume.assert_called_once()


def test_list_history_detail_and_scope_enforcement() -> None:
    # Missing analyses:write scope -> 403 FORBIDDEN
    read_only_principal = _make_principal(channel="api", scopes=("analyses:read",))
    db = _FakeDb()
    app = _build_unit_app(read_only_principal, db)

    predictor = DummySentimentPredictor()
    sample = analyze_article(
        title="Contoh Riwayat",
        content=VALID_INDONESIAN_ARTICLE,
        predictor=predictor,
        input_type="text",
        portal="kompas.com",
    )
    row = Analysis(
        id=sample.id,
        org_id=read_only_principal.org_id,
        channel="api",
        input_type="text",
        portal="kompas.com",
        title=sample.article.title,
        label=sample.sentiment.label,
        confidence=sample.sentiment.confidence,
        net_tone=sample.sentiment.net_tone,
        intensity=sample.sentiment.intensity,
        is_mixed=sample.sentiment.mixed,
        low_confidence=sample.sentiment.low_confidence,
        result=sample.model_dump(mode="json"),
        schema_version="1.0",
        model_version=sample.model_version,
        processing_ms=sample.processing_time_ms,
        created_at=sample.created_at,
    )

    with (
        patch(
            "app.api.v1.analyses.check_and_increment_rate_limit",
            return_value=_ok_rate_limit(30, 29),
        ),
        TestClient(app) as client,
    ):
        r_denied = client.post("/v1/analyses", json={"url": "https://kompas.com/berita/1"})
        assert r_denied.status_code == 403
        assert r_denied.json()["code"] == ErrorCode.FORBIDDEN.value

        # List history returns 1 item
        db.exec_queue = [
            _MockScalarExecResult(scalar_one=1),
            _MockScalarExecResult(items=[row]),
        ]
        r_list = client.get("/v1/analyses?page=1&page_size=10&q=kompas")
        assert r_list.status_code == 200
        list_body = r_list.json()
        assert list_body["total_items"] == 1
        assert list_body["total_pages"] == 1
        assert list_body["items"][0]["id"] == sample.id

        # Detail found (owner)
        db.exec_queue = [_MockScalarExecResult(scalar_one_or_none=row)]
        r_det = client.get(f"/v1/analyses/{sample.id}")
        assert r_det.status_code == 200
        assert r_det.json()["id"] == sample.id

        # Detail missing / non-owner -> 404 anti-IDOR
        db.exec_queue = [_MockScalarExecResult(scalar_one_or_none=None)]
        r_missing = client.get("/v1/analyses/anl_OTHER_USER")
        assert r_missing.status_code == 404
        assert r_missing.json()["code"] == ErrorCode.NOT_FOUND.value


def test_postgres_full_analyses_cache_history_and_idor_flow(
    pg_session: Session,
    mock_news_server: MockNewsServer,
) -> None:
    """End-to-end PostgreSQL 15 integration test (runs in CI & when TEST_DATABASE_URL is set)."""
    uid_a = uuid.uuid4()
    uid_b = uuid.uuid4()
    for uid, email in ((uid_a, "alice@kampus.ac.id"), (uid_b, "bob@kampus.ac.id")):
        pg_session.execute(
            text(
                """
                INSERT INTO auth.users (id, email, email_confirmed_at)
                VALUES (:uid, :email, NOW())
                """
            ),
            {"uid": uid, "email": email},
        )
    pg_session.commit()

    app = create_app()
    app.state.allowed_test_origins = mock_news_server.allowed_origins

    def _override_db() -> Generator[Session, None, None]:
        yield pg_session

    app.dependency_overrides[get_db] = _override_db

    jwt_a = _sign_jwt(uid_a, "alice@kampus.ac.id")
    jwt_b = _sign_jwt(uid_b, "bob@kampus.ac.id")
    hdr_a = {"Authorization": f"Bearer {jwt_a}"}
    hdr_b = {"Authorization": f"Bearer {jwt_b}"}

    with (
        patch("app.core.security.settings.SUPABASE_JWT_SECRET", TEST_JWT_SECRET),
        TestClient(app) as client,
    ):
        # 0. Real Postgres health probe
        r_health = client.get("/v1/health")
        assert r_health.status_code == 200
        assert r_health.json()["database"] == "connected"

        # 1. User A URL analysis -> 200, cached=False, balance 3 -> 2
        url_detik = f"{mock_news_server.base_url}/valid/detik"
        r1 = client.post("/v1/analyses", json={"url": url_detik}, headers=hdr_a)
        assert r1.status_code == 200
        b1 = r1.json()
        assert b1["cached"] is False
        assert r1.headers["X-Quota-Remaining"] == "2"

        # 2. User A same URL within 24h -> cached=True, 0 credit deducted (still 2)
        r2 = client.post("/v1/analyses", json={"url": url_detik}, headers=hdr_a)
        assert r2.status_code == 200
        assert r2.json()["cached"] is True
        assert r2.json()["id"] == b1["id"]
        assert r2.headers["X-Quota-Remaining"] == "2"

        # 3. User B same URL within 24h -> cross-account cache hit, 1 credit deducted (3 -> 2)
        r3 = client.post("/v1/analyses", json={"url": url_detik}, headers=hdr_b)
        assert r3.status_code == 200
        b3 = r3.json()
        assert b3["cached"] is True
        assert b3["id"] != b1["id"]
        assert r3.headers["X-Quota-Remaining"] == "2"

        # 4. User A failed scrape (/status/403) -> 502 SOURCE_BLOCKED, balance stays 2
        r_err = client.post(
            "/v1/analyses",
            json={"url": f"{mock_news_server.base_url}/status/403"},
            headers=hdr_a,
        )
        assert r_err.status_code == 502
        assert r_err.json()["code"] == ErrorCode.SOURCE_BLOCKED.value
        assert r_err.json()["credit_charged"] is False

        pg_session.expire_all()
        alice = pg_session.get(User, uid_a)
        assert alice is not None
        assert alice.credit_balance == 2
        assert alice.credit_reserved == 0

        # 5. User A manual text analysis -> 200, balance 2 -> 1
        r_txt = client.post(
            "/v1/analyses/text",
            json={
                "title": "Bantuan Pangan Tersalurkan ke Warga",
                "content": VALID_INDONESIAN_ARTICLE,
                "portal": "manual.id",
            },
            headers=hdr_a,
        )
        assert r_txt.status_code == 200
        assert r_txt.headers["X-Quota-Remaining"] == "1"

        # 6. History pagination & search
        r_hist = client.get("/v1/analyses?page=1&page_size=10&q=manual", headers=hdr_a)
        assert r_hist.status_code == 200
        assert r_hist.json()["total_items"] == 1

        # 7. Detail owner (0 credit) vs anti-IDOR (404)
        r_own = client.get(f"/v1/analyses/{b1['id']}", headers=hdr_a)
        assert r_own.status_code == 200
        assert r_own.json()["id"] == b1["id"]

        r_idor = client.get(f"/v1/analyses/{b3['id']}", headers=hdr_a)
        assert r_idor.status_code == 404
        assert r_idor.json()["code"] == ErrorCode.NOT_FOUND.value
