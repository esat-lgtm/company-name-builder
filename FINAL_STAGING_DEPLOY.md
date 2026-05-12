# Final staging deployment runbook (Hetzner)

End-to-end deploy instructions for the **staging-candidate** build of
Company Name Builder.

> This is the operator-facing runbook. The deeper QA pass with browser
> checks, sold-state workflow and pass/fail rows lives in
> [STAGING_QA.md](STAGING_QA.md). The longer reference + security
> checklist lives in [PRODUCTION_CHECKLIST.md](PRODUCTION_CHECKLIST.md).
>
> Use **this** file when you sit down at a fresh Hetzner box and want
> the shortest path to a working staging environment.

Substitute the placeholders:

| Placeholder | Example |
|---|---|
| `staging.example.sk` | Your public host |
| `admin.staging.example.sk` | Your admin host |
| `api.staging.example.sk` | Your API host |
| `<hetzner-ip>` | The server's public IPv4 |

---

## A. Server preparation

### A.1 Pick a host

A Hetzner CX22 (Ubuntu 24.04 LTS, 4 GB RAM, 40 GB disk) is enough for
staging. CX32 if you also want to load-test.

### A.2 Install Docker + Compose plugin

```bash
ssh root@<hetzner-ip>     # or your sudo user

# Use Docker's official install script — the version in the Ubuntu
# archive is too old and the snap version interacts badly with `docker
# compose`.
curl -fsSL https://get.docker.com | sh

# Run docker as your unprivileged user
adduser --disabled-password --gecos "" deploy
usermod -aG docker deploy
exit
ssh deploy@<hetzner-ip>

docker --version           # → 27.x or newer
docker compose version     # → v2.x
```

### A.3 Firewall

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
sudo ufw status
```

Only ports 22, 80 and 443 are publicly open. Backend, Postgres, Redis,
admin and public-site are reachable only on the internal Docker
network.

### A.4 Clone the repo + create `.env`

```bash
sudo mkdir -p /srv && sudo chown deploy:deploy /srv
cd /srv
git clone https://github.com/<your-org>/company-name-builder.git cnb
cd /srv/cnb

cp .env.production.example .env
nano .env       # fill in required values — see section B
```

---

## B. Required `.env` values

The prod compose (`:?` enforcement) plus the backend's
`validate_for_runtime` together refuse to start if any of these is
missing or set to a known placeholder.

| Variable | What it is | How to generate | Example |
|---|---|---|---|
| `ENVIRONMENT` | Triggers strict secret checks | literal | `production` |
| `POSTGRES_USER` | DB user the backend connects as | choose | `cnb` |
| `POSTGRES_PASSWORD` | DB password | `python3 -c "import secrets; print(secrets.token_urlsafe(24))"` | (random) |
| `POSTGRES_DB` | DB name | choose | `cnb` |
| `SECRET_KEY` | Signs admin JWTs | `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` | (random) |
| `ADMIN_USERNAME` | Admin login | choose | `admin` |
| `ADMIN_PASSWORD_HASH` | Bcrypt-hashed admin password | run the script in step C.2 | `$2b$12$…` |
| `ADMIN_API_TOKEN` | Optional, for CI / scripts | `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`, or leave empty | (random or empty) |
| `ALLOWED_ORIGINS` | Comma-separated CORS allow-list | both real hostnames | `https://staging.example.sk,https://admin.staging.example.sk` |
| `PUBLIC_BASE_URL` | Used by SEO and lead-email links | full URL | `https://staging.example.sk` |
| `NEXT_PUBLIC_API_URL` | Baked into client bundles | full URL | `https://api.staging.example.sk` |
| `NEXT_PUBLIC_PUBLIC_URL` | Baked into admin bundle for the *Preview landing →* link | full URL | `https://staging.example.sk` |

Anything left as `CHANGE_ME`, `change-me`, `placeholder`, `todo`, `tbd`,
or an empty string in `SECRET_KEY` / `ADMIN_API_TOKEN` is rejected at
startup. `DATABASE_URL` is **not** set in `.env` — the prod compose
derives it from `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` so
the two can't drift.

---

## C. Build and start

### C.1 Build

```bash
cd /srv/cnb
docker compose -f docker-compose.prod.yml build
```

This builds three images:

- `cnb-backend:prod` — installs Python deps, `fonts-dejavu-core`,
  copies app source.
- `cnb-admin:prod` — runs `npm run build` with `NEXT_PUBLIC_API_URL`
  and `NEXT_PUBLIC_PUBLIC_URL` baked in as build args.
- `cnb-public-site:prod` — same pattern; pages call the API at
  request time (`force-dynamic`), not at build time.

Cold first build: 5–8 minutes. Warm rebuild: < 1 minute.

