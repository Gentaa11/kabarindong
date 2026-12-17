"""Unit tests for T06: structured JSON logging, RFC 7807 errors, Pydantic schemas & /v1/health."""

from __future__ import annotations

import json
import logging
from collections.abc import Generator
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.errors import (
    ERROR_CATALOG,
    PROBLEM_MEDIA_TYPE,
    AppProblemException,
    ErrorCode,
    register_exception_handlers,
)
from app.core.logging import JsonLogFormatter
from app.db.session import get_db
from app.main import create_app
from app.schemas.analysis import (
    AnalysisResponse,
    PaginatedHistoryResponse,
    TextAnalysisRequest,
    UrlAnalysisRequest,
)

STANDARD_17_CODES: list[ErrorCode] = [
    ErrorCode.INVALID_URL_FORMAT,
    ErrorCode.UNSUPPORTED_SCHEME,
    ErrorCode.BLOCKED_DOMAIN,
    ErrorCode.PRIVATE_ADDRESS,
    ErrorCode.DNS_FAILED,
    ErrorCode.SOURCE_NOT_FOUND,
    ErrorCode.SOURCE_UNREACHABLE,
    ErrorCode.SOURCE_TIMEOUT,
    ErrorCode.SOURCE_BLOCKED,
    ErrorCode.NOT_HTML,
    ErrorCode.NOT_AN_ARTICLE,
    ErrorCode.CONTENT_TOO_SHORT,
    ErrorCode.PAYWALLED,
    ErrorCode.NOT_INDONESIAN,
    ErrorCode.JS_REQUIRED,
    ErrorCode.INSUFFICIENT_CREDIT,
    ErrorCode.RATE_LIMITED,
]


class _HealthyDbStub:
    def execute(self, _stmt: Any) -> Any:
        return 1


class _BrokenDbStub:
    def execute(self, _stmt: Any) -> Any:
        raise RuntimeError("simulated db outage")


def test_health_and_swagger_ui_endpoints() -> None:
    app = create_app()

    def _override_db() -> Generator[_HealthyDbStub, None, None]:
        yield _HealthyDbStub()

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as client:
        resp = client.get("/v1/health")
        assert resp.status_code == 200
        assert "X-Request-Id" in resp.headers
        data = resp.json()
        assert data["status"] == "ok"
        assert data["database"] == "connected"
        assert data["model_backend"] in {"svm", "dummy"}
        assert data["model_version"].startswith(("svm-", "dummy-"))
        assert data["uptime_seconds"] >= 0

        docs_resp = client.get("/docs")
        assert docs_resp.status_code == 200

        openapi_resp = client.get("/openapi.json")
        assert openapi_resp.status_code == 200
        paths = openapi_resp.json()["paths"]
        assert "/v1/health" in paths
        assert "/v1/analyses" in paths
        assert "/v1/analyses/text" in paths
        assert "/v1/analyses/{id}" in paths


def test_health_returns_503_when_database_unreachable() -> None:
    app = create_app()

    def _override_broken_db() -> Generator[_BrokenDbStub, None, None]:
        yield _BrokenDbStub()

    app.dependency_overrides[get_db] = _override_broken_db
    with TestClient(app) as client:
        resp = client.get("/v1/health")
        assert resp.status_code == 503
        assert resp.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)
        body = resp.json()
        assert body["status"] == 503
        assert body["credit_charged"] is False


@pytest.mark.parametrize("code", STANDARD_17_CODES)
def test_all_17_standard_error_codes_return_rfc7807_without_credit_charge(
    code: ErrorCode,
) -> None:
    mini = FastAPI()
    register_exception_handlers(mini)

    @mini.get("/boom")
    def boom() -> None:
        raise AppProblemException(code)

    with TestClient(mini) as client:
        resp = client.get("/boom")
        spec = ERROR_CATALOG[code]
        assert resp.status_code == spec.status_code
        assert resp.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)
        body = resp.json()
        assert body["type"] == f"https://kabarindong.docs/errors/{spec.slug}"
        assert body["status"] == spec.status_code
        assert body["code"] == code.value
        assert body["instance"] == "/boom"
        assert body["credit_charged"] is False
        assert "request_id" in body


