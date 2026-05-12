# Afternoon runbook — staging deploy

Concise, operational. Follow top-to-bottom. Each step says *where to run*,
*what to expect*, and *what to do if it fails*.

When a step says "stop and paste logs back", copy the **last 80 lines**
of the failing command's output into a message.

---

## Phase 0 — before you start (5 min, on your laptop)

| Step | Where | Command | Expect / on fail |
|---|---|---|---|
| 0.1 | laptop | `ssh deploy@<hetzner-ip> "echo ok"` | prints `ok`. Fail → fix SSH access first. |
| 0.2 | laptop | DNS records exist for `staging.example.sk`, `admin.staging.example.sk`, `api.staging.example.sk` | use `dig +short …` from your laptop. Fail → create them in Cloudflare and wait 1–2 min for propagation. |
| 0.3 | laptop | The .env values are ready (see [ENV_FILLING_GUIDE.md](ENV_FILLING_GUIDE.md)) | If not generated, run `scripts/generate-staging-secrets.sh` (or the `.ps1` version on Windows) first. |

---

## Phase 1 — server prep (10 min, on the Hetzner box)

```bash
ssh deploy@<hetzner-ip>          # all commands below are on the server
```

| Step | Command | Expect | On fail |
|---|---|---|---|
| 1.1 | `lsb_release -a` | Ubuntu 24.04 (or 22.04) | Wrong image → rebuild the box. |
| 1.2 | `docker --version && docker compose version` | docker 27.x · compose v2.x | Not installed → `curl -fsSL https://get.docker.com \| sh`, then `usermod -aG docker $USER`, log out & back in. |
| 1.3 | `sudo ufw status` | `Status: active` with 22 / 80 / 443 | Not configured → `sudo ufw allow OpenSSH && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp && sudo ufw --force enable`. |
| 1.4 | `sudo mkdir -p /srv && sudo chown $USER:$USER /srv && cd /srv && git clone <repo-url> cnb && cd /srv/cnb` | clone succeeds, you're in `/srv/cnb` | Wrong URL or no SSH key → fix and retry. |
| 1.5 | `cp .env.production.example .env && nano .env` | edit + save | Use [ENV_FILLING_GUIDE.md](ENV_FILLING_GUIDE.md). Paste each required value, save, exit. |
| 1.6 | `grep -E "^(SECRET_KEY|POSTGRES_PASSWORD|ADMIN_PASSWORD_HASH|ALLOWED_ORIGINS|PUBLIC_BASE_URL|NEXT_PUBLIC_API_URL|NEXT_PUBLIC_PUBLIC_URL)=" .env \| awk -F= '{print $1}'` | prints 7 names | Any missing → re-edit `.env` and add. |

### .env required values (final check before build)

- [ ] `ENVIRONMENT=production`
- [ ] `SECRET_KEY` — 48+ random chars (`python3 -c "import secrets; print(secrets.token_urlsafe(48))"`)
- [ ] `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- [ ] `ADMIN_USERNAME` and `ADMIN_PASSWORD_HASH` (generated in 2.2)
- [ ] *(optional)* `ADMIN_API_TOKEN` — ≥ 24 chars if set
- [ ] `ALLOWED_ORIGINS=https://staging.example.sk,https://admin.staging.example.sk`
- [ ] `PUBLIC_BASE_URL=https://staging.example.sk`
- [ ] `NEXT_PUBLIC_API_URL=https://api.staging.example.sk`
- [ ] `NEXT_PUBLIC_PUBLIC_URL=https://staging.example.sk`

---

## Phase 2 — build & start (15 min, in `/srv/cnb`)

```bash
cd /srv/cnb
```

| Step | Command | Expect | On fail |
|---|---|---|---|
| 2.1 | `docker compose -f docker-compose.prod.yml build` | three images built; final line per image: `writing image sha256:…` | Build error → paste the **last 80 lines** back. Most common cause: a `:?`-enforced env var still missing from `.env`. |
| 2.2 | `docker compose -f docker-compose.prod.yml run --rm backend python -m app.scripts.hash_password` | type password twice, copy `$2b$…` line into `.env` as `ADMIN_PASSWORD_HASH=` | Hash is `< 60 chars` or doesn't start with `$2b$` → password was too short, redo. |
| 2.3 | `TAG=$(git rev-parse --short HEAD) && docker tag cnb-backend:prod cnb-backend:$TAG && docker tag cnb-admin:prod cnb-admin:$TAG && docker tag cnb-public-site:prod cnb-public-site:$TAG && echo "tagged $TAG"` | prints `tagged <sha>` | Won't fail unless step 2.1 didn't finish. |
| 2.4 | `docker compose -f docker-compose.prod.yml up -d` | `✔ Container … Healthy` for postgres / redis / backend; `✔ Started` for worker / admin / public-site | Container fails to start → `docker compose -f docker-compose.prod.yml logs <service> --tail 80` and paste. |
| 2.5 | wait 60 seconds, then `docker compose -f docker-compose.prod.yml ps` | 6 services, **all `Up X (healthy)`**, **PORTS column empty** | Any service unhealthy → `logs <service> --tail 80` and paste. |
| 2.6 | `docker compose -f docker-compose.prod.yml logs backend --tail 80` | `[start] alembic OK → [start] seed OK → Application startup complete.` plus `Running upgrade  -> 0001 → 0002 → 0003` | If the migration line stops before 0003, stop and paste. |

