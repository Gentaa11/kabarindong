# backend/Dockerfile — Produksi Kabarindong (Non-Root UID 1000, kompatibel Render Free & HF Spaces)
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MODEL_BACKEND=dummy \
    MODEL_SOURCE=local \
    MODEL_LOCAL_DIR=/app/artifacts/svm \
    PORT=7860 \
    UVICORN_WORKERS=1

# Non-root UID 1000 (wajib di Hugging Face Spaces & praktik keamanan container standar)
RUN useradd -m -u 1000 appuser
WORKDIR /app

# Dependensi sistem minimal untuk lxml / trafilatura / psycopg / healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    libxml2 \
    libxslt1.1 \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/requirements.txt

COPY --chown=appuser:appuser app /app/app
COPY --chown=appuser:appuser artifacts /app/artifacts
COPY --chown=appuser:appuser alembic /app/alembic
COPY --chown=appuser:appuser alembic.ini /app/alembic.ini

USER appuser
EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD sh -c "curl -sf http://localhost:${PORT:-7860}/v1/health || exit 1"

# Menggunakan ${PORT:-7860} agar otomatis cocok dengan Render ($PORT=10000) dan HF Spaces (7860).
# Default UVICORN_WORKERS=1 untuk hemat RAM di Render Free (512 MB); naikkan ke 2 di server >= 1 GB RAM.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860} --workers ${UVICORN_WORKERS:-1}"]
