# Multi-stage so the same Dockerfile serves dev (used by docker-compose.yml)
# and prod (used by docker-compose.prod.yml). See admin/Dockerfile for the
# full rationale — NEXT_PUBLIC_* values are baked at build time.

FROM node:20-alpine AS deps
WORKDIR /app
# Fail the build if the reviewed lock is absent or out of sync.
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

FROM node:20-alpine AS dev
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
EXPOSE 3000
CMD ["npm", "run", "dev"]

FROM node:20-alpine AS prod-builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build

FROM node:20-alpine AS prod
WORKDIR /app
ENV NODE_ENV=production
COPY --from=prod-builder /app/node_modules ./node_modules
COPY --from=prod-builder /app/.next ./.next
COPY --from=prod-builder /app/package.json ./package.json
EXPOSE 3000
CMD ["npm", "run", "start"]
