# Company Name Builder

A marketplace MVP that sells **ready-made company-name packages** for new Slovak
**s.r.o.** companies. Each package bundles:

- Company name (proposal) + matching domain
- Slogan and brand story
- Color palette and font recommendation
- Logo prompt / visual identity
- A public landing page and a downloadable PDF presentation
- A lead/reservation form

> ⚠️ This platform is **not a legal registration service**. Final availability
> of every name must be verified in the Slovak Commercial Register (ORSR)
> before the s.r.o. is registered.

## Monorepo layout

```
backend/        FastAPI + SQLAlchemy + Alembic + Celery + ReportLab
admin/          Next.js (App Router) admin dashboard
public-site/    Next.js (App Router) public marketplace + detail pages
docker-compose.yml
.env.example
```

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

Services:

- **public site**  → http://localhost:3000
- **admin**        → http://localhost:3001  (login at `/login` with `ADMIN_USERNAME` + the password whose hash you put in `ADMIN_PASSWORD_HASH`)
- **backend API**  → http://localhost:8000  (OpenAPI at `/docs`)
- **postgres**     → localhost:5432
- **redis**        → localhost:6379
- **celery worker** → background; no exposed port

Backend container runs `alembic upgrade head` and then `python -m seed.seed_packages`
on every start, so the database is migrated and seeded with 20+ example packages
automatically.

## Local setup (without Docker)

### Backend

```bash
cd backend
python -m venv .venv && . .venv/Scripts/activate   # PowerShell: . .venv\Scripts\Activate.ps1
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg2://cnb:cnb@localhost:5432/cnb
alembic upgrade head
python -m seed.seed_packages
uvicorn app.main:app --reload
```

Run Celery worker (in a separate shell):

```bash
celery -A app.tasks.celery_app worker --loglevel=info
```

Run tests:

```bash
cd backend
pytest
```

### Admin

```bash
cd admin
npm install
npm run dev   # http://localhost:3000  (or 3001 via Docker Compose)
```

### Public site

```bash
cd public-site
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

## Environment variables

Documented in [`.env.example`](.env.example). The most important ones:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Postgres connection string |
| `REDIS_URL` / `CELERY_BROKER_URL` | Redis broker for Celery |
| `SECRET_KEY` | Used to sign admin JWTs. **Refuses to start in production if left at the default.** Generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD_HASH` | Bcrypt-hashed password for admin login. Generate the hash with `docker compose exec backend python -m app.scripts.hash_password`. |
| `ADMIN_API_TOKEN` | Optional static bearer token for CI / automation. **Refuses to start in production if shorter than 24 chars or set to a default**. Leave empty if you only use password login. |
| `JWT_EXPIRE_MINUTES` | JWT lifetime (default 480 = 8 hours). |
| `AI_PROVIDER` | `mock` (default). Mock generator ships with the project — wire a real provider in `app/services/ai_generator.py`. |
| `SMTP_*` | Optional SMTP config. Without it, lead-notification emails are skipped silently. |
| `LEAD_RATE_LIMIT_PER_MIN` / `LEAD_RATE_LIMIT_PER_HOUR` | Lead form per-IP rate limits (Redis-backed). |
| `LEAD_PER_PACKAGE_LIMIT_PER_HOUR` / `LEAD_PER_EMAIL_LIMIT_PER_DAY` | DB-backed throttles that survive restarts and IP rotation. |
| `DOMAIN_PROVIDER` / `CLOUDFLARE_*` | Domain provisioner selection (MVP ships `stub`; `cloudflare` is a placeholder). |
| `ORSR_PROVIDER` / `TRADEMARK_PROVIDER` | Risk checker selection (MVP ships `stub`). |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins. |

## API overview

All routes are documented via OpenAPI at `http://localhost:8000/docs`.

