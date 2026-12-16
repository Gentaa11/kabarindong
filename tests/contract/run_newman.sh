#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
COLLECTION_PATH="${ROOT_DIR}/docs/postman/kabarindong.postman_collection.json"

export APP_ENV="${APP_ENV:-test}"
export MODEL_BACKEND="${MODEL_BACKEND:-dummy}"
export INTERNAL_CRON_SECRET="${INTERNAL_CRON_SECRET:-newman-ci-cron-secret}"
export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://postgres:testpassword@127.0.0.1:5432/kabarindong_test}"

echo "==> Seeding local/CI PostgreSQL 15 Newman fixtures..."
SEED_OUTPUT="$(cd "${BACKEND_DIR}" && uv run python "${ROOT_DIR}/tests/contract/seed_newman_fixture.py")"
NEWMAN_API_KEY="$(echo "${SEED_OUTPUT}" | grep '^NEWMAN_API_KEY=' | cut -d'=' -f2-)"
NEWMAN_EMPTY_API_KEY="$(echo "${SEED_OUTPUT}" | grep '^NEWMAN_EMPTY_API_KEY=' | cut -d'=' -f2-)"

if [[ -z "${NEWMAN_API_KEY}" || -z "${NEWMAN_EMPTY_API_KEY}" ]]; then
  echo "ERROR: Failed to extract Newman API keys from seed script."
  exit 1
fi

echo "==> Starting ephemeral FastAPI Uvicorn server on 127.0.0.1:7860..."
(
  cd "${BACKEND_DIR}"
  exec uv run uvicorn app.main:app --host 127.0.0.1 --port 7860
) > /tmp/kabarindong-newman-uvicorn.log 2>&1 &
SERVER_PID=$!

cleanup() {
  if kill -0 "${SERVER_PID}" 2>/dev/null; then
    kill "${SERVER_PID}" || true
    wait "${SERVER_PID}" 2>/dev/null || true
  fi
}
trap cleanup EXIT

echo "==> Waiting for /v1/health..."
READY=0
for _ in $(seq 1 30); do
  if curl -sf "http://127.0.0.1:7860/v1/health" > /dev/null; then
    READY=1
    break
  fi
  sleep 1
done

if [[ "${READY}" -ne 1 ]]; then
  echo "ERROR: FastAPI server failed to become healthy within 30s."
  cat /tmp/kabarindong-newman-uvicorn.log || true
  exit 1
fi

echo "==> Running Newman contract test collection..."
npx --yes newman run "${COLLECTION_PATH}" \
  --env-var "baseUrl=http://127.0.0.1:7860" \
  --env-var "apiKey=${NEWMAN_API_KEY}" \
  --env-var "emptyQuotaApiKey=${NEWMAN_EMPTY_API_KEY}" \
  --env-var "cronSecret=${INTERNAL_CRON_SECRET}" \
  --bail
