# Filling `.env` for staging

Step-by-step guide for the operator. Use this together with
[AFTERNOON_RUNBOOK.md](AFTERNOON_RUNBOOK.md) Phase 1.

> The values below use `staging.example.sk` everywhere. Substitute your
> real staging hostnames. **Never commit a filled `.env`.** The
> repository `.gitignore` already excludes it; double-check with
> `git status` after editing.

## The shortcut

Run the helper script and copy the printed values:

```bash
# Linux / macOS (bash, zsh)
bash scripts/generate-staging-secrets.sh

# Windows PowerShell
.\scripts\generate-staging-secrets.ps1
```

The script writes nothing to disk. It prints `KEY=value` lines for the
random secrets, prompts for an admin password to bcrypt-hash, and asks
you to copy each value into `.env` manually. Then go through the rest
of this guide to fill in the host-specific bits.

## Required values, one by one

### 1. `ENVIRONMENT`

```env
ENVIRONMENT=production
```

Must be `production` for the staging deploy. This triggers the
backend's `validate_for_runtime` check that rejects placeholder secrets.

### 2. `SECRET_KEY` (random, 48+ chars)

Used to sign admin JWTs. Generate with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Then paste into `.env`:

```env
SECRET_KEY=<paste output here>
```

> The denylist rejects `change-me`, `change_me`, `placeholder`, `todo`,
> `tbd`, `password`, `admin`, `secret` (and ten more — see
> `backend/app/core/config.py` `_INSECURE_VALUES`). The
> token-urlsafe output never collides with any of those.

### 3. Postgres credentials

```env
POSTGRES_USER=cnb
POSTGRES_PASSWORD=<random, 24+ chars>
POSTGRES_DB=cnb
```

Generate the password:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(24))"
```

You do **not** set `DATABASE_URL` — `docker-compose.prod.yml` derives
it from `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` so the
two can't drift.

### 4. Admin credentials

Two modes — pick one (you can set both).

#### 4a. Username + bcrypt-hashed password (preferred)

```env
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=<bcrypt $2b$… output>
```

Generate the hash inside the built backend image (so you don't need
Python/bcrypt locally):

```bash
docker compose -f docker-compose.prod.yml run --rm backend \
    python -m app.scripts.hash_password
```

It prompts twice. Paste the printed `$2b$…` value (starts with `$2b$`,
about 60 chars). **Use a strong password** — at least 16 chars, mix of
classes. The script warns at < 12.

> Don't put the plaintext password in `.env`. Only the hash goes there.

#### 4b. Static API token (alternative, ≥ 24 chars)

```env
ADMIN_API_TOKEN=<random, 24+ chars>
```

Generate:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Useful for CI / scripts that need to call admin endpoints without an
interactive login. The denylist also rejects this if it looks like a
placeholder or is < 24 chars.

### 5. Public URLs

```env
PUBLIC_BASE_URL=https://staging.example.sk
NEXT_PUBLIC_PUBLIC_URL=https://staging.example.sk
NEXT_PUBLIC_API_URL=https://api.staging.example.sk
```

- `PUBLIC_BASE_URL` — used by the backend for SEO / OpenGraph URLs and
  any links it puts in lead-notification emails.
- `NEXT_PUBLIC_PUBLIC_URL` — baked into the **admin** client bundle at
  `npm run build` time. Powers the "Preview landing →" link.
- `NEXT_PUBLIC_API_URL` — baked into **both** frontend client bundles
  at `npm run build` time.

> Because both `NEXT_PUBLIC_*` values are baked at *build time*, you
> must `docker compose -f docker-compose.prod.yml build` again after
> changing them. A simple `up -d` does not pick up new values.

### 6. CORS allow-list

```env
ALLOWED_ORIGINS=https://staging.example.sk,https://admin.staging.example.sk
```

Comma-separated, no spaces. Must include every domain that hosts the
SPA — typically `PUBLIC_BASE_URL` and the admin host. Wildcards are not
supported (the backend uses `allow_credentials=False` so a wildcard
would be valid CORS-wise, but the codebase doesn't add wildcard
handling and the value would silently disable the check).

### 7. Optional / recommended

You normally leave the rest at the defaults from
[`.env.production.example`](.env.production.example):

| Variable | Default | When to change |
|---|---|---|
| `JWT_ALG` | `HS256` | Never (HMAC is fine for single-server staging). |
| `JWT_EXPIRE_MINUTES` | `480` (8 h) | Lower for tighter session windows. |
| `LEAD_RATE_LIMIT_PER_MIN` | `5` | Raise to ease QA reruns; lower if you're getting bot traffic. |
| `LEAD_PER_PACKAGE_LIMIT_PER_HOUR` | `3` | Same. |
| `ADMIN_LOGIN_RATE_LIMIT` | `10/minute` | Tighter for production. |
| `CONTACT_EMAIL`, `CONTACT_PHONE` | `info@example.sk`, `+421 …` | Set to your real contact. Shown in PDFs. |
| `AI_PROVIDER`, `DOMAIN_PROVIDER`, `ORSR_PROVIDER`, `TRADEMARK_PROVIDER` | `mock` / `stub` | Leave as stubs for MVP. |
| `SMTP_*` | empty | Leave empty unless you actually want lead-notification emails — the code is a no-op when SMTP isn't configured. |

## Final pre-flight check (on the server)

After saving `.env`:

```bash
cd /srv/cnb
grep -E "^(SECRET_KEY|POSTGRES_PASSWORD|ADMIN_PASSWORD_HASH|ALLOWED_ORIGINS|PUBLIC_BASE_URL|NEXT_PUBLIC_API_URL|NEXT_PUBLIC_PUBLIC_URL)=" .env \
  | awk -F= '{print $1, (length($2)>0 ? "OK" : "MISSING")}'
```

Should print 7 `OK` lines. Any `MISSING` → re-edit `.env`.

```bash
# Confirm no placeholder values leaked through.
grep -iE "(CHANGE_ME|placeholder|todo|tbd|your-key-here)" .env && echo "FAIL — replace placeholders" || echo "OK"
```

Both checks pass → proceed to AFTERNOON_RUNBOOK.md Phase 2.

## Things you must never do

- Commit a filled `.env`. Always run `git status` after editing.
- Reuse production secrets on staging. Every value here should be
  staging-specific.
- Set `SECRET_KEY` to anything you've used before; rotating it
  invalidates every existing JWT.
- Hand-edit `DATABASE_URL`. The prod compose builds it from the
  `POSTGRES_*` triple.
- Leave any `:?`-enforced variable empty — compose will refuse to
  start with a clear error naming the missing variable.
