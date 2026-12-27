import CatalogUnavailable from "@/components/CatalogUnavailable";
import Link from "next/link";

import LegalBanner from "@/components/LegalBanner";
import PackageCard from "@/components/PackageCard";
import { CATEGORY_LABELS, listPackages } from "@/lib/api";
import { MARKETPLACE, SEO, SITE } from "@/lib/copy";

// Render on every request — see app/page.tsx for the full reason.
export const dynamic = "force-dynamic";

export const metadata = {
  title: SEO.marketplaceTitle(SITE.name),
  description: SEO.marketplaceDescription,
};

type Search = { q?: string; price_min?: string; price_max?: string; style?: string; domain_available?: string };

export default async function MarketplacePage({ searchParams: query }: { searchParams: Promise<Search> }) {
  const searchParams = await query;
  const params: Record<string, string> = { limit: "60" };
  if (searchParams.q) params.q = searchParams.q;
  if (searchParams.price_min) params.price_min = searchParams.price_min;
  if (searchParams.price_max) params.price_max = searchParams.price_max;
  if (searchParams.style) params.style = searchParams.style;
  if (searchParams.domain_available) params.domain_available = searchParams.domain_available;

  const packages = await listPackages(params);
  if (packages === undefined) return <CatalogUnavailable />;

  return (
    <div className="max-w-6xl mx-auto px-6 py-12">
      <h1 className="text-3xl font-bold">{MARKETPLACE.title}</h1>
      <p className="mt-2 text-slate-600 max-w-2xl">{MARKETPLACE.intro}</p>
      <LegalBanner />

      <form className="mt-6 flex flex-wrap gap-2" action="/nazvy-firiem">
        <input
          name="q"
          defaultValue={searchParams.q || ""}
          placeholder={MARKETPLACE.filters.search}
          className="border rounded px-3 py-2 flex-1 min-w-[220px]"
        />
        <input
          name="price_min"
          defaultValue={searchParams.price_min || ""}
          placeholder={MARKETPLACE.filters.priceFrom}
          className="border rounded px-3 py-2 w-28"
        />
        <input
          name="price_max"
          defaultValue={searchParams.price_max || ""}
          placeholder={MARKETPLACE.filters.priceTo}
          className="border rounded px-3 py-2 w-28"
        />
        <select name="style" defaultValue={searchParams.style || ""} className="border rounded px-3 py-2">
          <option value="">{MARKETPLACE.filters.style}</option>
          {["modern", "premium", "eco", "tech", "local", "corporate", "playful"].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <label className="flex items-center gap-2 px-3 py-2 border rounded">
          <input
            type="checkbox"
            name="domain_available"
            value="true"
            defaultChecked={searchParams.domain_available === "true"}
          />
          <span className="text-sm">{MARKETPLACE.filters.domainAvailable}</span>
        </label>
        <button className="px-3 py-2 bg-slate-900 text-white rounded">
          {MARKETPLACE.filters.submit}
        </button>
      </form>

      <div className="mt-8 flex flex-wrap gap-2 text-sm">
        {Object.entries(CATEGORY_LABELS).map(([slug, label]) => (
          <Link
            key={slug}
            href={`/kategoria/${slug}`}
            className="px-3 py-1 rounded-full bg-slate-100 hover:bg-slate-200"
          >
            {label}
          </Link>
        ))}
      </div>

      <div className="grid md:grid-cols-3 gap-6 mt-8">
        {packages.map((p) => <PackageCard key={p.id} p={p} />)}
      </div>
      {packages.length === 0 && (
        <p className="mt-8 text-slate-500">{MARKETPLACE.empty}</p>
      )}
    </div>
  );
}
