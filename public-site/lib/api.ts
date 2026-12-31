// Server-side data fetching helpers.
// In production we point at the in-cluster backend (API_URL); the public-facing
// browser uses NEXT_PUBLIC_API_URL.

export const API_URL = process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const PUBLIC_API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type Package = {
  id: number;
  slug: string;
  company_name: string;
  legal_suffix: string;
  domain_name: string;
  domain_status: string;
  category: string | null;
  style_tags: string[];
  target_industries: string[];
  short_description: string | null;
  business_case: string | null;
  slogan: string | null;
  brand_story: string | null;
  ideal_for: string | null;
  included_assets: string[];
  price: string;
  status: string;
  legal_disclaimer: string | null;
  color_palette: string[];
  font_recommendation: string | null;
  logo_prompt: string | null;
  seo_title: string | null;
  meta_description: string | null;
};

// A failed request must not be presented as an empty catalogue or a missing offer.
function isPackage(value: unknown): value is Package {
  if (!value || typeof value !== "object") return false;
  const item = value as Partial<Package>;
  return Number.isInteger(item.id) && typeof item.slug === "string" && item.slug.length > 0 &&
    typeof item.company_name === "string" && typeof item.domain_name === "string" &&
    typeof item.legal_suffix === "string" && typeof item.domain_status === "string" &&
    typeof item.price === "string" &&
    [item.category, item.short_description, item.business_case, item.slogan, item.brand_story,
      item.ideal_for, item.legal_disclaimer, item.font_recommendation, item.logo_prompt,
      item.seo_title, item.meta_description].every(v => v == null || typeof v === "string") &&
    ["published", "sold", "reserved"].includes(item.status ?? "") &&
    [item.style_tags, item.target_industries, item.color_palette, item.included_assets]
      .every(values => Array.isArray(values) && values.every(v => typeof v === "string"));
}

export async function listPackages(params: Record<string, string> = {}): Promise<Package[] | undefined> {
  const result = await searchPackages(params);
  return result === "invalid-filters" ? undefined : result;
}

export async function searchPackages(
  params: Record<string, string>,
): Promise<Package[] | "invalid-filters" | undefined> {
  const qs = new URLSearchParams(params).toString();
  try {
    const res = await fetch(`${API_URL}/api/public/packages${qs ? `?${qs}` : ""}`, {
      next: { revalidate: 30 }, signal: AbortSignal.timeout(5000),
    });
    if (res.status === 422) return "invalid-filters";
    if (!res.ok) return undefined;
    const items: unknown = await res.json();
    if (!Array.isArray(items)) return undefined;
    const valid = items.filter(isPackage);
    if (valid.length !== items.length) {
      console.warn("Invalid catalogue rows skipped:", items.length - valid.length);
      if (!valid.length) return undefined;
    }
    return valid;
  } catch {
    return undefined;
  }
}

export async function getPackage(slug: string): Promise<Package | null | undefined> {
  try {
    const res = await fetch(`${API_URL}/api/public/packages/${encodeURIComponent(slug)}`, {
      cache: "no-store", signal: AbortSignal.timeout(5000),
    });
    if (res.status === 404) return null;
    if (!res.ok) return undefined;
    const item: unknown = await res.json();
    return isPackage(item) && item.slug === slug ? item : undefined;
  } catch {
    return undefined;
  }
}

// Slovak label map now lives in lib/copy.ts. Re-exported here so existing
// imports keep working.
export { CATEGORY_LABELS } from "@/lib/copy";
