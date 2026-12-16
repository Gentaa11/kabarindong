"""FastAPI application entrypoint with lifespan predictor loading, JSON logs & RFC 7807 (T06)."""

from __future__ import annotations

import logging
import os
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Literal, cast

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, log_http_request
from app.ml.loader import load_predictor
from app.ml.predictor import SentimentPredictor
from app.schemas.common import HealthResponse

logger = logging.getLogger("kabarindong.api")


def _parse_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
    origins = [item.strip().rstrip("/") for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:3000"]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize structured logging and load the configured SentimentPredictor at startup."""
    configure_logging(os.getenv("LOG_LEVEL", "INFO"))
    predictor = load_predictor()
    app.state.predictor = predictor
    app.state.started_at = time.monotonic()
    logger.info(
        "kabarindong_startup",
        extra={
            "model_version": predictor.model_version,
            "extra_fields": {"model_backend": predictor.model_backend},
        },
    )
    yield
    logger.info("kabarindong_shutdown")


def create_app() -> FastAPI:
    """Create and configure the Kabarindong FastAPI application."""
    app = FastAPI(
        title="Kabarindong Sentiment Analysis API",
        version="1.0.0",
        description=(
            "REST API Analisis Sentimen Berita Online Bahasa Indonesia "
            "(Tahap 0 — SVM-First, Web B2C & Partner API B2B)."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_parse_cors_origins(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-Id"],
        expose_headers=[
            "X-Request-Id",
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
            "X-Quota-Remaining",
            "Retry-After",
        ],
    )

    register_exception_handlers(app)

    @app.middleware("http")
    async def request_context_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        incoming_id = request.headers.get("X-Request-Id", "").strip()
        request_id = (
            incoming_id
            if incoming_id and len(incoming_id) <= 64
            else f"req_{uuid.uuid4().hex[:12]}"
        )
        request.state.request_id = request_id
        request.state.principal_type = "anon"
        request.state.error_code = None

        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = (time.perf_counter() - start) * 1000.0

        response.headers["X-Request-Id"] = request_id
        predictor: SentimentPredictor | None = getattr(request.app.state, "predictor", None)
        model_version = predictor.model_version if predictor else "unloaded"

        log_http_request(
            logger,
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            latency_ms=latency_ms,
            model_version=model_version,
            principal_type=str(getattr(request.state, "principal_type", "anon")),
            error_code=getattr(request.state, "error_code", None),
        )
        return response

    @app.get("/", tags=["Health"])
    def root() -> dict[str, str]:
        """Return basic API metadata and documentation paths."""
        return {
            "service": "kabarindong-api",
            "version": "1.0.0",
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/v1/health",
        }

    @app.get("/v1/health", response_model=HealthResponse, tags=["Health"])
    def health(request: Request) -> HealthResponse:
        """Return service status, active predictor metadata, and uptime."""
        predictor: SentimentPredictor | None = getattr(request.app.state, "predictor", None)
        started_at: float = getattr(request.app.state, "started_at", time.monotonic())
        uptime_seconds = max(0, int(time.monotonic() - started_at))

        backend_name = cast(
            Literal["dummy", "svm", "indobert"],
            predictor.model_backend if predictor else "dummy",
        )
        model_version = predictor.model_version if predictor else "unloaded"

        # DB session probe will be wired in T07/T20; Stage 0 T06 reports 'disconnected' until wired
        db_status: Literal["connected", "disconnected"] = "disconnected"

        return HealthResponse(
            status="ok" if predictor is not None else "degraded",
            database=db_status,
            model_backend=backend_name,
            model_version=model_version,
            uptime_seconds=uptime_seconds,
        )

    return app


app = create_app()