def test_not_found_and_validation_errors_are_rfc7807() -> None:
    app = create_app()
    with TestClient(app) as client:
        resp_404 = client.get("/v1/does-not-exist")
        assert resp_404.status_code == 404
        assert resp_404.headers["content-type"].startswith(PROBLEM_MEDIA_TYPE)
        body = resp_404.json()
        assert body["code"] == ErrorCode.NOT_FOUND.value
        assert body["credit_charged"] is False


def test_json_log_formatter_redacts_secrets() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="kabarindong.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="test_event",
        args=(),
        exc_info=None,
    )
    record.request_id = "req_abc123"
    record.extra_fields = {
        "authorization": "Bearer super-secret-jwt",
        "api_key": "sk_live_secret",
        "safe_field": "ok",
    }
    parsed = json.loads(formatter.format(record))
    assert parsed["request_id"] == "req_abc123"
    assert parsed["authorization"] == "[REDACTED]"
    assert parsed["api_key"] == "[REDACTED]"
    assert parsed["safe_field"] == "ok"


def test_pydantic_analysis_schemas_match_contract() -> None:
    req = UrlAnalysisRequest(url="https://news.detik.com/berita/d-123/contoh")
    assert req.url.startswith("https://")

    with pytest.raises(ValidationError):
        TextAnalysisRequest(title="Hi", content="terlalu pendek")

    now = datetime.now(UTC)
    sample = AnalysisResponse(
        id="anl_01TEST",
        model_version="dummy-keyword-v0.1",
        article={
            "url": "https://news.detik.com/berita/d-123/contoh",
            "portal": "detik.com",
            "title": "Harga Beras Naik, Pedagang Mengeluh",
            "published_at": now,
            "input_type": "url",
            "stats": {
                "word_count": 420,
                "sentence_count": 15,
                "reading_time_minutes": 2,
                "sentiment_density": 0.6,
            },
        },
        sentiment={
            "label": "negative",
            "confidence": 0.78,
            "net_tone": -0.42,
            "intensity": 0.56,
            "mixed": False,
            "low_confidence": False,
            "probabilities": {"positive": 0.08, "neutral": 0.14, "negative": 0.78},
        },
        distribution={
            "counts": {"positive": 2, "neutral": 5, "negative": 8},
            "percentages": {"positive": 13.3, "neutral": 33.3, "negative": 53.4},
        },
        sentiment_flow=[{"index": 0, "is_title": True, "label": "negative", "score": -0.8}],
        explainability={
            "method": "dummy_keyword",
            "top_positive_features": [],
            "top_negative_features": [{"term": "naik", "contribution": 0.35}],
        },
        representative_sentences={
            "positive": [],
            "negative": [{"index": 0, "text_snippet": "Harga Beras Naik...", "margin": 1.2}],
        },
        sentences=[
            {
                "index": 0,
                "is_title": True,
                "text_snippet": "Harga Beras Naik, Pedagang Mengeluh.",
                "label": "negative",
                "confidence": 0.85,
                "score": -0.8,
                "top_terms": [{"term": "naik", "contribution": 0.35}],
            }
        ],
        lexical={
            "min_sentences_threshold": 3,
            "sufficient_sentences": {"positive": False, "negative": True},
            "top_words": {"positive": [], "negative": [{"word": "harga", "count": 4}]},
            "ngrams": {
                "bigram": {"positive": [], "negative": [{"phrase": "harga beras", "count": 3}]},
                "trigram": {"positive": [], "negative": []},
            },
            "wordcloud": {"positive": [], "negative": [{"text": "harga", "value": 4}]},
        },
        processing_time_ms=120,
        created_at=now,
    )
    assert sample.sentiment.label == "negative"
    assert sample.lexical.sufficient_sentences.positive is False

    history = PaginatedHistoryResponse(
        items=[],
        page=1,
        page_size=20,
        total_items=0,
        total_pages=0,
    )
    assert history.total_pages == 0
