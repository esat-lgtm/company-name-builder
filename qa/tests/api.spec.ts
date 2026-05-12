/**
 * FINAL_STAGING_DEPLOY.md §H — API QA.
 *
 * No browser involved. Pure HTTP probes via Playwright's `request` fixture.
 */
import { expect, test } from "@playwright/test";

import {
  loginAdmin,
  resolvePackageId,
  setPackageStatus,
} from "../helpers/admin";
import { ADMIN_PASSWORD, API_URL, DETAIL_SLUG, FLIP_SLUG } from "../playwright.config";

test.describe("§H API QA", () => {
  test("H1: /health returns ok", async ({ request }) => {
    const res = await request.get(`${API_URL}/health`);
    expect(res.ok(), `HTTP ${res.status()}`).toBe(true);
    const body = await res.json();
    expect(body.status).toBe("ok");
    expect(body.env).toBeTruthy();
  });

  test("H2: public packages listing returns ≥1 package", async ({ request }) => {
    const res = await request.get(`${API_URL}/api/public/packages?limit=3`);
    expect(res.ok(), `HTTP ${res.status()}`).toBe(true);
    const body = (await res.json()) as Array<Record<string, unknown>>;
    expect(Array.isArray(body)).toBe(true);
    expect(body.length).toBeGreaterThanOrEqual(1);
    // Each item should at least have an id, slug and price.
    expect(body[0]).toHaveProperty("id");
    expect(body[0]).toHaveProperty("slug");
    expect(body[0]).toHaveProperty("price");
  });

  test(`H3: detail endpoint returns '${DETAIL_SLUG}' (assumes seeded)`, async ({
    request,
  }) => {
    const res = await request.get(`${API_URL}/api/public/packages/${DETAIL_SLUG}`);
    expect(
      res.ok(),
      `Detail for '${DETAIL_SLUG}' returned HTTP ${res.status()}. ` +
        `If your staging seeded different slugs, set QA_DETAIL_SLUG.`,
    ).toBe(true);
    const body = (await res.json()) as { slug: string; company_name: string };
    expect(body.slug).toBe(DETAIL_SLUG);
    expect(body.company_name).toBeTruthy();
  });

  test("H4: lead submission for a published package returns 201", async ({
    request,
  }) => {
    const detail = await request
      .get(`${API_URL}/api/public/packages/${DETAIL_SLUG}`)
      .then((r) => r.json());
    const unique = `qa-h4-${Date.now()}@example.sk`;
    const res = await request.post(`${API_URL}/api/public/leads`, {
      data: {
        package_id: detail.id,
        name: "QA H4",
        email: unique,
        gdpr_consent: true,
      },
    });
    // 201 = success. 429 means the per-IP-per-package throttle hit — see
    // QA_TESTS.md for the wait-1-hour caveat.
    if (res.status() === 429) {
      test.skip(
        true,
        "Lead throttle (3/hr per IP+package) was hit — wait an hour or " +
          "use a different QA_DETAIL_SLUG to re-run.",
      );
    }
    expect(res.status(), await res.text()).toBe(201);
  });

  test("H5: lead submission for a reserved package returns 409", async ({
    request,
  }) => {
    test.skip(
      !ADMIN_PASSWORD,
      "Set QA_ADMIN_PASSWORD to run this test (it flips a package's " +
        "status via the admin API).",
    );

    const token = await loginAdmin(request);
    const flipId = await resolvePackageId(request, FLIP_SLUG);

    try {
      await setPackageStatus(request, token, flipId, "reserved");

      const res = await request.post(`${API_URL}/api/public/leads`, {
        data: {
          package_id: flipId,
          name: "QA H5",
          email: `qa-h5-${Date.now()}@example.sk`,
          gdpr_consent: true,
        },
      });
      expect(res.status(), await res.text()).toBe(409);
    } finally {
      await setPackageStatus(request, token, flipId, "published");
    }
  });
});
