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

export async function listPackages(params: Record<string, string> = {}): Promise<Package[]> {
  const qs = new URLSearchParams(params).toString();
  const res = await fetch(`${API_URL}/api/public/packages${qs ? `?${qs}` : ""}`, { next: { revalidate: 30 } });
  if (!res.ok) return [];
  return res.json();
}

export async function getPackage(slug: string): Promise<Package | null> {
  const res = await fetch(`${API_URL}/api/public/packages/${slug}`, { next: { revalidate: 30 } });
  if (!res.ok) return null;
  return res.json();
}

// Slovak label map now lives in lib/copy.ts. Re-exported here so existing
// imports keep working.
export { CATEGORY_LABELS } from "@/lib/copy";
