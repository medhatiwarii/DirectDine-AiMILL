#!/usr/bin/env sh
set -eu

echo "Running Alembic database migrations..."
alembic upgrade head

echo "Starting DirectDine FastAPI server..."
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --proxy-headers \
  --forwarded-allow-ips="*"
