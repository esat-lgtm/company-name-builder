# Staging deployment validation

Step-by-step QA for a real Hetzner + Cloudflare **staging** deploy of
Company Name Builder.

This document is meant to be worked through top-to-bottom on a fresh
server in one sitting (~60 minutes). Every section ends with one or more
rows for the [pass/fail table at the bottom](#15-passfail-summary).

Domains in this guide are placeholders — substitute your real staging
hostnames everywhere you see `staging.example.sk`, `admin.staging.example.sk`,
`api.staging.example.sk`.

---

## 1. Server prerequisites

### 1.1 Ubuntu

```bash
lsb_release -a
```

Expected: `Ubuntu 24.04 LTS` (22.04 LTS also acceptable). Stop and rebuild
the host with a different image if anything else.

### 1.2 Install Docker + Compose plugin

Use Docker's official install script — the version in the Ubuntu archive
is too old and the snap version interacts badly with `docker compose`.

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
# Log out and back in so the group takes effect.
exit
```

After re-login:

```bash
docker --version           # Expected: Docker version 27.x or newer
docker compose version     # Expected: Docker Compose version v2.x
```

### 1.3 Firewall

Only HTTP / HTTPS plus your SSH port should be reachable from the
internet. Postgres, Redis, backend, admin and public-site stay on the
internal Docker network.

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
sudo ufw status numbered
```

Expected output ends with `Status: active` and exactly three allow rules.

### 1.4 Clone the repo

```bash
sudo mkdir -p /srv && sudo chown $USER:$USER /srv
git clone https://github.com/<your-org>/company-name-builder.git /srv/cnb
cd /srv/cnb
```

### 1.5 Create `.env`

```bash
cp .env.production.example .env
nano .env
```

Required to fill (the prod compose **refuses to start** without these):

- `SECRET_KEY` — `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- `ADMIN_PASSWORD_HASH` — generated in step 2.2 below (leave blank for now)
- `ALLOWED_ORIGINS` — comma-separated: `https://staging.example.sk,https://admin.staging.example.sk`
- `PUBLIC_BASE_URL=https://staging.example.sk`
- `NEXT_PUBLIC_API_URL=https://api.staging.example.sk`
- `NEXT_PUBLIC_PUBLIC_URL=https://staging.example.sk`
- `ENVIRONMENT=production`

Every placeholder containing `CHANGE_ME` / `change-me` / `placeholder` is
blocked by the backend's `_INSECURE_VALUES` check at startup.

---

## 2. Deployment

### 2.1 Build

```bash
docker compose -f docker-compose.prod.yml build
```

Expected (tail):

```
 => => writing image sha256:... for cnb-backend
 => => writing image sha256:... for cnb-admin
 => => writing image sha256:... for cnb-public-site
```

Cold build takes ~5–8 minutes (Python deps + `next build` for both
frontends with the real `NEXT_PUBLIC_API_URL` baked into the JS bundles).

### 2.2 Generate the admin password hash

```bash
docker compose -f docker-compose.prod.yml run --rm backend \
    python -m app.scripts.hash_password
```

Paste the printed hash into `.env` as `ADMIN_PASSWORD_HASH=$2b$...`.

### 2.3 Bring the stack up

```bash
docker compose -f docker-compose.prod.yml up -d
```

Wait ~60 seconds for migrations + Next.js startup, then:

```bash
docker compose -f docker-compose.prod.yml ps
```

Expected: six services, all `Up (healthy)`, **PORTS column empty** for
every service (no host ports bound).

```
NAME                     STATUS              PORTS
cnb-postgres-1           Up X (healthy)
cnb-redis-1              Up X (healthy)
cnb-backend-1            Up X (healthy)
cnb-worker-1             Up X (healthy)
cnb-admin-1              Up X (healthy)
cnb-public-site-1        Up X (healthy)
```

### 2.4 Inspect backend logs

```bash
docker compose -f docker-compose.prod.yml logs -f backend
```

Look for the full happy-path sequence:

```
backend-1 | [start] running alembic migrations…
backend-1 | INFO  [alembic.runtime.migration] Running upgrade  -> 0001
backend-1 | INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0002
backend-1 | INFO  [alembic.runtime.migration] Running upgrade 0002 -> 0003
backend-1 | [start] alembic OK
backend-1 | [start] running seed (idempotent)…
backend-1 | [seed] created 22 package(s); total in DB: 22
backend-1 | [start] seed OK
backend-1 | [start] starting uvicorn on :8000
backend-1 | INFO:     Application startup complete.
```

Ctrl+C to detach.

### 2.5 Confirm Alembic state

```bash
docker compose -f docker-compose.prod.yml exec backend alembic current
```

Expected: `0003 (head)`.

### 2.6 Run tests inside the production image

```bash
docker compose -f docker-compose.prod.yml exec backend pytest
```

Expected: **35 passed, 1 skipped**.

The single skip is `test_copy_module_carries_legal_wording` because the
backend image doesn't contain `public-site/lib/copy.ts` — that file is
covered by the host-side pytest run instead. The Slovak-diacritic PDF
test (`test_pdf_contains_required_wording`) *does* run because
`fonts-dejavu-core` is installed in the image.

---

## 3. Reverse proxy (Caddy)

The prod compose creates a named network `cnb-net`. Attach Caddy to it:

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

Verify Caddy started:

```bash
docker logs caddy --tail 20
```

Expected: no errors. Caddy will provision Let's Encrypt certs for all
three hostnames on first request (a few seconds).

### 3.1 Verify exposure

```bash
docker compose -f docker-compose.prod.yml ps --format "table {{.Name}}\t{{.Ports}}"
docker ps --filter name=caddy --format "table {{.Names}}\t{{.Ports}}"
```

Expected: only `caddy` has `0.0.0.0:80->80/tcp, 0.0.0.0:443->443/tcp`. No
other container has any public port.

---

## 4. Cloudflare

### 4.1 DNS records

In the Cloudflare dashboard, on the zone for your real domain, add three
A records pointing at the Hetzner public IP:

| Type | Name | Content | Proxy status |
|---|---|---|---|
| A | `staging` | `<hetzner-ipv4>` | (your choice — see 4.2) |
| A | `admin.staging` | `<hetzner-ipv4>` | (your choice — see 4.2) |
| A | `api.staging` | `<hetzner-ipv4>` | (your choice — see 4.2) |

### 4.2 Proxy mode (orange vs. grey cloud)

Pick **one** and stick with it.

**DNS-only (grey cloud)** — recommended for staging. Caddy serves Let's
Encrypt directly. Real client IPs arrive in `X-Forwarded-For` from Caddy.
No special configuration needed.

**Proxied (orange cloud)** — Cloudflare terminates TLS and re-encrypts to
Caddy. Set SSL mode to **Full (strict)** in Cloudflare ▸ SSL/TLS so
Cloudflare requires a valid cert from Caddy. The real client IP arrives
in `CF-Connecting-IP`; `X-Forwarded-For` is *also* populated. See section
7 in `PRODUCTION_CHECKLIST.md` for the Caddyfile snippet that promotes
`CF-Connecting-IP` into `X-Forwarded-For`.

### 4.3 Confirm DNS + real-IP flow

From a workstation that is **not** on the Hetzner host:

```bash
dig +short staging.example.sk
# Expected: either the Hetzner IPv4 (grey cloud) or a Cloudflare anycast
# address (orange cloud).

curl -sI https://staging.example.sk/ | head -5
# Expected: HTTP/2 200, server: Caddy (grey cloud) or server: cloudflare
# (orange cloud).
```

To confirm real-IP propagation, hit the API health endpoint from a known
IP and grep the backend logs:

```bash
# From the workstation (your IP)
curl -sI https://api.staging.example.sk/health
# On the server
docker compose -f docker-compose.prod.yml logs backend --tail 30 | grep "GET /health"
```

The log line should include your workstation's IP, not Cloudflare's or
Caddy's. If you see a private Docker IP or Cloudflare's IP, `client_ip()`
isn't reading the proxy header correctly.

---

## 5. Browser QA

Open each URL in a clean browser tab. Compare against the *expected*
column at the bottom of this document.

| URL | Look for |
|---|---|
| `https://staging.example.sk/` | Slovak hero ("Pripravené názvy a brand koncepty…"), three CTA buttons, three sample package cards below. Footer disclaimer about Obchodný register. |
| `https://staging.example.sk/nazvy-firiem` | LegalBanner ("Predbežné posúdenie, nie garantovaná dostupnosť…") right under the heading. **22 package cards.** Filter form works. |
| `https://staging.example.sk/kategoria/eko-bio` | LegalBanner present. Subtitle starts with "Prirodzene znejúce názvy…". 4 cards (BIOMA, NATURAQ, FRESHIO, BIOSAN). |
| `https://staging.example.sk/nazvy-firiem/bioma-sro` | Hero shows "BIOMA s.r.o." + "bioma.sk" + slogan + 890 €. All sections present: *Prečo tento koncept funguje*, *Vhodné odvetvia*, *Brand koncept*, *Doména a brand koncept*, *Vizuálna identita* (palette + font + logo prompt), *Čo balík obsahuje*, *Predbežné posúdenie a právne upozornenie*, lead form. |
| Click "Stiahnuť prezentáciu (PDF)" | PDF downloads. Open it. Cover shows "BIOMA s.r.o." + "bioma.sk". Slovak diacritics (š, č, ť, ž, ô, ä) render correctly — **not as squares or boxes**. Last page has the legal disclaimer. |
| Submit lead form at bottom of detail page | Fill name + email + GDPR checkbox. Submit. Page shows "Ďakujeme za záujem." card with the predbežné-posúdenie reminder. No console errors. |
| Trigger sold state | Log into admin (next row). Open BIOMA, set status to `sold`, save. Reload the public page. Hero badge shows "Predané". Lead form area replaced with "Tento balík momentálne nie je dostupný" + "Pozrieť ďalšie názvy". Reset BIOMA back to `published` before moving on. |
| `https://admin.staging.example.sk/login` | Username + password form. Sign in with `ADMIN_USERNAME` from `.env` and the password whose hash you set in step 2.2. Redirects to `/`. |
| `https://admin.staging.example.sk/leads` | Lead list shows the lead submitted above, plus any from your earlier tests. Status dropdown lets you flip `new → contacted → won`. |

> Slugs follow the `<name>-sro` pattern (e.g. `bioma-sro`, `naturaq-sro`).
> `_build_slug` strips dots from the legal suffix before passing it to
> `python-slugify` so `s.r.o.` becomes `sro` (a single token) rather
> than `s-r-o`. The admin packages list shows a `Slug` column for
> reference; you can also navigate via the marketplace card.

Open browser DevTools ▸ Console on each public page; **no red errors**.

---

## 6. Security QA

### 6.1 No host ports except Caddy

```bash
docker ps --format "table {{.Names}}\t{{.Ports}}"
```

Expected: only the `caddy` container shows `0.0.0.0:80->80/tcp` and
`0.0.0.0:443->443/tcp`. Every other row has an empty `PORTS` column.

### 6.2 Admin token / password are not defaults

```bash
docker compose -f docker-compose.prod.yml exec backend python -c \
    "from app.core.config import settings; print('hash set:', bool(settings.ADMIN_PASSWORD_HASH)); print('token set:', bool(settings.ADMIN_API_TOKEN)); print('token len:', len(settings.ADMIN_API_TOKEN))"
```

Expected: `hash set: True`. If `ADMIN_API_TOKEN` is set, `token len: 24`
or more. If both are empty, the backend would not have started in the
first place — `validate_for_runtime` aborts.

### 6.3 No secrets in backend logs

```bash
docker compose -f docker-compose.prod.yml logs backend | \
    grep -iE 'password=|secret=|admin_api_token|admin_password_hash|jwt=' | \
    grep -v 'admin login failed' | grep -v 'token prefix='
```

Expected: empty output. The two grep-excludes account for the two log
messages that **legitimately** include partial auth context (failed
login username and bearer-token prefix). Anything else is a leak.

### 6.4 CORS only allows the configured domains

From any workstation:

```bash
curl -sI -X OPTIONS https://api.staging.example.sk/api/public/packages \
    -H "Origin: https://attacker.example.com" \
    -H "Access-Control-Request-Method: GET"
```

Expected: response contains **no** `Access-Control-Allow-Origin:
https://attacker.example.com` header. Compare with:

```bash
curl -sI -X OPTIONS https://api.staging.example.sk/api/public/packages \
    -H "Origin: https://staging.example.sk" \
    -H "Access-Control-Request-Method: GET"
```

Expected: response includes `Access-Control-Allow-Origin:
https://staging.example.sk`.

### 6.5 Rate limit kicks in on the lead form

```bash
for i in $(seq 1 10); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -X POST https://api.staging.example.sk/api/public/leads \
    -H "Content-Type: application/json" \
    -d '{"package_id":1,"name":"T","email":"t@e.sk","gdpr_consent":true}'
done
```

With the defaults (`LEAD_PER_PACKAGE_LIMIT_PER_HOUR=3`, then
`LEAD_RATE_LIMIT_PER_MIN=5`), expected output is **three `201`s** for the
first three submissions, then **`429`s** for the rest — the DB-level
per-IP-per-package throttle cuts in at the 4th call. If you see ten
`201`s, neither limit is enforced — check `REDIS_URL`, that the backend
can reach `redis:6379`, and that the throttle logic in `_enforce_db_throttles`
is running (look for `429 ... Too many submissions for this package` in
`docker compose logs backend`).

> If BIOMA (`package_id: 1`) is in any non-`published` status (sold /
> reserved / draft / paused), the first responses will be `409`s instead
> of `201`s — the killswitch in `submit_lead` blocks all four. Reset
> BIOMA to `published` first if you want a clean rate-limit test.

---

## 7. Backup QA

### 7.1 Take a snapshot

```bash
cd /srv/cnb
sudo mkdir -p /srv/backups
set -a; source .env; set +a

docker compose -f docker-compose.prod.yml exec -T postgres \
    pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
    | gzip > /srv/backups/cnb-staging-$(date +%F-%H%M).sql.gz
```

### 7.2 Verify the dump file

```bash
ls -lh /srv/backups/cnb-staging-*.sql.gz
```

Expected: file size > 5 KB (a freshly-seeded DB with 22 packages
compresses to roughly 8–15 KB).

```bash
gzip -t /srv/backups/cnb-staging-*.sql.gz && echo "OK gzip integrity"
gunzip -c /srv/backups/cnb-staging-*.sql.gz | head -40
```

Expected: valid gzip; the first 40 lines include a `PostgreSQL database
dump` banner and `CREATE TABLE` / `COPY packages` statements.

### 7.3 Restore dry-run

Don't restore over the live DB. Create a side-by-side database in the
same Postgres container, restore into it, count rows, drop it:

```bash
DUMP=$(ls -t /srv/backups/cnb-staging-*.sql.gz | head -1)

docker compose -f docker-compose.prod.yml exec postgres \
    createdb -U "$POSTGRES_USER" cnb_restore_test

gunzip -c "$DUMP" | docker compose -f docker-compose.prod.yml exec -T postgres \
    psql -U "$POSTGRES_USER" -d cnb_restore_test > /dev/null

docker compose -f docker-compose.prod.yml exec postgres \
    psql -U "$POSTGRES_USER" -d cnb_restore_test -c \
    "SELECT (SELECT count(*) FROM packages) AS packages, \
            (SELECT count(*) FROM leads) AS leads, \
            (SELECT count(*) FROM audit_logs) AS audit;"

docker compose -f docker-compose.prod.yml exec postgres \
    dropdb -U "$POSTGRES_USER" cnb_restore_test
```

Expected: `packages` ≥ 22; `leads` ≥ however many you submitted in
section 5; `audit` ≥ 22 (one `package_created` per seeded row, plus your
status flips and lead submissions).

If those numbers match what you see in admin, the dump is restorable.
Record the elapsed restore time — that's your worst-case RTO.

---

## 8. Final cleanup of test artefacts

Before declaring staging "ready", reset anything you altered during QA:

```bash
# If you flipped BIOMA to sold during step 5, set it back to published
# via the admin UI.

# Clear the test leads you submitted (optional, via SQL):
docker compose -f docker-compose.prod.yml exec postgres \
    psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c \
    "DELETE FROM leads WHERE email = 't@e.sk';"
```

---

## 15. Pass/fail summary

Fill the *Actual* and *Notes* columns as you go.

| # | Item | Expected | Actual | Pass/Fail | Notes |
|---|---|---|---|---|---|
| 1.1 | Ubuntu LTS | 24.04 or 22.04 | | ☐ | |
| 1.2 | Docker + Compose plugin installed | `docker --version` and `docker compose version` both work | | ☐ | |
| 1.3 | UFW active with only 22/80/443 open | `ufw status` shows 3 allow rules + active | | ☐ | |
| 1.4 | Repo cloned to `/srv/cnb` | `cd /srv/cnb && ls docker-compose.prod.yml` succeeds | | ☐ | |
| 1.5 | `.env` filled, no placeholder values | Required vars set; no `CHANGE_ME` left | | ☐ | |
| 2.1 | Images built | `cnb-backend:prod`, `cnb-admin:prod`, `cnb-public-site:prod` exist | | ☐ | |
| 2.2 | Admin password hash generated | hash starts with `$2b$` | | ☐ | |
| 2.3 | Stack up, all healthy, no PORTS | `docker compose ps` shows 6 services healthy, empty PORTS | | ☐ | |
| 2.4 | Backend log shows alembic 0001→0002→0003 + seed + uvicorn | All three stages logged, no error before uvicorn line | | ☐ | |
| 2.5 | Alembic at head | `alembic current` → `0003 (head)` | | ☐ | |
| 2.6 | pytest in image | `35 passed, 1 skipped` (PDF test runs; copy.ts test skips) | | ☐ | |
| 3.0 | Caddy attached to `cnb-net` and started | `docker logs caddy` clean; ports 80/443 bound | | ☐ | |
| 3.1 | No public ports except Caddy | only `caddy` has ports in `docker ps` | | ☐ | |
| 4.1 | DNS records created for 3 hostnames | `dig +short` returns expected IP for all 3 | | ☐ | |
| 4.2 | Proxy mode chosen + SSL mode set | grey OR (orange + Full strict) | | ☐ | |
| 4.3 | Real client IP propagates to backend logs | log line for `/health` includes the workstation IP | | ☐ | |
| 5.1 | Homepage renders | Slovak hero, three sample cards, footer disclaimer | | ☐ | |
| 5.2 | Marketplace shows 22 packages + LegalBanner | LegalBanner visible; 22 cards | | ☐ | |
| 5.3 | Category page (eko-bio) | LegalBanner + 4 cards | | ☐ | |
| 5.4 | Package detail (BIOMA) | All sections present incl. legal note | | ☐ | |
| 5.5 | PDF download with correct Slovak diacritics | PDF opens; `š č ť ž` render correctly | | ☐ | |
| 5.6 | Lead form submit → thank-you | 201 response, "Ďakujeme za záujem" card | | ☐ | |
| 5.7 | Sold/reserved state on detail page | "Predané" badge + unavailable copy when status=sold | | ☐ | |
| 5.8 | Admin login | username/password → JWT, redirects to dashboard | | ☐ | |
| 5.9 | Admin lead view | Submitted lead listed, status editable | | ☐ | |
| 6.1 | No host ports except Caddy (re-check) | as 3.1 | | ☐ | |
| 6.2 | Admin auth not default | `hash set: True` and/or `token len ≥ 24` | | ☐ | |
| 6.3 | No secrets in logs | filtered grep returns empty | | ☐ | |
| 6.4 | CORS rejects unknown origin | no `Access-Control-Allow-Origin` for attacker domain; present for configured domain | | ☐ | |
| 6.5 | Lead form rate-limited | sees 429 after 5 rapid submits | | ☐ | |
| 7.1 | `pg_dump` produced a non-empty file | size > 5 KB | | ☐ | |
| 7.2 | gzip integrity + plausible content | `gzip -t` OK; head shows pg_dump banner | | ☐ | |
| 7.3 | Restore dry-run reproduces row counts | packages ≥ 22, leads ≥ submitted, audit ≥ 22 | | ☐ | |

### Sign-off

| | Signature | Date |
|---|---|---|
| QA performed by | | |
| Reviewed by | | |

The staging deploy is **ready for production cut-over** only when every
row above is `Pass`. If any row fails, file an issue with the *Actual*
column copied verbatim and stop the cut-over.
