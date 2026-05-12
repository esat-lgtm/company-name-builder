#!/usr/bin/env sh
# Backend startup wrapper.
#
# `set -e` makes the script abort on the first failed command. Combined with
# `exec` for uvicorn, this gives Docker a clean exit code if Alembic fails:
# the container exits non-zero instead of silently falling through to a
# broken app instance.
#
# Seed errors are tolerated (the seed script itself returns 0 on per-row
# failures) so the API still starts even if a single seed row is bad.
set -e

echo "[start] running alembic migrations…"
alembic upgrade head
echo "[start] alembic OK"

echo "[start] running seed (idempotent)…"
python -m seed.seed_packages
echo "[start] seed OK"

echo "[start] starting uvicorn on :8000"
# `exec` replaces the shell with uvicorn so SIGTERM from `docker stop` is
# delivered to uvicorn directly (graceful shutdown).
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --proxy-headers \
  --forwarded-allow-ips='*' \
  "$@"
