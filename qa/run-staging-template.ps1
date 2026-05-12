# Template wrapper for running the Playwright QA suite against a real
# staging URL. Edit the three URL defaults below for YOUR staging
# hostnames, then run with $env:QA_ADMIN_PASSWORD set.
#
# Usage:
#   $env:QA_ADMIN_PASSWORD = 'staging-admin-pw'
#   .\run-staging-template.ps1
#
# This script intentionally does NOT hardcode the password. If you want
# a script that doesn't need an env var, copy this file to a name in
# .gitignore (e.g. run-staging.ps1) and add your own assignment. Never
# commit a file with the password.

$ErrorActionPreference = "Stop"

# === EDIT THESE for your staging environment =====================
if (-not $env:QA_PUBLIC_URL)     { $env:QA_PUBLIC_URL     = "https://staging.example.sk" }
if (-not $env:QA_ADMIN_URL)      { $env:QA_ADMIN_URL      = "https://admin.staging.example.sk" }
if (-not $env:QA_API_URL)        { $env:QA_API_URL        = "https://api.staging.example.sk" }
if (-not $env:QA_ADMIN_USERNAME) { $env:QA_ADMIN_USERNAME = "admin" }
# =================================================================

if (-not $env:QA_ADMIN_PASSWORD) {
    Write-Error @"
QA_ADMIN_PASSWORD must be set.
  Example:
      `$env:QA_ADMIN_PASSWORD = 'your-staging-pw'
      .\run-staging-template.ps1
"@
    exit 2
}

# Optional overrides - leave default unless your seed used custom slugs.
if (-not $env:QA_DETAIL_SLUG) { $env:QA_DETAIL_SLUG = "bioma-sro" }
if (-not $env:QA_FLIP_SLUG)   { $env:QA_FLIP_SLUG   = "zenora-sro" }

Write-Host "Targeting:"
Write-Host "  PUBLIC    $env:QA_PUBLIC_URL"
Write-Host "  ADMIN     $env:QA_ADMIN_URL"
Write-Host "  API       $env:QA_API_URL"
Write-Host "  USERNAME  $env:QA_ADMIN_USERNAME"
Write-Host "  DETAIL    $env:QA_DETAIL_SLUG"
Write-Host "  FLIP      $env:QA_FLIP_SLUG"
Write-Host ""

& npx playwright test --reporter=list,html
exit $LASTEXITCODE
