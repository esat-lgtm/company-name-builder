# Docker / Postgres validation run

Runbook for verifying the full stack end-to-end against real Postgres,
Redis, Celery and the production-shaped backend image.

Total wall time on a warm Docker cache: **~2 minutes**.
Cold first-time build: **~5–8 minutes** (Python + Node dep install).

## Prerequisites

- Docker Engine 24+ and `docker compose` v2 plugin
- A `.env` file at the repo root (copy `.env.example` and fill it in)
  - Generate `SECRET_KEY`: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
  - Generate `ADMIN_PASSWORD_HASH`: `docker compose run --rm backend python -m app.scripts.hash_password`
  - Or set `ADMIN_API_TOKEN` to a 24+ char random value for automation
- Ports `3000`, `3001`, `8000`, `5432`, `6379` free on the host

## Commands

### 1. Build all images

```bash
docker compose build
```

**Expected output (tail):**

```
[+] Building 0.0s (0/0)
...
 => => writing image sha256:... for cnb-backend
 => => writing image sha256:... for cnb-admin
 => => writing image sha256:... for cnb-public-site
```

No errors. The backend image installs `fonts-dejavu-core` (Slovak diacritics)
plus the pinned Python deps including `pydantic[email]==2.9.2`,
`bcrypt==4.2.0` and `pypdf==5.0.1`.

### 2. Start the full stack

```bash
docker compose up -d
```

**Expected output:**

```
[+] Running 6/6
 ✔ Container cnb-postgres-1     Healthy
 ✔ Container cnb-redis-1        Healthy
 ✔ Container cnb-backend-1      Healthy
 ✔ Container cnb-worker-1       Started
 ✔ Container cnb-admin-1        Started
 ✔ Container cnb-public-site-1  Started
```

The compose file uses `depends_on: condition: service_healthy` so backend
waits for Postgres + Redis, and the two frontends wait for backend's
`/health` to return 200.

### 3. Inspect backend logs

```bash
docker compose logs backend
```

**Expected output (full happy path):**

```
backend-1  | [start] running alembic migrations…
backend-1  | INFO  [alembic.runtime.migration] Will assume transactional DDL.
backend-1  | INFO  [alembic.runtime.migration] Running upgrade  -> 0001, initial schema
backend-1  | INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0002, add indexes, unique domain and JSONB types
backend-1  | INFO  [alembic.runtime.migration] Running upgrade 0002 -> 0003, reset outdated legal_disclaimer values
backend-1  | [start] alembic OK
backend-1  | [start] running seed (idempotent)…
backend-1  | [seed] created 22 package(s); total in DB: 22
backend-1  | [start] seed OK
backend-1  | [start] starting uvicorn on :8000
backend-1  | INFO:     Uvicorn running on http://0.0.0.0:8000
backend-1  | INFO:     Application startup complete.
```

The three migrations run in order: `0001 → 0002 → 0003`. On a re-run with
existing data, you'll see only the `[start] seed OK` line with 0 created.

### 4. Run backend tests inside the container

```bash
docker compose exec backend pytest
```

**Expected output:**

```
============================== test session starts ==============================
collected 32 items

tests/test_auth_and_abuse.py .....
tests/test_leads.py ........
tests/test_legal_wording.py ...........s
tests/test_packages_api.py ....
tests/test_pdf_and_risk.py ...
tests/test_scoring.py ....

============================== 35 passed, 1 skipped ============================
```

The 1 skip in the container is `test_copy_module_carries_legal_wording`
(public-site/lib/copy.ts isn't in the backend image — that file is
covered by the host-side pytest run). The Slovak-diacritic PDF test
(`test_pdf_contains_required_wording`) *does* run because
`fonts-dejavu-core` is installed.

**In Docker the previously skipped PDF text-extraction test runs** because
`fonts-dejavu-core` is installed in the image — Slovak diacritics render
correctly, pypdf extracts them, and the mandated phrasings (`predbežné
posúdenie`, `novú spoločnosť`, `Obchodnom registri`) are found in the PDF.

`conftest.py` force-overrides admin token, secret key, DB and Redis URLs
so tests are hermetic even though the container's `.env` is loaded.

### 5. Confirm Alembic state

```bash
docker compose exec backend alembic current
```

**Expected output:**

```
0003 (head)
```

