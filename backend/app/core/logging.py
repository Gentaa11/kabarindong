"""Structured JSON logging with sensitive-field redaction (TRD §11.4, T06)."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

SENSITIVE_KEYS: frozenset[str] = frozenset(
    {
        "authorization",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "x_api_key",
        "raw_key",
        "password",
        "secret",
        "jwt",
        "article_text",
        "full_text",
        "content",
    }
)

STANDARD_LOG_FIELDS: tuple[str, ...] = (
    "request_id",
    "method",
    "path",
    "status_code",
    "latency_ms",
    "error_code",
    "model_version",
    "principal_type",
)


def redact_value(key: str, value: Any) -> Any:
    """Redact sensitive values so tokens, passwords, and full news text never appear in logs."""
    key_norm = key.lower().replace("-", "_")
    if key_norm in SENSITIVE_KEYS or any(
        marker in key_norm for marker in ("secret", "password", "token", "api_key")
    ):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): redact_value(str(k), v) for k, v in value.items()}
    return value


class JsonLogFormatter(logging.Formatter):
    """Formats every log record as a single-line JSON object to stdout."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for field in STANDARD_LOG_FIELDS:
            val = getattr(record, field, None)
            if val is not None:
                payload[field] = redact_value(field, val)

        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            for k, v in extra_fields.items():
                payload[str(k)] = redact_value(str(k), v)

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logger with structured JSON output on stdout."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(numeric_level)

    # Silence duplicate default uvicorn access logs (our middleware logs each request in JSON)
    logging.getLogger("uvicorn.access").disabled = True


def log_http_request(
    logger: logging.Logger,
    *,
    request_id: str,
    method: str,
    path: str,
    status_code: int,
    latency_ms: float,
    model_version: str,
    principal_type: str = "anon",
    error_code: str | None = None,
) -> None:
    """Emit one structured JSON request summary log entry."""
    level = logging.ERROR if status_code >= 500 else logging.INFO
    logger.log(
        level,
        "http_request",
        extra={
            "request_id": request_id,
            "method": method,
            "path": path,
            "status_code": status_code,
            "latency_ms": round(latency_ms, 2),
            "error_code": error_code,
            "model_version": model_version,
            "principal_type": principal_type,
        },
    )
