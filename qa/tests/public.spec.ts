/**
 * FINAL_STAGING_DEPLOY.md §G — public-site browser QA (rows G1–G8, G14).
 *
 * Admin-touching rows (G9–G13) live in admin.spec.ts + status-states.spec.ts.
 */
import { expect, test, type ConsoleMessage } from "@playwright/test";

import { API_URL, DETAIL_SLUG, PUBLIC_URL } from "../playwright.config";

test.describe("§G public-site browser QA", () => {
  test("G1: homepage renders Slovak hero + cards + footer", async ({ page }) => {
    await page.goto(`${PUBLIC_URL}/`);
    // Hero — see public-site/lib/copy.ts → HOME.hero.headline
    await expect(
      page.getByRole("heading", { level: 1, name: /Pripravené názvy a brand koncepty/i }),
    ).toBeVisible();
    // Marketplace CTA exists
    await expect(
      page.getByRole("link", { name: /Prezrieť marketplace/i }),
    ).toBeVisible();
    // Footer disclaimer
    await expect(page.getByText(/Obchodnom registri SR/i).first()).toBeVisible();
  });

  test("G2: marketplace shows LegalBanner + ≥1 card", async ({ page }) => {
    await page.goto(`${PUBLIC_URL}/nazvy-firiem`);
    await expect(
      page.getByRole("heading", { name: /Marketplace názvov spoločností/i }),
    ).toBeVisible();
    // LegalBanner copy lives in copy.ts → LEGAL_NOTE_SHORT
    await expect(
      page.getByText(/Predbežné posúdenie, nie garantovaná dostupnosť/i),
    ).toBeVisible();
    // At least one package card (fresh seed = 22). We assert ≥1 so the
    // test doesn't break if a staging operator soft-deleted some.
    const cards = page.getByRole("link", { name: /Pozrieť balík/i });
    await expect.poll(async () => cards.count()).toBeGreaterThan(0);
  });

  test("G3: category page (eko-bio) shows LegalBanner + cards", async ({
    page,
  }) => {
    await page.goto(`${PUBLIC_URL}/kategoria/eko-bio`);
    await expect(
      page.getByRole("heading", { level: 1, name: /Eko a bio/i }),
    ).toBeVisible();
    await expect(
      page.getByText(/Predbežné posúdenie, nie garantovaná dostupnosť/i),
    ).toBeVisible();
    const cards = page.getByRole("link", { name: /Pozrieť balík/i });
    await expect.poll(async () => cards.count()).toBeGreaterThan(0);
  });

  test(`G4: detail page /${DETAIL_SLUG} renders all sections`, async ({
    page,
  }) => {
    await page.goto(`${PUBLIC_URL}/nazvy-firiem/${DETAIL_SLUG}`);
    // Hero must have the company name as h1; we don't hard-code BIOMA so
    // this works after re-seed under a different slug too.
    await expect(page.locator("h1")).toBeVisible();
    // Every section heading from PACKAGE_DETAIL.sections in copy.ts —
    // checked as a single set so the test reports all missing at once.
    const expected = [
      "Brand koncept",
      "Doména a brand koncept",
      "Vizuálna identita",
      "Čo balík obsahuje",
      "Predbežné posúdenie a právne upozornenie",
    ];
    for (const heading of expected) {
      await expect(
        page.getByRole("heading", { name: heading, exact: true }),
      ).toBeVisible();
    }
  });

  test("G5: lead form shows the legal note", async ({ page }) => {
    await page.goto(`${PUBLIC_URL}/nazvy-firiem/${DETAIL_SLUG}#lead`);
    // LEAD_FORM.legalNote in copy.ts. Substring is enough.
    await expect(
      page
        .getByText(/Tento balík je návrh názvu pre novú spoločnosť.*predbežné posúdenie/i)
        .first(),
    ).toBeVisible();
    // GDPR line
    await expect(page.getByText(/Súhlasím so spracovaním/i)).toBeVisible();
  });

  test("G6 + G7: lead submit shows thank-you", async ({ page }) => {
    await page.goto(`${PUBLIC_URL}/nazvy-firiem/${DETAIL_SLUG}#lead`);
    await page.getByLabel(/Meno a priezvisko/i).fill("QA G6");
    await page
      .getByLabel(/E-mail/i)
      .fill(`qa-g6-${Date.now()}@example.sk`);
    await page.getByRole("checkbox").check();
    await page.getByRole("button", { name: /Odoslať záujem/i }).click();
    // Thank-you content from LEAD_FORM.thankYou
    await expect(
      page.getByRole("heading", { name: /Ďakujeme za záujem/i }),
    ).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(/Vašu správu sme prijali/i)).toBeVisible();
    // The reminder explicitly restates the mandated phrasing
    await expect(page.locator("#lead").getByText(/Obchodnom registri SR/i)).toBeVisible();
  });

  test("G8: PDF link works (HTTP 200 + content-type application/pdf)", async ({
    page,
    request,
  }) => {
    await page.goto(`${PUBLIC_URL}/nazvy-firiem/${DETAIL_SLUG}`);
    const pdfLink = page.getByRole("link", {
      name: /Stiahnuť prezentáciu/i,
    });
    await expect(pdfLink).toBeVisible();
    const href = await pdfLink.getAttribute("href");
    expect(href, "PDF link href").toBeTruthy();

    // Resolve relative hrefs against the API origin.
    const url = href!.startsWith("http") ? href! : `${API_URL}${href}`;
    const res = await request.get(url);
    expect(res.status()).toBe(200);
    const ct = res.headers()["content-type"] ?? "";
    expect(ct.toLowerCase()).toContain("pdf");
    // Body must be at least a sensible size — empty 200s would slip past.
    const buf = await res.body();
    expect(buf.length).toBeGreaterThan(2_000);
  });

  test("G14: no console errors on the four main public pages", async ({
    page,
  }) => {
    const errors: string[] = [];
    const collect = (msg: ConsoleMessage) => {
      if (msg.type() === "error") {
        errors.push(`[${page.url()}] console.error: ${msg.text()}`);
      }
    };
    page.on("console", collect);
    page.on("pageerror", (err) => {
      errors.push(`[${page.url()}] pageerror: ${err.message}`);
    });
    const paths = [
      "/",
      "/nazvy-firiem",
      "/kategoria/eko-bio",
      `/nazvy-firiem/${DETAIL_SLUG}`,
    ];
    for (const p of paths) {
      await page.goto(`${PUBLIC_URL}${p}`);
      // Give async chunks / hydration a beat to emit anything broken.
      await page.waitForLoadState("networkidle").catch(() => {
        /* dynamic pages may never reach idle — that's fine */
      });
    }
    expect(errors, errors.join("\n")).toEqual([]);
  });
});