| Method | Path | Notes |
| --- | --- | --- |
| GET | `/api/public/packages` | Marketplace listing with filters (q, category, style, price_min/max, domain_available) |
| GET | `/api/public/packages/{slug}` | Public detail |
| GET | `/api/public/packages/{slug}/pdf` | Stream PDF (auto-generates if missing) |
| POST | `/api/public/leads` | Submit a lead (rate-limited, GDPR consent required) |
| GET/POST/PATCH/DELETE | `/api/admin/packages` | Admin CRUD |
| POST | `/api/admin/packages/import-csv` | CSV bulk import |
| POST | `/api/admin/packages/{id}/generate-content` | Run AI generator |
| POST | `/api/admin/packages/{id}/generate-pdf` | Generate brand PDF |
| POST | `/api/admin/packages/{id}/rescore` | Re-run scoring |
| GET | `/api/admin/leads` | Admin lead list |
| PATCH | `/api/admin/leads/{id}` | Update lead status |
| GET | `/api/admin/audit` | Audit log |

## Architecture notes

- **Scoring engine** — pure-Python module in `app/services/scoring.py`. Tested
  in isolation; recomputed automatically on every package create/update.
- **Provider registry** — every external integration is fetched through
  `app.services.providers.get_*()`. Switching from the shipped stub to a real
  provider is one factory edit; call sites never change. Wired today:
  `get_ai_generator`, `get_domain_provisioner` (Cloudflare placeholder),
  `get_commercial_register_checker`, `get_trademark_checker`,
  `get_domain_availability_checker`.
- **AI generator** — the shipped MOCK generator produces brand-safe Slovak
  copy without claiming the company already exists; it asserts a denylist of
  forbidden phrases such as *„Naša firma vznikla...”*.
- **PDF generator** — ReportLab, with DejaVu Sans registered as a Unicode
  font (Slovak diacritics render correctly) and all user-controlled strings
  XML-escaped before being passed to `Paragraph`. Files are stored under
  `backend/storage/pdfs/<slug>.pdf` (the `pdfdata` Docker volume).
- **Admin auth** — username + bcrypt-hashed password via `/api/admin/login`,
  returning a short-lived JWT. Static `ADMIN_API_TOKEN` is supported as an
  alternative for CI / automation. Config refuses to start in production with
  any of the well-known default values.
- **Rate limiting** — slowapi backed by Redis (survives restarts, works
  across uvicorn workers). Login endpoint, lead endpoint and an additional
  DB-backed per-IP-per-package + per-email throttle on leads. Client IP is
  resolved from the proxy (uvicorn `--proxy-headers`).
- **Lead form abuse protection** — honeypot field, per-IP-per-package and
  per-email DB throttles, GDPR consent required.
- **Status kill-switch** — when a package becomes `sold`, the patch handler
  archives its open leads, locks PDF regeneration (`pdf_locked = true`) and
  the public lead endpoint refuses inquiries with HTTP 409.
- **Risk checks** — only stub interfaces in MVP. Risk level is set manually
  in admin.
- **Audit log** — `app/services/audit.py` records create/update/publish/sold/
  PDF/AI/price/status events.

## Deployment notes (Hetzner)

Two compose files are checked in:

| File | Purpose |
| --- | --- |
| [`docker-compose.yml`](docker-compose.yml) | Dev / integration. Source mounted, `uvicorn --reload`, Next.js in `dev` mode, ports bound on the host. Used by the smoke-test runbook in [DOCKER_TEST.md](DOCKER_TEST.md). |
| [`docker-compose.prod.yml`](docker-compose.prod.yml) | Production / Hetzner. Standalone (not a merge override), no source mounts, no `--reload`, Next.js built with `npm run build`, **no host ports** on backend/postgres/redis/admin/public-site. All services live on a named Docker network `cnb-net` that a reverse-proxy container attaches to. |

Production deploy in three lines:

```bash
cp .env.production.example .env  # fill in the CHANGE_ME fields
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
```

The full runbook — env requirements, Caddy reverse-proxy snippet, migration
behaviour, log/backup/rollback commands, and a security checklist — lives in
[PRODUCTION_CHECKLIST.md](PRODUCTION_CHECKLIST.md).

## Testing

```bash
cd backend && pytest
```

The test suite covers:

- Scoring engine (3-letter bonus, high-risk action, low-score names, price scaling)
- Package CRUD (create, public/private rendering, draft visibility)
- Lead submission (happy path, GDPR consent, sold-package refusal)
- Status kill-switch (archiving open leads on `sold`)
- PDF generator (file is produced, > 1 KB)
- Risk stub interfaces

## Future work

See [ROADMAP.md](ROADMAP.md).
