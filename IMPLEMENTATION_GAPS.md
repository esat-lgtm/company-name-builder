# Implementation gaps

Discrepancies between the QA expectations in `STAGING_QA.md` /
`DOCKER_TEST.md` and the actual code.

> Status legend: ✅ resolved · 🟡 doc-only recommendation · ☐ open

---

## ✅ GAP-1 — Slug format included a hyphenated `s.r.o.` suffix

**Resolved** on 2026-05-12.

`_build_slug` in [backend/app/services/packages.py](backend/app/services/packages.py)
now strips dots from its input before calling `python-slugify`:

```python
def _build_slug(db, base, ignore_id=None):
    base = base.replace(".", "")
    root = slugify(base) or "balik"
    ...
```

Result: `slugify("BIOMA-s.r.o.".replace(".", "")) == "bioma-sro"`.

**Migration safety.** Existing rows keep their stored slug (the column
is written once at create-time and never recomputed). Only newly
inserted packages get the new format. On a fresh staging deploy every
seeded slug is `<name>-sro`. On an existing production DB no URL breaks.

**Test.** `tests/test_packages_api.py::test_create_and_get_package` now
asserts the canonical `testora-sro` slug; the fallback that used to
guess at the slug in `test_public_rendering_returns_required_fields`
was removed — the canonical slug is now strict.

---

## ✅ GAP-2 — `NEXT_PUBLIC_PUBLIC_URL` was not a build arg in admin's prod image

**Resolved** on 2026-05-12.

[admin/Dockerfile](admin/Dockerfile) now declares
`ARG NEXT_PUBLIC_PUBLIC_URL` and exports it as `ENV` before
`npm run build`, so the value is inlined into the client bundle
alongside `NEXT_PUBLIC_API_URL`.

[docker-compose.prod.yml](docker-compose.prod.yml) passes the variable
through with `:?` enforcement — the prod compose now refuses to start
if `NEXT_PUBLIC_PUBLIC_URL` is missing.

Public-site's Dockerfile is intentionally left unchanged: the variable
is only used server-side there (inside `generateMetadata`), where
`process.env` is read at request time and a build arg is unnecessary.

---

## ✅ GAP-3 — Lead API accepted submissions for `reserved` packages

**Resolved** on 2026-05-12.

[backend/app/routers/leads.py::submit_lead](backend/app/routers/leads.py)
now blocks all four non-published statuses (`sold`, `reserved`,
`draft`, `paused`). The set matches the public detail page's `blocked`
flag in `public-site/app/nazvy-firiem/[slug]/page.tsx` plus the two
states that never reach the UI.

**Test.** New parametrized
`tests/test_leads.py::test_lead_blocked_for_non_published_statuses`
enumerates all four statuses and asserts each returns 409.

---

## ✅ GAP-4 — Admin packages list didn't surface the slug

**Resolved** on 2026-05-12.

[admin/app/packages/page.tsx](admin/app/packages/page.tsx) now renders
a `Slug` column between *Company name* and *Domain*, in a small
monospace style.

---

## 🟡 GAP-5 — No image-version pin / build metadata

**Doc-only recommendation** added on 2026-05-12.

[PRODUCTION_CHECKLIST.md §4](PRODUCTION_CHECKLIST.md) now ends the
**Build** step with a small *Tag the build for rollback* block:

```bash
TAG=$(git rev-parse --short HEAD)
docker tag cnb-backend:prod      cnb-backend:$TAG
docker tag cnb-admin:prod        cnb-admin:$TAG
docker tag cnb-public-site:prod  cnb-public-site:$TAG
```

Operators run this manually after a successful build. There is no CI
in this repo to automate it; if CI is added later, the same `docker
tag` calls go into the post-build step. Keeping it manual avoids
overbuilding the deploy process for an MVP.

§12 Rollback continues to reference `cnb-backend:previous` for the
single-step `previous → prod` flip; the new `:<sha>` tags give longer
history for any rollback further back than one deploy.

---

## Summary

| Gap | Status | Original priority |
|---|---|---|
| GAP-1 | ✅ resolved | Medium |
| GAP-2 | ✅ resolved | Medium |
| GAP-3 | ✅ resolved | Low-Medium |
| GAP-4 | ✅ resolved | Low |
| GAP-5 | 🟡 doc-only recommendation | Low |

No open gaps. Re-open this file the next time `STAGING_QA.md` or
`DOCKER_TEST.md` makes a claim that doesn't match the running code.
