#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
APP_ENV="${APP_ENV:-development}"
WEB_CONCURRENCY="${WEB_CONCURRENCY:-1}"
AUTO_INIT_DB="${AUTO_INIT_DB:-false}"

# Run database migrations if alembic is configured
if [[ -d alembic/versions ]] && ls alembic/versions/*.py 1> /dev/null 2>&1; then
  echo "Running database migrations..."
  alembic upgrade head || echo "Migration skipped (may already be applied)"
fi

if [[ "$AUTO_INIT_DB" == "true" ]]; then
  python init_db.py
fi

if [[ "$APP_ENV" == "development" ]]; then
  exec uvicorn app.main:app \
    --host "$HOST" \
    --port "$PORT" \
    --reload \
    --proxy-headers \
    --forwarded-allow-ips='*'
fi

exec uvicorn app.main:app \
  --host "$HOST" \
  --port "$PORT" \
  --workers "$WEB_CONCURRENCY" \
  --proxy-headers \
  --forwarded-allow-ips='*' \
  --limit-concurrency 256 \
  --timeout-graceful-shutdown 30
