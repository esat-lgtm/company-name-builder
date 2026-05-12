import { defineConfig, devices } from "@playwright/test";

/**
 * Playwright config for the staging-deploy QA suite.
 *
 * Targets are picked up from env vars; defaults work against the dev
 * compose (docker-compose.yml). See QA_TESTS.md for the staging values.
 *
 *   QA_PUBLIC_URL     http://localhost:3000
 *   QA_ADMIN_URL      http://localhost:3001
 *   QA_API_URL        http://localhost:8000
 *   QA_ADMIN_USERNAME admin
 *   QA_ADMIN_PASSWORD  (empty by default — admin/status-flip tests skip when unset)
 *
 *   QA_DETAIL_SLUG    bioma-sro   (canonical seeded slug used by detail/lead tests)
 *   QA_FLIP_SLUG      zenora-sro  (package the status-states test temporarily flips)
 *
 * Single worker on purpose: the status-states spec mutates real package
 * state (status: published → reserved → published, etc.) so we must not
 * race against other specs touching the same DB.
 */

export const PUBLIC_URL = process.env.QA_PUBLIC_URL ?? "http://localhost:3000";
export const ADMIN_URL = process.env.QA_ADMIN_URL ?? "http://localhost:3001";
export const API_URL = process.env.QA_API_URL ?? "http://localhost:8000";
export const ADMIN_USERNAME = process.env.QA_ADMIN_USERNAME ?? "admin";
export const ADMIN_PASSWORD = process.env.QA_ADMIN_PASSWORD ?? "";

export const DETAIL_SLUG = process.env.QA_DETAIL_SLUG ?? "bioma-sro";
export const FLIP_SLUG = process.env.QA_FLIP_SLUG ?? "zenora-sro";

export default defineConfig({
  testDir: "./tests",
  timeout: 30_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: PUBLIC_URL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 10_000,
    navigationTimeout: 20_000,
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
