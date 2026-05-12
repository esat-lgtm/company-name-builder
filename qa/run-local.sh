#!/usr/bin/env bash
# Run the Playwright QA suite against the dev compose (localhost).
#
# Assumes the operator has already run:
#   docker compose up -d        # from the repo root
#   cd qa && npm install && npx playwright install --with-deps chromium
#
# Required: QA_ADMIN_PASSWORD env var (the password whose hash is in
# the dev .env's ADMIN_PASSWORD_HASH). Public/API tests run without it,
# but admin / status-flip tests will skip.
#
# Usage:
#   QA_ADMIN_PASSWORD='your-dev-pw' ./run-local.sh

set -euo pipefail

if [[ -z "${QA_ADMIN_PASSWORD:-}" ]]; then
    echo "WARNING: QA_ADMIN_PASSWORD not set." >&2
    echo "         Public + API tests will run; admin / status-flip tests will skip." >&2
    echo "         Set it to run the full suite:" >&2
    echo "             QA_ADMIN_PASSWORD='your-dev-pw' ./run-local.sh" >&2
    echo >&2
fi

# Locked-in localhost values match the dev docker-compose.yml.
exec npx playwright test \
    --reporter=list,html
