# Production checklist (Hetzner)

Single-host Hetzner deployment using `docker-compose.prod.yml` plus a
reverse-proxy container (Caddy is the example here; nginx works the same
way).

> Don't follow this end-to-end on a live box without first running the
> dev compose locally — see [DOCKER_TEST.md](DOCKER_TEST.md).

## 1. Server prep (one-time)

1. Provision an Ubuntu 24.04 LTS host (CX22 / 4 GB RAM is enough).
2. Install Docker Engine + the compose v2 plugin.
3. Create a non-root user, add to `docker` group.
4. Open ports `80` and `443` (the reverse proxy only). Keep everything
   else closed — this compose binds no other host ports.
5. Point your DNS records (`www`, `admin`, `api`) at the host's IP.

## 2. Env file

```bash
cp .env.production.example .env
nano .env
```

Required to fill in:

- `SECRET_KEY` — long random string (`python -c "import secrets; print(secrets.token_urlsafe(48))"`)
- `POSTGRES_PASSWORD` — strong, not the default `cnb`
- `DATABASE_URL` — uses that password, host `postgres`
- `ADMIN_PASSWORD_HASH` — generated below in step 3
- `PUBLIC_BASE_URL`, `NEXT_PUBLIC_API_URL`, `ALLOWED_ORIGINS` — your real
  domains

The backend's `validate_for_runtime` will refuse to start if any of these
still looks like the default value when `ENVIRONMENT=production`.

## 3. Generate the admin password hash

```bash
docker compose -f docker-compose.prod.yml run --rm backend \
    python -m app.scripts.hash_password
```

You'll be prompted twice; paste the printed hash into `.env` as
`ADMIN_PASSWORD_HASH`.

## 4. Build

```bash
docker compose -f docker-compose.prod.yml build
```

This:

- Builds the backend image (`fonts-dejavu-core`, pinned Python deps).
- Builds the admin + public-site images in **prod multi-stage** mode —
  `npm run build` is run during the build, and `NEXT_PUBLIC_API_URL` +
  `NEXT_PUBLIC_PUBLIC_URL` are baked into the JS bundles **at this point**
  (not at container start). Re-run this command whenever either changes.

### Tag the build for rollback

Immediately after a successful build, tag the three images with the
current git short-SHA. This gives §12 a known-good rollback target
without relying on operator memory:

```bash
TAG=$(git rev-parse --short HEAD)
docker tag cnb-backend:prod      cnb-backend:$TAG
docker tag cnb-admin:prod        cnb-admin:$TAG
docker tag cnb-public-site:prod  cnb-public-site:$TAG
echo "tagged build $TAG"
```

This is a manual one-liner on purpose — there is no CI in this repo.
If you set up CI later, run the same `docker tag` after the build job.

## 5. Bring the stack up

```bash
docker compose -f docker-compose.prod.yml up -d
```

Compose waits on the healthchecks so frontends won't start until backend's
`/health` returns 200. `docker compose ps` should eventually show:

```
NAME              STATUS              PORTS
cnb-postgres-1    Up X (healthy)
cnb-redis-1       Up X (healthy)
cnb-backend-1     Up X (healthy)
cnb-worker-1      Up X
cnb-admin-1       Up X
cnb-public-site-1 Up X
```

**No ports** are listed for any service — they live only on the `cnb-net`
Docker network.

## 6. Migration behavior

The backend container's CMD is `/app/scripts/start.sh`, which:

1. Runs `alembic upgrade head` (currently `0001 → 0002 → 0003`). On a
   first deploy this builds the schema; on subsequent deploys it's a
   no-op if no new migration is in the codebase.
