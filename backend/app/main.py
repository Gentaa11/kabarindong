"""Minimal FastAPI smoke-test app for Day 1 Render deployment verification."""

from fastapi import FastAPI

app = FastAPI(title="Kabarindong API (Smoke Test)")


@app.get("/")
def root() -> dict[str, str]:
    """Return basic service info at the root endpoint."""
    return {"service": "kabarindong-api", "docs": "/docs", "health": "/v1/health"}


@app.get("/v1/health")
def health() -> dict[str, str]:
    """Return health check status for Render smoke test."""
    return {"status": "ok", "stage": "smoke-test-hari-1", "platform": "render"}
