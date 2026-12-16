"""Health check endpoint `GET /v1/health` probing PostgreSQL and ML predictor (T20)."""

from __future__ import annotations

import logging
import time
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.errors import AppProblemException, ErrorCode
from app.db.session import get_db
from app.ml.predictor import SentimentPredictor
from app.schemas.common import HealthResponse

logger = logging.getLogger("kabarindong.health")

router = APIRouter(prefix="/v1", tags=["Health"])


@router.get("/health", response_model=HealthResponse, operation_id="getHealth")
def get_health(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> HealthResponse:
    """Verify PostgreSQL connectivity (`SELECT 1`) and loaded SentimentPredictor status."""
    predictor: SentimentPredictor | None = getattr(request.app.state, "predictor", None)
    started_at: float = getattr(request.app.state, "started_at", time.monotonic())
    uptime_seconds = max(0, int(time.monotonic() - started_at))

    db_connected = False
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception:
        logger.warning("health_db_probe_failed", exc_info=True)

    if not db_connected or predictor is None:
        reasons: list[str] = []
        if not db_connected:
            reasons.append("koneksi database tidak tersedia")
        if predictor is None:
            reasons.append("model ML belum dimuat")
        raise AppProblemException(
            ErrorCode.INTERNAL_ERROR,
            status_code=503,
            title="Layanan sementara tidak tersedia",
            detail=f"Pemeriksaan kesehatan gagal: {', '.join(reasons)}.",
            credit_charged=False,
        )

    backend_name = cast(
        Literal["dummy", "svm", "indobert"],
        predictor.model_backend,
    )
    return HealthResponse(
        status="ok",
        database="connected",
        model_backend=backend_name,
        model_version=predictor.model_version,
        uptime_seconds=uptime_seconds,
    )
