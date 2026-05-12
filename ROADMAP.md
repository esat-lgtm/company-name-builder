# Roadmap

Tracking post-MVP features. Each item lists the existing seam in the codebase
so the work has an obvious starting point.

## Domain & registry integrations

- [ ] **Cloudflare API integration** — auto-provision DNS records when a
      package is sold. Seam: extend `DomainAvailabilityChecker` and add a new
      `DomainProvisioner` interface alongside it.
- [ ] **Automatic domain verification** — periodic Celery job that updates
      `domain_status` against a registrar API.
- [ ] **Live ORSR lookup** — replace `StubCommercialRegisterChecker` with a
      scraper or official API client.
- [ ] **Trademark lookup** — implement `TrademarkChecker` against ÚPV SR / EUIPO.

## AI

- [ ] **Real AI content provider** — wire Anthropic / OpenAI in
      `app/services/ai_generator.py::get_generator`. The mock generator stays
      as the default fallback.
- [ ] **AI logo image generation** — call an image API, store the file under
      `storage/logos/<slug>.png`, expose via a new `logo_path` field.

## Sales / payments

- [ ] **Real payment gateway** — Stripe / GoPay. Add a `payments` table with
      orders and webhook handling.
- [ ] **Reservation system** — explicit "hold for X days" workflow with
      automated release (Celery beat).
- [ ] **Partner portal** for accountants and s.r.o. formation agencies
      (whitelabel listings, revshare).
- [ ] **Marketplace export** — RSS/JSON/Sitemap feeds + handoff to external
      brokers.

## Communications

- [ ] **Email automation** — drip sequences for new leads (Brevo / Postmark).
- [ ] **Lead handoff to CRM** — webhook / Zapier connector.

## Growth

- [ ] **Affiliate partner module** — referral tracking and payouts.
- [ ] **A/B test framework** for package detail pages.

## Hardening

- [ ] Replace static `ADMIN_TOKEN` with proper JWT + per-user accounts.
- [ ] Add Sentry / structured logging.
- [ ] Add CI (lint, tests) for both Python and TypeScript.
- [ ] Add Playwright e2e for the lead flow.

## Not in MVP — explicit non-goals

- We will **not** auto-register companies in the Commercial Register.
- We will **not** auto-transfer domains.
- We will **not** display fabricated social proof or fake company history.
- We will **not** send outbound emails until SMTP is explicitly configured.
- We will **not** call any paid external API directly — every integration goes
  behind the corresponding interface in `app/services/`.
