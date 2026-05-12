#!/usr/bin/env bash
# Generate strong random secrets for a staging .env file.
#
# Prints values to stdout for the operator to manually copy.
# Writes nothing to disk — never touches `.env`.
#
# Usage:
#   bash scripts/generate-staging-secrets.sh
#   bash scripts/generate-staging-secrets.sh --with-admin-hash
#
# `--with-admin-hash` will additionally prompt for an admin password
# (twice) and print its bcrypt hash. Needs either:
#   - a backend container image built (`docker compose -f docker-compose.prod.yml build`)
#     and Docker available, OR
#   - python3 with `passlib` + `bcrypt` installed locally.

set -euo pipefail

PYTHON="${PYTHON:-python3}"

die() {
    echo "ERROR: $1" >&2
    exit 1
}

# Detect python3
if ! command -v "$PYTHON" >/dev/null 2>&1; then
    die "python3 not found. Install python3 (Ubuntu: apt install python3) and re-run."
fi

gen_token() {
    # $1 = byte count (token_urlsafe(N) returns ~ceil(4N/3) chars)
    "$PYTHON" -c "import secrets; print(secrets.token_urlsafe($1))"
}

SECRET_KEY=$(gen_token 48)
ADMIN_API_TOKEN=$(gen_token 32)
POSTGRES_PASSWORD=$(gen_token 24)

cat <<EOF

================================================================
  COPY THE BLOCK BELOW into your .env file on the staging host.
  Do NOT commit .env. Re-run this script to rotate.
================================================================

# --- Generated $(date -u +%Y-%m-%dT%H:%M:%SZ) ---
SECRET_KEY=${SECRET_KEY}
ADMIN_API_TOKEN=${ADMIN_API_TOKEN}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}

EOF

# Optional admin-hash generation
if [[ "${1:-}" == "--with-admin-hash" ]]; then
    echo "----------------------------------------------------------------"
    echo "  ADMIN_PASSWORD_HASH (bcrypt) — will prompt twice"
    echo "----------------------------------------------------------------"

    if command -v docker >/dev/null 2>&1 && [[ -f docker-compose.prod.yml ]]; then
        echo "Using built backend image…"
        docker compose -f docker-compose.prod.yml run --rm backend \
            python -m app.scripts.hash_password \
            || die "Hash generation failed. Has the backend image been built yet? Run 'docker compose -f docker-compose.prod.yml build' first."
    elif "$PYTHON" -c "from passlib.context import CryptContext" 2>/dev/null; then
        echo "Using local python passlib…"
        "$PYTHON" - <<'PYEOF'
import getpass
from passlib.context import CryptContext
ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
pw = getpass.getpass("Password: ")
confirm = getpass.getpass("Confirm:  ")
if pw != confirm:
    raise SystemExit("Passwords do not match")
if len(pw) < 12:
    print("WARNING: password shorter than 12 characters")
print()
print(f"ADMIN_PASSWORD_HASH={ctx.hash(pw)}")
PYEOF
    else
        die "Neither Docker nor local passlib is available. Either:
  - run 'docker compose -f docker-compose.prod.yml build' first, or
  - pip install passlib bcrypt and re-run, or
  - run \`docker compose -f docker-compose.prod.yml run --rm backend python -m app.scripts.hash_password\` separately."
    fi
fi

cat <<EOF

================================================================
  Reminder — these values are NOT saved anywhere on disk by this
  script. Paste them into .env now or re-run to regenerate.
================================================================

EOF
