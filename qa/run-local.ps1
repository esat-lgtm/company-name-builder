# Run the Playwright QA suite against the dev compose (localhost).
#
# Assumes the operator has already run:
#   docker compose up -d        # from the repo root
#   cd qa; npm install; npx playwright install --with-deps chromium
#
# Required: $env:QA_ADMIN_PASSWORD (the password whose hash is in the
# dev .env's ADMIN_PASSWORD_HASH). Public/API tests run without it,
# but admin / status-flip tests will skip.
#
# Usage:
#   $env:QA_ADMIN_PASSWORD = 'your-dev-pw'
#   .\run-local.ps1

$ErrorActionPreference = "Stop"

if (-not $env:QA_ADMIN_PASSWORD) {
    Write-Host "WARNING: QA_ADMIN_PASSWORD not set." -ForegroundColor Yellow
    Write-Host "         Public + API tests will run; admin / status-flip tests will skip." -ForegroundColor Yellow
    Write-Host "         Set it to run the full suite:" -ForegroundColor Yellow
    Write-Host "             `$env:QA_ADMIN_PASSWORD = 'your-dev-pw'; .\run-local.ps1" -ForegroundColor Yellow
    Write-Host ""
}

& npx playwright test --reporter=list,html
exit $LASTEXITCODE