### C.2 Generate the admin password hash

```bash
docker compose -f docker-compose.prod.yml run --rm backend \
    python -m app.scripts.hash_password
```

Enter the password twice. Paste the `$2b$…` output into `.env` as
`ADMIN_PASSWORD_HASH=...`.

### C.3 Tag the build for rollback

```bash
TAG=$(git rev-parse --short HEAD)
docker tag cnb-backend:prod      cnb-backend:$TAG
docker tag cnb-admin:prod        cnb-admin:$TAG
docker tag cnb-public-site:prod  cnb-public-site:$TAG
echo "tagged build $TAG"
```

### C.4 Start

```bash
docker compose -f docker-compose.prod.yml up -d
```

Wait ~60 seconds for migrations + Next.js startup.

### C.5 Status

```bash
docker compose -f docker-compose.prod.yml ps
```

Expected: six services, all `Up X (healthy)`, **PORTS column empty**
for every row.

### C.6 Backend logs

```bash
docker compose -f docker-compose.prod.yml logs -f backend
```

Expected sequence:

```
[start] running alembic migrations…
INFO  [alembic.runtime.migration] Running upgrade  -> 0001
INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0002
INFO  [alembic.runtime.migration] Running upgrade 0002 -> 0003
[start] alembic OK
[start] running seed (idempotent)…
[seed] created 22 package(s); total in DB: 22
[start] seed OK
[start] starting uvicorn on :8000
INFO:     Application startup complete.
```

Ctrl+C to detach.

---

## D. Verification commands

```bash
# Schema head
docker compose -f docker-compose.prod.yml exec backend alembic current
# Expected: 0003 (head)

# In-image health
docker compose -f docker-compose.prod.yml exec backend curl -fsS http://localhost:8000/health
# Expected: {"status":"ok","env":"production"}

# Test suite inside the prod image
docker compose -f docker-compose.prod.yml exec backend pytest
# Expected: 35 passed, 1 skipped.
# The 1 skip in the image is `test_copy_module_carries_legal_wording` —
# the public-site/lib/copy.ts file isn't in the backend image (covered
# by the host-side pytest run instead). The Slovak-diacritic PDF test
# (`test_pdf_contains_required_wording`) DOES run inside the image
# because `fonts-dejavu-core` is installed.

# Tail recent logs
docker compose -f docker-compose.prod.yml logs backend --tail=100
```

---

## E. Reverse proxy (Caddy on `cnb-net`)

The prod compose creates a named network `cnb-net`. Run Caddy in a
separate container and attach it to that network so it can reach
`backend:8000`, `admin:3000`, `public-site:3000` over Docker DNS.

```bash
sudo mkdir -p /srv/caddy/data
sudo tee /srv/caddy/Caddyfile > /dev/null <<'EOF'
staging.example.sk       { reverse_proxy public-site:3000 }
admin.staging.example.sk { reverse_proxy admin:3000 }
api.staging.example.sk   { reverse_proxy backend:8000 }
EOF

docker run -d --name caddy --restart unless-stopped \
  --network cnb-net \
  -p 80:80 -p 443:443 \
  -v /srv/caddy/Caddyfile:/etc/caddy/Caddyfile:ro \
  -v /srv/caddy/data:/data \
  caddy:2
```

Caddy auto-provisions Let's Encrypt certs on first request. Verify:

```bash
docker logs caddy --tail 20         # no errors
docker ps --format "table {{.Names}}\t{{.Ports}}"
```

> **Only `caddy` should show `0.0.0.0:80->80/tcp` and
> `0.0.0.0:443->443/tcp`.** No other container has any public port.
> Backend, Postgres and Redis are reachable solely on the internal
> Docker network.

---

## F. Cloudflare setup

### F.1 DNS A records

In the Cloudflare dashboard for your zone, create three A records:

| Type | Name | Content | Proxy |
|---|---|---|---|
| A | `staging` | `<hetzner-ip>` | (your choice — see F.2) |
| A | `admin.staging` | `<hetzner-ip>` | (your choice) |
| A | `api.staging` | `<hetzner-ip>` | (your choice) |

### F.2 Proxy mode

**DNS-only (grey cloud)** — recommended for staging. Caddy serves
Let's Encrypt directly; real client IPs arrive in `X-Forwarded-For`
from Caddy. No extra configuration.

**Proxied (orange cloud)** — Cloudflare terminates TLS and re-encrypts
to Caddy. Set Cloudflare's SSL mode to **Full (strict)**. The real
client IP arrives in `CF-Connecting-IP`; `X-Forwarded-For` is also
populated. See PRODUCTION_CHECKLIST.md §7 for the Caddyfile snippet
that promotes `CF-Connecting-IP` to `X-Forwarded-For`.