A revision other than `0003` means a migration silently failed or wasn't
applied — investigate `docker compose logs backend` for the failure.

### 6. Optional manual checks

| What | Command / URL | Expected |
|---|---|---|
| Public marketplace | http://localhost:3000/nazvy-firiem | Lists 22 seeded packages, shows `LegalBanner` at top |
| Package detail | http://localhost:3000/nazvy-firiem/bioma-sro | Renders all sections; "Predbežné posúdenie a právne upozornenie" near the bottom |
| Lead form | scroll to bottom of any detail page | Shows the legal note above the GDPR checkbox |
| Admin login | http://localhost:3001/login | Sign in with `ADMIN_USERNAME` + the password you hashed for `ADMIN_PASSWORD_HASH` |
| Admin dashboard | http://localhost:3001 | Shows package + lead counts |
| API health | `curl http://localhost:8000/health` | `{"status":"ok","env":"development"}` |
| PDF download | `curl -o sample.pdf http://localhost:8000/api/public/packages/bioma-sro/pdf` | Downloaded PDF opens, has Slovak diacritics rendered (DejaVu Sans) |
| `legal_disclaimer` reset (migration 0003) | `docker compose exec postgres psql -U cnb -c "SELECT COUNT(*) FROM packages WHERE legal_disclaimer LIKE '%nie právnu garanciu zápisu spoločnosti%'"` | `0` — migration 0003 NULLed every row that still carried the old phrasing. Seed inserts the current safe `LEGAL_NOTE`, so on a fresh deploy this count is also 0 because no row ever had the old text. |

### 7. Tear down (incl. volumes)

```bash
docker compose down -v
```

`-v` removes the `pgdata` and `pdfdata` volumes so the next `up` starts
from a clean slate.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Backend container exits during startup | Migration failure | `docker compose logs backend` — `set -e` in `start.sh` means the script aborts on the failing stage; the line right before exit is the offender. |
| `Refusing to start in production: …` | `ENVIRONMENT=production` in `.env` with a default-looking `SECRET_KEY` / missing `ADMIN_PASSWORD_HASH` | Either set real secrets or leave `ENVIRONMENT=development` while testing locally. |
| Admin / public-site healthcheck never goes green | Next.js dev server hasn't finished compiling | Wait — the healthcheck `start_period` is 90s. If it persists, check `docker compose logs admin` for compile errors. |
| `relation "packages" already exists` | Volume from a previous incomplete run | `docker compose down -v` to drop the postgres volume. |
| Tests fail with `Authorization` errors when running via `pytest` | The conftest force-overrides should prevent this — if it happens, your `.env` may set a value `conftest.py` doesn't override. Add it to the list at the top of `conftest.py`. |

## What this run does NOT verify

These need a separate manual pass — they are out of scope for the
automated containerised smoke:

- Real Cloudflare / AI / ORSR / trademark integrations (all stubs)
- Email delivery (SMTP not configured by default — `notify_new_lead` returns
  `False` silently when `SMTP_*` is unset)
- TLS termination — production needs nginx/Caddy in front; this compose
  serves HTTP only
- Multi-instance / horizontal scaling — Redis-backed rate limit was wired
  for it but not load-tested
- Browser-side console errors — open DevTools while clicking through
  http://localhost:3000 and http://localhost:3001 manually

## Security checklist for production deploys

This compose file is the **dev/integration** profile (source-mounted,
`--reload`, default passwords). Before exposing to the internet:

1. Set `ENVIRONMENT=production` in `.env`. The backend will refuse to
   start unless `SECRET_KEY`, `ADMIN_PASSWORD_HASH` (or a 24+ char
   `ADMIN_API_TOKEN`) and a non-default `POSTGRES_PASSWORD` are set.
2. Remove the `volumes: - ./backend:/app` mount and the `--reload` flag.
3. Put nginx / Caddy in front and terminate TLS there.
4. Restrict the admin host (`:3001`) to your IP / VPN — bearer-token auth
   is enforced, but defence in depth is cheap.
5. Confirm no secrets are echoed in logs — the codebase only logs:
   - `auth.py`: the **first 6 chars** of a failed bearer token
   - `admin_auth.py`: the **username** on failed login (never the password)
   - `config.py`: human descriptions of which secret is misconfigured,
     never the value itself
