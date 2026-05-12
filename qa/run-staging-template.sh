#!/usr/bin/env bash
# Template wrapper for running the Playwright QA suite against a real
# staging URL. Edit the three QA_*_URL lines for YOUR staging hostnames,
# then run with QA_ADMIN_PASSWORD exported.
#
# Usage:
#   QA_ADMIN_PASSWORD='staging-admin-pw' ./run-staging-template.sh
#
# This script intentionally does NOT hardcode the password. If you want
# a script that doesn't need an export, copy this file to a name in
# .gitignore (e.g. run-staging.sh) and fill in your own export. Never
# commit a file with the password.

set -euo pipefail

# === EDIT THESE for your staging environment ===================
: "${QA_PUBLIC_URL:=https://staging.example.sk}"
: "${QA_ADMIN_URL:=https://admin.staging.example.sk}"
: "${QA_API_URL:=https://api.staging.example.sk}"
: "${QA_ADMIN_USERNAME:=admin}"
# ===============================================================

if [[ -z "${QA_ADMIN_PASSWORD:-}" ]]; then
    echo "ERROR: QA_ADMIN_PASSWORD must be set." >&2
    echo "  Example: QA_ADMIN_PASSWORD='your-staging-pw' ./run-staging-template.sh" >&2
    exit 2
fi

# Optional overrides — leave default unless your seed used custom slugs.
: "${QA_DETAIL_SLUG:=bioma-sro}"
: "${QA_FLIP_SLUG:=zenora-sro}"

echo "Targeting:"
echo "  PUBLIC    $QA_PUBLIC_URL"
echo "  ADMIN     $QA_ADMIN_URL"
echo "  API       $QA_API_URL"
echo "  USERNAME  $QA_ADMIN_USERNAME"
echo "  DETAIL    $QA_DETAIL_SLUG"
echo "  FLIP      $QA_FLIP_SLUG"
echo

export QA_PUBLIC_URL QA_ADMIN_URL QA_API_URL
export QA_ADMIN_USERNAME QA_ADMIN_PASSWORD
export QA_DETAIL_SLUG QA_FLIP_SLUG

exec npx playwright test --reporter=list,html
