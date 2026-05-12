# Generate strong random secrets for a staging .env file.
#
# Prints values to stdout for the operator to manually copy.
# Writes nothing to disk - never touches .env.
#
# Usage:
#   .\scripts\generate-staging-secrets.ps1
#   .\scripts\generate-staging-secrets.ps1 -WithAdminHash
#
# -WithAdminHash additionally prompts for an admin password (twice)
# and prints its bcrypt hash. Needs the built backend image
# (docker compose -f docker-compose.prod.yml build) and Docker
# available.

param(
    [switch]$WithAdminHash
)

$ErrorActionPreference = "Stop"

function New-UrlSafeToken {
    param([int]$Bytes)
    $buf = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buf)
    # URL-safe base64: replace +/ and strip padding, mirroring secrets.token_urlsafe.
    return ([Convert]::ToBase64String($buf)).TrimEnd('=').Replace('+', '-').Replace('/', '_')
}

$secretKey       = New-UrlSafeToken -Bytes 48
$adminApiToken   = New-UrlSafeToken -Bytes 32
$postgresPassword = New-UrlSafeToken -Bytes 24
$timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")

@"

================================================================
  COPY THE BLOCK BELOW into your .env file on the staging host.
  Do NOT commit .env. Re-run this script to rotate.
================================================================

# --- Generated $timestamp ---
SECRET_KEY=$secretKey
ADMIN_API_TOKEN=$adminApiToken
POSTGRES_PASSWORD=$postgresPassword

"@

if ($WithAdminHash) {
    Write-Host "----------------------------------------------------------------"
    Write-Host "  ADMIN_PASSWORD_HASH (bcrypt) - will prompt twice"
    Write-Host "----------------------------------------------------------------"

    $docker = Get-Command docker -ErrorAction SilentlyContinue
    $composeFile = Join-Path (Get-Location) "docker-compose.prod.yml"
    if (-not $docker -or -not (Test-Path $composeFile)) {
        Write-Error @"
Cannot generate the bcrypt hash on this host.
  - Docker isn't on PATH, or
  - docker-compose.prod.yml isn't in the current directory.

Either run this script from the repo root after building the backend
image, or run the bcrypt step on the staging host instead:
  docker compose -f docker-compose.prod.yml run --rm backend ``
      python -m app.scripts.hash_password
"@
        exit 1
    }

    & docker compose -f docker-compose.prod.yml run --rm backend `
        python -m app.scripts.hash_password
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Hash generation failed. Has the backend image been built yet? Run 'docker compose -f docker-compose.prod.yml build' first."
        exit 1
    }
}

@"

================================================================
  Reminder - these values are NOT saved anywhere on disk by this
  script. Paste them into .env now or re-run to regenerate.
================================================================

"@
