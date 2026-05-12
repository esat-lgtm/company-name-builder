/**
 * FINAL_STAGING_DEPLOY.md §G — admin browser QA (rows G9–G11).
 *
 * G12/G13 (reserved/sold unavailable state) live in status-states.spec.ts
 * because they mutate package state and need careful cleanup.
 */
import { expect, test } from "@playwright/test";

import { loginAdmin, preauthAdminPage } from "../helpers/admin";
import {
  ADMIN_PASSWORD,
  ADMIN_URL,
  ADMIN_USERNAME,
  API_URL,
  PUBLIC_URL,
} from "../playwright.config";

test.describe("§G admin browser QA", () => {
  test.skip(
    !ADMIN_PASSWORD,
    "Set QA_ADMIN_PASSWORD to run admin tests (G9–G11).",
  );

  test("G9: admin login form accepts valid credentials", async ({ page }) => {
    await page.goto(`${ADMIN_URL}/login`);
    await page.getByLabel(/Username/i).fill(ADMIN_USERNAME);
    await page.getByLabel(/Password/i).fill(ADMIN_PASSWORD);
    await page.getByRole("button", { name: /Sign in/i }).click();
    // After login, the dashboard renders. We don't lean on the URL —
    // Next.js client routes may redirect through several states — so we
    // wait for the dashboard heading instead.
    await expect(page.getByRole("heading", { name: /Dashboard/i })).toBeVisible({
      timeout: 15_000,
    });
    // And the token must actually be in localStorage now.
    const token = await page.evaluate(() =>
      window.localStorage.getItem("cnb_admin_token"),
    );
    expect(token, "JWT should be in localStorage after login").toBeTruthy();
  });

  test("G10: admin packages list shows a Slug column with seeded slugs", async ({
    page,
    request,
  }) => {
    const token = await loginAdmin(request);
    await preauthAdminPage(page, token);
    await page.goto(`${ADMIN_URL}/packages`);

    // Column header
    await expect(
      page.getByRole("columnheader", { name: /^Slug$/i }),
    ).toBeVisible();

    // At least one cell must contain a slug. We match the canonical
    // `-sro` pattern produced by `_build_slug` after the GAP-1 fix.
    const slugCell = page.locator("td", { hasText: /-sro$/ }).first();
    await expect(slugCell).toBeVisible();
  });

  test("G11: Preview landing → link uses NEXT_PUBLIC_PUBLIC_URL", async ({
    page,
    request,
  }) => {
    const token = await loginAdmin(request);
    await preauthAdminPage(page, token);

    // Resolve the first package via the admin API to pick a real id.
    const adminPkgs = await request.get(`${API_URL}/api/admin/packages?limit=1`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    expect(adminPkgs.ok()).toBe(true);
    const [first] = (await adminPkgs.json()) as Array<{ id: number; slug: string }>;
    expect(first, "Admin list should not be empty").toBeTruthy();

    await page.goto(`${ADMIN_URL}/packages/${first.id}`);
    const previewLink = page.getByRole("link", { name: /Preview landing/i });
    await expect(previewLink).toBeVisible();
    const href = await previewLink.getAttribute("href");
    expect(href, "preview href").toBeTruthy();
    // Must point at the real public URL (NEXT_PUBLIC_PUBLIC_URL baked in
    // at build time), not the localhost fallback.
    expect(
      href!.startsWith(PUBLIC_URL.replace(/\/$/, "")),
      `Preview link should start with QA_PUBLIC_URL (${PUBLIC_URL}); got ${href}`,
    ).toBe(true);
    expect(href).toContain(`/nazvy-firiem/${first.slug}`);
  });
});
