# Multi-stage so the same Dockerfile serves dev (used by docker-compose.yml)
# and prod (used by docker-compose.prod.yml).
#
# Dev:  `docker compose build admin`                       -> target=dev (default)
# Prod: `docker compose -f docker-compose.prod.yml build`  -> target=prod (set in compose)
#
# IMPORTANT: NEXT_PUBLIC_* values are baked into the client bundle at
# `next build` time. The prod compose passes NEXT_PUBLIC_API_URL as a build
# arg here so the production bundle calls the real API host, not localhost.

# ─── deps ──────────────────────────────────────────────────────────────────
FROM node:20-alpine AS deps
WORKDIR /app
# Fail the build if the reviewed lock is absent or out of sync.
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

# ─── dev (default) ─────────────────────────────────────────────────────────
FROM node:20-alpine AS dev
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
EXPOSE 3000
CMD ["npm", "run", "dev"]

# ─── prod-builder ──────────────────────────────────────────────────────────
FROM node:20-alpine AS prod-builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
# Both NEXT_PUBLIC_* vars are baked into the client bundle here.
# - NEXT_PUBLIC_API_URL → admin's API calls reach the right backend.
# - NEXT_PUBLIC_PUBLIC_URL → the "Preview landing →" link on the
#   per-package admin page points at the real public site (without
#   this, the link falls back to http://localhost:3000 because the
#   var is unavailable in the client bundle at runtime).
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ARG NEXT_PUBLIC_PUBLIC_URL=http://localhost:3000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_PUBLIC_URL=$NEXT_PUBLIC_PUBLIC_URL
RUN npm run build

# ─── prod ──────────────────────────────────────────────────────────────────
FROM node:20-alpine AS prod
WORKDIR /app
ENV NODE_ENV=production
COPY --from=prod-builder /app/node_modules ./node_modules
COPY --from=prod-builder /app/.next ./.next
COPY --from=prod-builder /app/package.json ./package.json
EXPOSE 3000
CMD ["npm", "run", "start"]
