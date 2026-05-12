# QA tests (Playwright)

Automated end-to-end suite for the manual QA in
[FINAL_STAGING_DEPLOY.md §G and §H](FINAL_STAGING_DEPLOY.md). Once the
stack is up and reachable, one command runs all 18 tests and prints a
pass/fail report.

Lives in `qa/` — a separate npm workspace; not shipped in any
production image.

## What it covers

| Spec | Rows |
|---|---|
| `tests/public.spec.ts` | G1–G8, G14 (homepage / marketplace / category / detail / lead form / PDF / console errors) |
| `tests/admin.spec.ts` | G9–G11 (login / packages list shows Slug column / Preview-landing link) |
| `tests/status-states.spec.ts` | G12, G13 (reserved + sold unavailable copy) |
| `tests/api.spec.ts` | H1–H5 (`/health`, listing, detail, lead 201, lead 409 for reserved) |

## Install

One-time, on the machine that will run the tests:

```bash
cd qa
npm install
npx playwright install --with-deps chromium
```

Total install is ~250 MB (Chromium + driver). Only `chromium` is
installed; if you also want WebKit / Firefox, add them to `npx
playwright install`.

## Environment variables

| Var | Default | Used by |
|---|---|---|
| `QA_PUBLIC_URL` | `http://localhost:3000` | every public-site test |
| `QA_ADMIN_URL` | `http://localhost:3001` | admin spec |
| `QA_API_URL` | `http://localhost:8000` | API spec + helpers |
| `QA_ADMIN_USERNAME` | `admin` | admin + status-flip specs |
| `QA_ADMIN_PASSWORD` | *(empty)* | admin + status-flip specs — tests **skip** when empty |
| `QA_DETAIL_SLUG` | `bioma-sro` | detail / lead / G14 tests |
| `QA_FLIP_SLUG` | `zenora-sro` | status-flip tests only |

> Tests must never require a **production** admin password. For local
> dev use the value you set in `.env`. For staging use the dedicated
> staging admin password — **not** any prod credential.

## Run against the dev compose (localhost)

```bash
docker compose up -d           # in the repo root, first
cd qa
QA_ADMIN_PASSWORD='<your dev admin password>' \
  npm test
```

Without `QA_ADMIN_PASSWORD`, the admin + status-flip specs skip with a
clear message and the public/API specs still run (12 of 18 tests).

## Run against staging

```bash
cd qa
QA_PUBLIC_URL=https://staging.example.sk \
QA_ADMIN_URL=https://admin.staging.example.sk \
QA_API_URL=https://api.staging.example.sk \
QA_ADMIN_USERNAME=admin \
QA_ADMIN_PASSWORD='<staging admin password>' \
  npm test
```

Open the HTML report after the run:

```bash
npm run report
```

The report opens at `http://localhost:9323` and includes a trace per
failed test (screenshots, network, console).

## Run a subset

```bash
npm run test:public   # only G1–G8 + G14
npm run test:admin    # G9–G13 (requires QA_ADMIN_PASSWORD)
npm run test:api      # H1–H5
```

## Assumptions tests rely on

1. **`QA_DETAIL_SLUG` (default `bioma-sro`) is a *published* package on
   the target stack.** Used by G4, G5, G6, G8, G14, H3, H4. The default
   matches the seed shipped in `backend/seed/seed_packages.py` after
   the slug fix (GAP-1). If your staging seeded different slugs (e.g.
   re-renamed packages, custom seed), set this to a real slug.
2. **`QA_FLIP_SLUG` (default `zenora-sro`) is a *published* package
   the test is allowed to temporarily flip to reserved/sold.** Used by
   G12, G13, H5. The status is restored to its original value in a
   `finally` block — if you ^C in the middle of a run, un-stick the
   package via admin. We pick ZENORA on purpose so the test never
   touches BIOMA (which the lead-submission tests use).
3. **Lead throttle (`LEAD_PER_PACKAGE_LIMIT_PER_HOUR=3`).** H4 + G6
   each submit one lead to `QA_DETAIL_SLUG`. After three runs from the
   same IP within an hour the fourth gets 429; H4 marks the test as
   `skipped` with a message. Re-run from a different IP or wait an
   hour. The DB-level throttle is intentional and we don't disable it.

## Caveats

- **Tests have side effects.** A successful run inserts a real `Lead`
  row (G6 + H4) and may flip `QA_FLIP_SLUG`'s status (G12, G13, H5).
  Treat the staging DB as scratch space; never point this suite at
  production data.
- **Single worker.** Playwright runs with `workers: 1` so the
  status-flip spec doesn't race against other specs hitting the same
  package. Don't change this without re-thinking the cleanup paths.
- **Browser scope.** Only Chromium is installed by default. WebKit /
  Firefox would catch a few extra rendering edge cases; add them if
  Slovak-diacritic fonts ever regress.
- **G14 console check.** Treats every `console.error` as a failure on
  the four main public pages. Next.js sometimes emits *informational*
  errors in dev mode (`Fast Refresh had to perform a full reload`).
  Run against the prod build (or staging) to avoid the noise — that's
  the supported target.

## Files

```
qa/
├── package.json
├── playwright.config.ts
├── tsconfig.json
├── .gitignore
├── helpers/
│   └── admin.ts
└── tests/
    ├── api.spec.ts
    ├── public.spec.ts
    ├── admin.spec.ts
    └── status-states.spec.ts
```