---

## Phase 3 — in-container verification (5 min, in `/srv/cnb`)

| Step | Command | Expect | On fail |
|---|---|---|---|
| 3.1 | `docker compose -f docker-compose.prod.yml exec backend alembic current` | `0003 (head)` | Anything else → stop and paste. |
| 3.2 | `docker compose -f docker-compose.prod.yml exec backend curl -fsS http://localhost:8000/health` | `{"status":"ok","env":"production"}` | non-200 → stop and paste. |
| 3.3 | `docker compose -f docker-compose.prod.yml exec backend pytest` | `35 passed, 1 skipped` (the one skip is `test_copy_module_carries_legal_wording`) | Any failure → stop and paste the failing test names. |

---

## Phase 4 — Cloudflare + Caddy (10 min)

### Cloudflare checklist

- [ ] A record `staging` → `<hetzner-ip>`
- [ ] A record `admin.staging` → `<hetzner-ip>`
- [ ] A record `api.staging` → `<hetzner-ip>`
- [ ] Proxy status chosen consistently (**grey cloud** for staging unless you have a reason — see FINAL_STAGING_DEPLOY.md §F)
- [ ] If orange cloud → SSL mode set to **Full (strict)**
- [ ] Page rules: `admin.staging.example.sk/*` and `api.staging.example.sk/*` → Cache Level: Bypass

### Caddy attach (still on the Hetzner box)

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

| Step | Command | Expect | On fail |
|---|---|---|---|
| 4.1 | `docker logs caddy --tail 30` | "certificate obtained successfully" for each of the three hostnames (within ~30s) | Stuck → DNS not yet propagated; wait, then `docker restart caddy`. |
| 4.2 | `docker ps --format "table {{.Names}}\t{{.Ports}}"` | **Only `caddy`** shows `0.0.0.0:80->80/tcp` and `0.0.0.0:443->443/tcp`. Six compose services have empty PORTS. | Any other container has public ports → stop and paste. |
| 4.3 | from your laptop: `curl -sI https://staging.example.sk/` | HTTP/2 200, server header `Caddy` (grey cloud) or `cloudflare` (orange) | TLS error → certs still issuing, wait. 502 → public-site container not healthy. |

---

## Phase 5 — Playwright QA (5 min, on your laptop)

```bash
cd /path/to/cnb-repo-on-laptop/qa
npm install                                            # first time only
npx playwright install --with-deps chromium            # first time only
```

Run against staging:

```bash
QA_PUBLIC_URL=https://staging.example.sk \
QA_ADMIN_URL=https://admin.staging.example.sk \
QA_API_URL=https://api.staging.example.sk \
QA_ADMIN_USERNAME=admin \
QA_ADMIN_PASSWORD='<staging admin password>' \
  npm test
```

Or use the helper:

```bash
# bash
QA_ADMIN_PASSWORD='<password>' ./run-staging-template.sh
# powershell
$env:QA_ADMIN_PASSWORD='<password>'; .\run-staging-template.ps1
```

Expected: **18 passed** (or 18 minus any that self-skip on 429 rate
limits). Open the HTML report:

```bash
npm run report
```

### Playwright checklist

- [ ] Run completes within ~3 minutes
- [ ] All 18 tests are `passed` or `skipped` (no `failed`)
- [ ] HTML report saved at `qa/playwright-report/`
- [ ] If any test fails: paste the **test name** + the **error block** from the report

---

## Phase 6 — sign-off (2 min)

- [ ] First backup taken: `set -a; source .env; set +a; docker compose -f docker-compose.prod.yml exec -T postgres pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \| gzip > /srv/backups/cnb-staging-$(date +%F-%H%M).sql.gz`
- [ ] Backup file `> 5 KB` (`ls -lh /srv/backups/`)
- [ ] Nightly cron installed per [PRODUCTION_CHECKLIST.md §9](PRODUCTION_CHECKLIST.md)
- [ ] STAGING_QA.md pass/fail table filled in by hand for the rows Playwright doesn't cover (sign-off block)

---

## "Stop and paste" triggers

Stop the runbook and paste the **last 80 lines** of the failing command's
output back if you hit any of these:

1. Phase 2.1 — `docker compose build` errors
2. Phase 2.4–2.5 — any container is `unhealthy` after 90 seconds
3. Phase 2.6 — alembic doesn't reach `0003`
4. Phase 3.1 — `alembic current` returns anything other than `0003 (head)`
5. Phase 3.3 — pytest has any `failed` row
6. Phase 4.1 — Caddy can't issue certs after 5 minutes
7. Phase 4.2 — any container other than caddy holds host ports
8. Phase 5 — any Playwright test failure

For (1)–(4), include the output of:

```bash
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs backend --tail 80
```
