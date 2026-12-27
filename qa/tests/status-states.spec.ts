/**
 * FINAL_STAGING_DEPLOY.md §G — reserved/sold unavailable state (G12, G13).
 *
 * These tests mutate real package state (status → reserved / sold and
 * back to its original value). They run with `workers: 1` (set in
 * playwright.config.ts) and always reset in a `finally` block. If you
 * ^C in the middle of a run a `QA_FLIP_SLUG` package can be left in
 * reserved/sold state — un-stick it via admin.
 *
 * Assumption: QA_FLIP_SLUG (default `zenora-sro`) is a `published`
 * package on the target staging. The slug must be publicly reachable —
 * if it's draft/paused, the test can't see it pre-flip and skips.
 */
import { expect, test } from "@playwright/test";

import {
  loginAdmin,
  resolvePackageId,
  setPackageStatus,
} from "../helpers/admin";
import {
  ADMIN_PASSWORD,
  API_URL,
  FLIP_SLUG,
  PUBLIC_URL,
} from "../playwright.config";

type PkgStatus = "draft" | "published" | "reserved" | "sold" | "paused";

test.describe("§G status-state QA", () => {
  test.skip(
    !ADMIN_PASSWORD,
    "Set QA_ADMIN_PASSWORD to run G12/G13 (they flip package status).",
  );

  for (const { state, badge } of [
    { state: "reserved" as const, badge: /Rezervované/i },
    { state: "sold" as const, badge: /Predané/i },
  ]) {
    test(`G12/G13: ${state} package shows unavailable copy`, async ({
      page,
      request,
    }) => {
      const token = await loginAdmin(request);
      const flipId = await resolvePackageId(request, FLIP_SLUG);

      // Capture the original status so we can restore exactly that (not
      // a hard-coded "published" — the operator might keep test slugs
      // in `draft` between runs).
      const detail = await request.get(
        `${API_URL}/api/public/packages/${FLIP_SLUG}`,
      );
      expect(
        detail.ok(),
        `QA_FLIP_SLUG '${FLIP_SLUG}' must be publicly reachable before the flip`,
      ).toBe(true);
      const originalStatus = ((await detail.json()) as { status: PkgStatus }).status;

      try {
        await setPackageStatus(request, token, flipId, state);

        await page.goto(`${PUBLIC_URL}/nazvy-firiem/${FLIP_SLUG}`);

        // Status badge must be visible.
        await expect(page.getByText(badge).first()).toBeVisible();

        // Lead form area is replaced with the unavailable card. The
        // exact copy lives in LEAD_FORM.unavailable in copy.ts.
        await expect(
          page.getByRole("heading", {
            name: /Tento balík momentálne nie je dostupný/i,
          }),
        ).toBeVisible();
        await expect(
          page.locator("#lead").getByText(/Balík predstavuje návrh názvu pre novú spoločnosť/i),
        ).toBeVisible();
        await expect(
          page.getByRole("link", { name: /Pozrieť ďalšie názvy/i }),
        ).toBeVisible();
      } finally {
        // Always reset, even if assertions threw above.
        await setPackageStatus(request, token, flipId, originalStatus);
      }
    });
  }
});