### F.3 SSL mode (recommendation)

If Cloudflare is **proxied**, set SSL mode to **Full (strict)** in
Cloudflare ▸ SSL/TLS ▸ Overview. Anything weaker (Flexible) makes
TLS-terminate-at-Cloudflare while the Hetzner side runs unencrypted —
a privacy regression even on staging.

### F.4 Caching note for admin / API

Disable Cloudflare caching for the admin and API hosts. Add page rules
under Cloudflare ▸ Rules:

```
admin.staging.example.sk/*  →  Cache Level: Bypass
api.staging.example.sk/*    →  Cache Level: Bypass
```

The public marketplace can be cached — `Cache-Control` on the public
site is fine — but bypassing keeps surprises off the staging table.

### F.5 Confirm the correct public URL

From a workstation that is **not** on the Hetzner host:

```bash
dig +short staging.example.sk
# DNS-only:   returns <hetzner-ip>
# Proxied:    returns Cloudflare anycast (104.16.x.x / 172.64.x.x)

curl -sI https://staging.example.sk/ | head -5
# Server header: "Caddy" (grey cloud) or "cloudflare" (orange cloud)

# Confirm the backend sees the real client IP, not Caddy / CF
curl -sI https://api.staging.example.sk/health
ssh deploy@<hetzner-ip> "docker compose -f /srv/cnb/docker-compose.prod.yml logs backend --tail 20 | grep '/health'"
# Log line should include your workstation IP, not 172.x.x.x.
```

---

## G. Browser QA checklist

Visit each URL in a clean tab. Open DevTools ▸ Console — **no red
errors** anywhere.

| # | What | URL or action | Expected | Pass |
|---|---|---|---|---|
| G1 | Homepage | `https://staging.example.sk/` | Slovak hero ("Pripravené názvy a brand koncepty…"); 3 sample cards; footer disclaimer | ☐ |
| G2 | Marketplace | `https://staging.example.sk/nazvy-firiem` | LegalBanner directly under heading; **22 cards** | ☐ |
| G3 | Category page | `https://staging.example.sk/kategoria/eko-bio` | LegalBanner; 4 cards: BIOMA, NATURAQ, FRESHIO, BIOSAN | ☐ |
| G4 | Package detail | `https://staging.example.sk/nazvy-firiem/bioma-sro` | Hero "BIOMA s.r.o." + "bioma.sk" + 890 €; all sections; legal note near bottom | ☐ |
| G5 | Lead form legal note | scroll to bottom of G4 | Amber-bordered note: "Tento balík je návrh názvu pre novú spoločnosť…" | ☐ |
| G6 | Lead form submit | Fill G4's form, tick GDPR, submit | 201; "Ďakujeme za záujem" thank-you card with reminder; no console errors | ☐ |
| G7 | Thank-you content | (auto from G6) | Mentions Obchodný register and predbežné posúdenie | ☐ |
| G8 | PDF download | Click "Stiahnuť prezentáciu (PDF)" on G4 | PDF opens; Slovak diacritics (š, č, ť, ž, ô, ä) render correctly; legal note on last page | ☐ |
| G9 | Admin login | `https://admin.staging.example.sk/login` | Username/password form; sign in with `ADMIN_USERNAME` + your password | ☐ |
| G10 | Admin packages list | `https://admin.staging.example.sk/packages` | Table includes a `Slug` column with values like `bioma-sro` | ☐ |
| G11 | Admin "Preview landing" link | Click any package → click "Preview landing →" | Opens `https://staging.example.sk/nazvy-firiem/<slug>` (not localhost) | ☐ |
| G12 | Reserved unavailable state | Admin → BIOMA → set status to `reserved` → save → reload G4 | Hero shows "Rezervované" badge; lead form area replaced with "Tento balík momentálne nie je dostupný" + CTA "Pozrieť ďalšie názvy". Reset BIOMA to `published` before continuing. | ☐ |
| G13 | Sold unavailable state | Admin → BIOMA → set status to `sold` → save → reload G4 | Hero shows "Predané" badge; lead form replaced as in G12. Reset BIOMA to `published`. | ☐ |
| G14 | Console clean | DevTools console on G1–G4, G9 | Zero red errors | ☐ |

---

## H. API QA

From any workstation:

