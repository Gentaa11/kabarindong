"""Shared pytest fixtures: offline mock HTTP news server and safe PostgreSQL test session (T16)."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Generator
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.db.seed import seed_plans

BACKEND_DIR = Path(__file__).resolve().parents[1]
FIXTURES_HTML_DIR = Path(__file__).resolve().parent / "fixtures" / "html"

ALLOWED_TEST_DB_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})

_FIXTURE_ROUTES: dict[str, str] = {
    "/valid/detik": "valid_detik.html",
    "/valid/kompas": "valid_kompas.html",
    "/valid/antara": "valid_antara.html",
    "/homepage": "homepage_index.html",
    "/video": "video_page.html",
    "/too-short": "too_short.html",
    "/english": "english_news.html",
    "/paywall": "paywall_page.html",
    "/js-shell": "js_shell.html",
}

_SUPABASE_TEST_BOOTSTRAP_SQL = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
        CREATE ROLE anon NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
        CREATE ROLE authenticated NOLOGIN;
    END IF;
END $$;

CREATE SCHEMA IF NOT EXISTS auth;
CREATE TABLE IF NOT EXISTS auth.users (
    id                 UUID PRIMARY KEY,
    email              TEXT NOT NULL,
    email_confirmed_at TIMESTAMPTZ NULL,
    raw_app_meta_data  JSONB NOT NULL DEFAULT '{}'::jsonb,
    raw_user_meta_data JSONB NOT NULL DEFAULT '{}'::jsonb
);
"""


@dataclass(frozen=True)
class MockNewsServer:
    """Local deterministic HTTP server serving offline HTML fixtures and edge-case responses."""

    host: str
    port: int

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def allowed_origins(self) -> frozenset[tuple[str, int]]:
        return frozenset({(self.host, self.port)})


@pytest.fixture(scope="session")
def mock_news_server() -> Generator[MockNewsServer, None, None]:
    """Spin up a local HTTP server for offline scraping & SSRF security tests."""
    fixture_bytes = {
        route: (FIXTURES_HTML_DIR / fname).read_bytes()
        for route, fname in _FIXTURE_ROUTES.items()
    }

    class _MockNewsHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

        def do_GET(self) -> None:
            path = urlsplit(self.path).path

            if path in fixture_bytes:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(fixture_bytes[path])
                return

            if path == "/redirect/ok":
                self.send_response(302)
                self.send_header("Location", "/valid/detik")
                self.end_headers()
                return

            if path == "/redirect/to-loopback":
                # Redirects to an un-whitelisted loopback port to verify L5 SSRF guard on redirects
                self.send_response(302)
                self.send_header("Location", "http://127.0.0.1:80/admin")
                self.end_headers()
                return

            if path == "/redirect/to-metadata":
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
                self.end_headers()
                return

            if path == "/redirect/loop":
                self.send_response(302)
                self.send_header("Location", "/redirect/loop")
                self.end_headers()
                return

            if path == "/status/404":
                self.send_response(404)
                self.end_headers()
                return

            if path == "/status/403":
                self.send_response(403)
                self.end_headers()
                return

            if path == "/status/500":
                self.send_response(500)
                self.end_headers()
                return

            if path == "/antibot":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    b"<!DOCTYPE html><html><head><title>Just a moment...</title></head>"
                    b"<body><div class='cf-turnstile'>Checking your browser before accessing</div>"
                    b"</body></html>"
                )
                return

            if path == "/binary/pdf":
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.end_headers()
                self.wfile.write(b"%PDF-1.7\n%mock pdf content")
                return

            if path == "/oversize":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                # Stream > 5 MB in chunks (stops cleanly if client disconnects early)
                chunk = b"a" * (256 * 1024)
                try:
                    self.wfile.write(b"<!DOCTYPE html><html><body>")
                    for _ in range(24):
                        self.wfile.write(chunk)
                        self.wfile.flush()
                    self.wfile.write(b"</body></html>")
                except OSError:
                    return
                return

            if path == "/slow":
                time.sleep(1.2)
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(b"<html><body>slow response</body></html>")
                except OSError:
                    return
                return

            self.send_response(404)
            self.end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), _MockNewsHandler)
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield MockNewsServer(host="127.0.0.1", port=port)
    finally:
        server.shutdown()
        server.server_close()


def _resolve_safe_test_db_url() -> str | None:
    """Return local/CI PostgreSQL test URL and HARD-BLOCK any production/Supabase URL."""
    url = os.getenv("TEST_DATABASE_URL", "").strip()
    if not url:
        return None

    lowered = url.lower()
    if "supabase.co" in lowered or "pooler.supabase.com" in lowered:
        raise RuntimeError(
            "REFUSED: TEST_DATABASE_URL points to Supabase! Tests must only use local/CI Postgres."
        )

    parsed = urlsplit(url.replace("postgresql+psycopg://", "postgresql://"))
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_TEST_DB_HOSTS:
        raise RuntimeError(
            f"REFUSED: TEST_DATABASE_URL host '{host}' is not a local test host "
            f"({sorted(ALLOWED_TEST_DB_HOSTS)})."
        )
    return url


@pytest.fixture(scope="session")
def pg_engine() -> Generator[Engine, None, None]:
    """Provision local/CI PostgreSQL 15 schema via Alembic + Supabase auth.users stub."""
    test_db_url = _resolve_safe_test_db_url()
    if not test_db_url:
        pytest.skip("TEST_DATABASE_URL is not set; skipping PostgreSQL integration tests.")

    engine = create_engine(test_db_url, pool_pre_ping=True)
    with engine.begin() as conn:
        conn.execute(text(_SUPABASE_TEST_BOOTSTRAP_SQL))

    # Point Alembic migration env to the isolated test DB URL
    from app.core.config import settings

    prev_mig = settings.DATABASE_MIGRATION_URL
    prev_db = settings.DATABASE_URL
    settings.DATABASE_MIGRATION_URL = test_db_url
    settings.DATABASE_URL = test_db_url
    try:
        alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
        command.upgrade(alembic_cfg, "head")
    finally:
        settings.DATABASE_MIGRATION_URL = prev_mig
        settings.DATABASE_URL = prev_db

    SessionFactory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with SessionFactory() as db:
        seed_plans(db)

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def pg_session(pg_engine: Engine) -> Generator[Session, None, None]:
    """Yield an isolated PostgreSQL Session and clean transactional tables after each test."""
    SessionFactory = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    db = SessionFactory()
    try:
        yield db
    finally:
        db.rollback()
        db.execute(
            text(
                """
                TRUNCATE TABLE
                    public.usage_logs,
                    public.rate_limit_buckets,
                    public.jobs,
                    public.analysis_cache,
                    public.analyses,
                    public.audit_logs,
                    public.credit_transactions,
                    public.credit_reservations,
                    public.orders,
                    public.api_keys,
                    public.org_members,
                    public.organizations,
                    public.users,
                    auth.users
                RESTART IDENTITY CASCADE
                """
            )
        )
        db.commit()
        db.close()
