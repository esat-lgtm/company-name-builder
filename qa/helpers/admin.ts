import type { APIRequestContext, Page } from "@playwright/test";

import { ADMIN_PASSWORD, ADMIN_USERNAME, API_URL } from "../playwright.config";

/**
 * POST /api/admin/login → returns the bearer JWT.
 *
 * Used by admin/status-flip specs that need an authenticated API call
 * (PATCH /api/admin/packages/{id}). The token is also acceptable as a
 * value for the admin frontend's localStorage key `cnb_admin_token`.
 */
export async function loginAdmin(request: APIRequestContext): Promise<string> {
  if (!ADMIN_PASSWORD) {
    throw new Error("QA_ADMIN_PASSWORD is not set — cannot log in.");
  }
  const res = await request.post(`${API_URL}/api/admin/login`, {
    data: { username: ADMIN_USERNAME, password: ADMIN_PASSWORD },
  });
  if (!res.ok()) {
    throw new Error(`Admin login failed: ${res.status()} ${await res.text()}`);
  }
  const body = (await res.json()) as { access_token: string };
  return body.access_token;
}

/**
 * Pre-seed `localStorage` with a JWT so admin pages load already logged in.
 * Must be called BEFORE the page navigates.
 */
export async function preauthAdminPage(page: Page, token: string): Promise<void> {
  await page.addInitScript((t) => {
    window.localStorage.setItem("cnb_admin_token", t);
  }, token);
}

/**
 * Patch a package's status via the admin API. Used by status-states tests.
 */
export async function setPackageStatus(
  request: APIRequestContext,
  token: string,
  packageId: number,
  status: "draft" | "published" | "reserved" | "sold" | "paused",
): Promise<void> {
  const res = await request.patch(`${API_URL}/api/admin/packages/${packageId}`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { status },
  });
  if (!res.ok()) {
    throw new Error(`PATCH status=${status} failed: ${res.status()} ${await res.text()}`);
  }
}

/**
 * Resolve a public-detail slug → package_id by hitting the public API.
 */
export async function resolvePackageId(request: APIRequestContext, slug: string): Promise<number> {
  const res = await request.get(`${API_URL}/api/public/packages/${slug}`);
  if (!res.ok()) {
    throw new Error(
      `Cannot resolve slug '${slug}' (HTTP ${res.status()}). ` +
        `Set QA_FLIP_SLUG to a real published slug on your staging.`,
    );
  }
  const body = (await res.json()) as { id: number };
  return body.id;
}