```bash
# Health (replace with your real host)
curl -fsS https://api.staging.example.sk/health
# → {"status":"ok","env":"production"}

# Public packages listing
curl -fsS "https://api.staging.example.sk/api/public/packages?limit=3" | head -c 400
# → JSON array starting with a published package

# Public detail
curl -fsS https://api.staging.example.sk/api/public/packages/bioma-sro | head -c 400
# → package JSON including slug "bioma-sro"

# Lead submission for a PUBLISHED package (BIOMA = package_id 1 in fresh seed)
curl -i -X POST https://api.staging.example.sk/api/public/leads \
    -H "Content-Type: application/json" \
    -d '{"package_id":1,"name":"QA","email":"qa@example.sk","gdpr_consent":true}'
# → HTTP/2 201

# Flip BIOMA to "reserved" via admin first (or use a different package
# already in reserved state), then:
curl -i -X POST https://api.staging.example.sk/api/public/leads \
    -H "Content-Type: application/json" \
    -d '{"package_id":1,"name":"QA","email":"qa2@example.sk","gdpr_consent":true}'
# → HTTP/2 409  body: {"detail":"Inquiries are not accepted for this package"}

# CORS rejection
curl -sI -X OPTIONS https://api.staging.example.sk/api/public/packages \
    -H "Origin: https://attacker.example.com" \
    -H "Access-Control-Request-Method: GET" | grep -i "access-control-allow-origin"
# → no header (or value != attacker domain)
```

---

## I. Backup and rollback

### I.1 Backup (one-time after deploy, then nightly cron)

```bash
cd /srv/cnb
sudo mkdir -p /srv/backups
set -a; source .env; set +a
docker compose -f docker-compose.prod.yml exec -T postgres \
    pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
    | gzip > /srv/backups/cnb-$(date +%F-%H%M).sql.gz

ls -lh /srv/backups/cnb-*.sql.gz | tail -3
```

Nightly cron (`crontab -e -u deploy`):

```cron
15 3 * * *  cd /srv/cnb && \
  PG_USER=$(grep ^POSTGRES_USER .env | cut -d= -f2) && \
  PG_DB=$(grep ^POSTGRES_DB .env | cut -d= -f2) && \
  docker compose -f docker-compose.prod.yml exec -T postgres \
      pg_dump -U "$PG_USER" "$PG_DB" \
      | gzip > /srv/backups/cnb-$(date +\%F).sql.gz
```

### I.2 Restore (data only — see I.4 for full rollback)

```bash
set -a; source .env; set +a
DUMP=/srv/backups/cnb-2026-05-15.sql.gz   # pick your dump

docker compose -f docker-compose.prod.yml stop backend worker
gunzip -c "$DUMP" | \
    docker compose -f docker-compose.prod.yml exec -T postgres \
        psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
docker compose -f docker-compose.prod.yml start backend worker
```

### I.3 Tag the running image *before* an update

Run this before every `git pull && build && up -d`:

```bash
docker tag cnb-backend:prod      cnb-backend:previous
docker tag cnb-admin:prod        cnb-admin:previous
docker tag cnb-public-site:prod  cnb-public-site:previous
```

### I.4 Rollback

```bash
# Step 1 — image-level rollback to the tag from I.3 (or any :<sha> tag from C.3)
docker tag cnb-backend:prod      cnb-backend:failed       # safety net
docker tag cnb-admin:prod        cnb-admin:failed
docker tag cnb-public-site:prod  cnb-public-site:failed

docker tag cnb-backend:previous      cnb-backend:prod
docker tag cnb-admin:previous        cnb-admin:prod
docker tag cnb-public-site:previous  cnb-public-site:prod

docker compose -f docker-compose.prod.yml up -d
```

```
# Step 2 — IF the rollback also requires reverting a schema change,
#          restore the DB from the pre-update dump (I.2). Do NOT run
#          `alembic downgrade` blindly: migration 0003 NULLs out
#          legal_disclaimer values that can't be reconstructed from a
#          downgrade. A pg_dump restore is the only correct rollback
#          for data-shape changes.
```

Keep at least 7 days of nightly dumps so any rollback target is reachable.

---

## Quick reference (one-liners)

| Action | Command |
|---|---|
| Build | `docker compose -f docker-compose.prod.yml build` |
| Up | `docker compose -f docker-compose.prod.yml up -d` |
| Status | `docker compose -f docker-compose.prod.yml ps` |
| Logs | `docker compose -f docker-compose.prod.yml logs -f backend` |
| Migration head | `docker compose -f docker-compose.prod.yml exec backend alembic current` |
| Tests | `docker compose -f docker-compose.prod.yml exec backend pytest` |
| Health | `docker compose -f docker-compose.prod.yml exec backend curl -fsS http://localhost:8000/health` |
| Backup | see §I.1 |
| Rollback | see §I.4 |
| Tear down (keep volumes) | `docker compose -f docker-compose.prod.yml down` |
| Wipe (incl. pgdata) | `docker compose -f docker-compose.prod.yml down -v` ⚠ destroys data |
