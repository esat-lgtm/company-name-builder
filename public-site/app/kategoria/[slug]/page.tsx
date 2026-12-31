import CatalogUnavailable from "@/components/CatalogUnavailable";
import { notFound } from "next/navigation";

import LegalBanner from "@/components/LegalBanner";
import PackageCard from "@/components/PackageCard";
import { CATEGORY_LABELS, listPackages } from "@/lib/api";
import { CATEGORY_DESCRIPTIONS, MARKETPLACE, SEO, SITE } from "@/lib/copy";

// Render on every request — see app/page.tsx for the full reason.
export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const label = CATEGORY_LABELS[slug] || slug;
  const description =
    CATEGORY_DESCRIPTIONS[slug] || SEO.categoryFallbackDescription(label);
  return {
    title: SEO.categoryTitle(label, SITE.name),
    description,
  };
}

export default async function CategoryPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const label = CATEGORY_LABELS[slug];
  if (!label) return notFound();
  const packages = await listPackages({ category: slug, limit: "60" });
  if (packages === undefined) return <CatalogUnavailable />;
  const description = CATEGORY_DESCRIPTIONS[slug];

  return (
    <div className="max-w-6xl mx-auto px-6 py-12">
      <h1 className="text-3xl font-bold">{label}</h1>
      {description && <p className="mt-2 text-slate-600 max-w-2xl">{description}</p>}
      <LegalBanner />
      <div className="grid md:grid-cols-3 gap-6 mt-8">
        {packages.map((p) => <PackageCard key={p.id} p={p} />)}
      </div>
      {packages.length === 0 && (
        <p className="mt-8 text-slate-500">{MARKETPLACE.empty}</p>
      )}
    </div>
  );
}