2. Runs `python -m seed.seed_packages` (idempotent — only creates rows
   that don't already exist).
3. `exec uvicorn …` (no `--reload`).

`set -e` propagates failures: a broken migration exits the container
non-zero with the failing line visible in `docker compose logs backend`.
Postgres data persists in the named volume `pgdata`, so the container can
be recreated without re-running migrations from scratch.

Verify the schema is at head:

```bash
docker compose -f docker-compose.prod.yml exec backend alembic current
# → 0003 (head)
```

## 7. Connect the reverse proxy

The prod compose creates a network named **`cnb-net`** (stable, no project
prefix). Run Caddy alongside:

```bash
mkdir -p /srv/caddy/data
cat > /srv/caddy/Caddyfile <<'EOF'
www.example.sk   { reverse_proxy public-site:3000 }
admin.example.sk { reverse_proxy admin:3000 }
api.example.sk   { reverse_proxy backend:8000 }
EOF

docker run -d --name caddy --restart unless-stopped \
  --network cnb-net \
  -p 80:80 -p 443:443 \
  -v /srv/caddy/Caddyfile:/etc/caddy/Caddyfile:ro \
  -v /srv/caddy/data:/data \
  caddy:2
```

Caddy auto-provisions Let's Encrypt certs for the three hostnames on first
request. TLS terminates **inside Caddy** — the backend container speaks
plain HTTP on the internal network.

For an admin host that should not be exposed to the wider internet, put
Caddy behind your VPN or add IP-allowlisting to the `admin.example.sk`
site block.

### Cloudflare DNS (optional)

If your domain is on Cloudflare, two modes are supported. Pick one and
stick with it — switching mid-traffic interacts badly with Caddy's
Let's Encrypt issuance.

**DNS-only (grey cloud)** — Cloudflare is just an authoritative DNS
provider; traffic goes straight to your Hetzner IP.

| Type | Name | Content | Proxy status |
| --- | --- | --- | --- |
| A | `www` | `<hetzner-ip>` | DNS only |
| A | `admin` | `<hetzner-ip>` | DNS only |
| A | `api` | `<hetzner-ip>` | DNS only |

Caddy handles TLS as configured above. The backend's `client_ip()` helper
reads `X-Forwarded-For` from Caddy. Nothing else to change.

**Proxied (orange cloud)** — Cloudflare terminates TLS and re-encrypts to
Caddy. The real client IP arrives in the `CF-Connecting-IP` header. Set
the Cloudflare proxy status to "Proxied" on all three records and set
the encryption mode to **Full (strict)**. The backend already reads
`X-Forwarded-For` (which Cloudflare *also* populates with the client IP),
so per-IP rate limits keep working. If you want `CF-Connecting-IP` to be
authoritative, add this line to `Caddyfile` site blocks:

```caddyfile
api.example.sk {
    @from-cloudflare {
        header CF-Connecting-IP *
    }
    handle @from-cloudflare {
        header_up X-Forwarded-For {http.request.header.CF-Connecting-IP}
    }
    reverse_proxy backend:8000
}
```

> ⚠️ Cloudflare proxied mode + the backend's `--forwarded-allow-ips='*'`
> means *Cloudflare can spoof your client IPs*. Trust this only if you
> accept Cloudflare's TOS and have no compliance reason to see the
> connecting IP yourself.

## 8. Logs

```bash
# Tail everything
docker compose -f docker-compose.prod.yml logs -f

# Single service
docker compose -f docker-compose.prod.yml logs -f backend

# Last 200 lines (no follow)
docker compose -f docker-compose.prod.yml logs --tail=200 backend
```

The backend never logs secrets — only:

- failed-bearer-token *prefix* (6 chars),
- failed-login *username* (never the password),
- config-validation *descriptions* (never the value).

If you see anything resembling a secret in the logs, treat it as a bug —
file an issue.

## 9. Backup

`pgdata` is a named Docker volume. A nightly cron with `pg_dump` is enough.

The DB user / DB name live in `.env`, so the safest pattern is to source
them once per command rather than relying on whatever the operator's shell
happens to have. Run from the project directory:

```bash
# Source POSTGRES_USER and POSTGRES_DB from .env, then dump.
set -a; source .env; set +a
docker compose -f docker-compose.prod.yml exec -T postgres \
    pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
    | gzip > /srv/backups/cnb-$(date +%F).sql.gz
```

Suggested cron (`crontab -e` as the docker user). The cron environment is
empty, so we extract the values from `.env` inline:

```cron
15 3 * * *  cd /srv/cnb && \
  PG_USER=$(grep ^POSTGRES_USER .env | cut -d= -f2) && \
  PG_DB=$(grep ^POSTGRES_DB .env | cut -d= -f2) && \
  docker compose -f docker-compose.prod.yml exec -T postgres \
      pg_dump -U "$PG_USER" "$PG_DB" \
      | gzip > /srv/backups/cnb-$(date +\%F).sql.gz
```

## 10. Restore

```bash
# Source .env first so $POSTGRES_USER / $POSTGRES_DB are set.
set -a; source .env; set +a

gunzip -c /srv/backups/cnb-2026-04-15.sql.gz | \
    docker compose -f docker-compose.prod.yml exec -T postgres \
        psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

> Before restoring over a running site, stop the backend + worker first
> (`docker compose -f docker-compose.prod.yml stop backend worker`) so
> they aren't writing while psql replays the dump. Start them again after
> the restore completes; Alembic will detect schema is already at head
> and skip migrations.

Generated PDFs live in `pdfdata` (Docker volume). Either include it in
your backup rotation or accept that they will be re-rendered on demand
the next time someone clicks "Stiahnuť prezentáciu (PDF)".

## 11. Update (deploy a new version)

```bash
cd /srv/cnb
git fetch origin && git checkout main && git pull --ff-only

# Take a safety-net DB backup BEFORE the update so step 10 is fast.
set -a; source .env; set +a
docker compose -f docker-compose.prod.yml exec -T postgres \
    pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
    | gzip > /srv/backups/pre-update-$(date +%F-%H%M).sql.gz

# Tag the currently-running image so step 12 has something to roll back to.
docker tag cnb-backend:prod cnb-backend:previous

docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml exec backend alembic current
# → 0003 (head) — or whatever new head is shipped in this update.
```

`start.sh` runs Alembic before `exec uvicorn`, so migrations apply
automatically and the container exits non-zero if any of them fail. The
operator's prompt-feedback loop is `docker compose logs -f backend`
during step 4.

> If you change `NEXT_PUBLIC_API_URL`, you MUST re-run
> `docker compose -f docker-compose.prod.yml build` because the value is
> compiled into the client bundles at build time. `up -d` alone won't pick
> up the new URL.

## 12. Rollback

```bash
# Image-level rollback to the tag we saved in step 11:
docker tag cnb-backend:prod cnb-backend:failed   # keep for post-mortem
docker tag cnb-backend:previous cnb-backend:prod
docker compose -f docker-compose.prod.yml up -d backend worker
```

**Schema rollback is manual.** Alembic supports `alembic downgrade -1`,
but the recipe is data-loss-prone (e.g. dropping unique constraints from
`0002` is reversible; dropping `0003`'s `legal_disclaimer = NULL` change
is not — we can't reconstruct the old text). The safer rollback for any
data-shape change is **restore the DB from the pre-update dump** (step 11)
and re-tag the image. Keep at least 7 days of dumps.

## 13. Tests inside the production image

The prod backend image ships `pytest`, `pytest-asyncio` and `pypdf` (they
live in `requirements.txt`). This is a small image-size hit (~30 MB) that
we accept on purpose — it means an operator can run the suite inside the
production container:

```bash
docker compose -f docker-compose.prod.yml exec backend pytest
```

Expected: **35 passed, 1 skipped**.

The Slovak-diacritic PDF test (`test_pdf_contains_required_wording`)
*does* run in the image because `fonts-dejavu-core` is installed in
the Dockerfile and the legal phrasings render correctly into the PDF.
The 1 skip is `test_copy_module_carries_legal_wording` — the
`public-site/lib/copy.ts` file isn't in the backend image (it's
covered by the host-side pytest run).

`conftest.py` force-overrides `DATABASE_URL`/`REDIS_URL`/`ADMIN_API_TOKEN`
to hermetic test values, so running pytest inside the container does NOT
touch the production Postgres or Redis.

## 14. Security checklist

| Item | Status |
|---|---|
| `ENVIRONMENT=production` in `.env` | ☐ |
| `SECRET_KEY` is 48+ random chars, not a placeholder (e.g. `CHANGE_ME`, `change-me`, `placeholder` — all blocked by `_INSECURE_VALUES`) | ☐ |
| `POSTGRES_PASSWORD` is strong + not committed (the prod compose `:?`-enforces it at startup) | ☐ |
| `ADMIN_PASSWORD_HASH` set (preferred) OR `ADMIN_API_TOKEN` ≥ 24 chars | ☐ |
| `ALLOWED_ORIGINS`, `PUBLIC_BASE_URL`, `NEXT_PUBLIC_API_URL` set to the real domains (compose `:?`-enforces all three) | ☐ |
| `docker compose -f docker-compose.prod.yml ps` shows **no PORTS** on postgres, redis, backend, worker, admin, public-site | ☐ |
| Reverse proxy (Caddy/nginx) terminates TLS; backend speaks HTTP only on the internal network | ☐ |
| Admin host (`admin.example.sk`) IP-allowlisted or VPN-only | ☐ |
| Cloudflare DNS records pointed at the host; orange-cloud mode chosen deliberately (see section 7) | ☐ |
| Daily `pg_dump` cron running and writing to `/srv/backups` | ☐ |
| Backups verified by a test-restore at least once | ☐ |
| `docker compose logs backend` shows no secrets — only the documented log-safe substrings | ☐ |

### Admin-auth limitations (known)

- **Single admin user** by design. `ADMIN_USERNAME` is one string in
  `.env`; there is no UI to add a second account. Use the static
  `ADMIN_API_TOKEN` for CI/automation rather than sharing the password.
- **JWT lifetime is 8 hours** (`JWT_EXPIRE_MINUTES=480`). There is no
  refresh endpoint and no server-side session/blacklist — a leaked
  unexpired token can be revoked only by rotating `SECRET_KEY` (which
  invalidates all JWTs at once).
- **Login is rate-limited** to `10/minute` per IP (`ADMIN_LOGIN_RATE_LIMIT`).
  Bumping it requires editing `.env` + restarting backend.
- **No password reset flow.** Lost-password recovery is "shell into the
  host, run `app.scripts.hash_password`, paste the new hash into `.env`,
  redeploy".
- **No audit of admin actions in this checklist.** Admin actions DO write
  to the `audit_logs` table (see `app/services/audit.py`); query it via
  the admin UI or `docker compose exec postgres psql …`.

## Quick reference

| Action | Command |
|---|---|
| Build | `docker compose -f docker-compose.prod.yml build` |
| Up | `docker compose -f docker-compose.prod.yml up -d` |
| Status | `docker compose -f docker-compose.prod.yml ps` |
| Logs (tail) | `docker compose -f docker-compose.prod.yml logs -f backend` |
| Run alembic | `docker compose -f docker-compose.prod.yml exec backend alembic current` |
| Generate password hash | `docker compose -f docker-compose.prod.yml run --rm backend python -m app.scripts.hash_password` |
| Backup | `docker compose -f docker-compose.prod.yml exec -T postgres pg_dump …` |
| Stop (keep volumes) | `docker compose -f docker-compose.prod.yml down` |
| Wipe everything | `docker compose -f docker-compose.prod.yml down -v` ⚠ destroys `pgdata` |
