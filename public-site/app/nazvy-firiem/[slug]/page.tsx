import { cache } from "react";
import CatalogUnavailable from "@/components/CatalogUnavailable";
import { notFound } from "next/navigation";

import LeadForm from "@/components/LeadForm";
import { CATEGORY_LABELS, PUBLIC_API_URL, getPackage } from "@/lib/api";
import {
  DOMAIN_STATUS_LABELS,
  LEGAL_NOTE_LONG,
  PACKAGE_DETAIL,
  PACKAGE_DETAIL_BODY,
  SEO,
  SITE,
} from "@/lib/copy";

// Render on every request — see app/page.tsx for the full reason.
export const dynamic = "force-dynamic";


// One result per slug and server render, including a timeout or 404.
const loadPackage = cache(getPackage);

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const pkg = await loadPackage(slug);
  if (!pkg) return {};
  const title =
    pkg.seo_title ||
    SEO.packageTitle(pkg.company_name, pkg.legal_suffix, pkg.domain_name);
  const description =
    pkg.meta_description ||
    pkg.short_description ||
    SEO.packageFallbackDescription(pkg.company_name);
  const url = `${process.env.NEXT_PUBLIC_PUBLIC_URL || "http://localhost:3000"}/nazvy-firiem/${pkg.slug}`;
  return {
    title: `${title} | ${SITE.name}`,
    description,
    alternates: { canonical: url },
    openGraph: { title, description, url, type: "website" },
  };
}

export default async function PackageDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const pkg = await loadPackage(slug);
  if (pkg === undefined) return <CatalogUnavailable />;
  if (pkg === null) return notFound();

  const blocked = pkg.status === "sold" || pkg.status === "reserved";
  const categoryLabel = pkg.category ? CATEGORY_LABELS[pkg.category] || pkg.category : null;
  const t = PACKAGE_DETAIL;

  return (
    <article className="max-w-5xl mx-auto px-6 py-12 space-y-12">
      {/* Hero */}
      <section className="rounded-3xl border bg-white shadow-sm overflow-hidden">
        <div className="p-10 grid md:grid-cols-[1fr_auto] gap-8">
          <div>
            {categoryLabel && <div className="text-sm text-slate-500">{categoryLabel}</div>}
            <h1 className="mt-2 text-5xl font-bold">
              {pkg.company_name} {pkg.legal_suffix}
            </h1>
            <p className="mt-3 text-xl text-slate-600">{pkg.domain_name}</p>
            {pkg.slogan && (
              <p className="mt-6 text-lg italic text-slate-700">„{pkg.slogan}“</p>
            )}
          </div>
          <div className="text-right">
            <div className="text-4xl font-bold">{pkg.price} €</div>
            {pkg.status === "sold" && (
              <div className="mt-2 text-red-700 bg-red-50 rounded px-3 py-1 text-sm">
                {t.badgeSold}
              </div>
            )}
            {pkg.status === "reserved" && (
              <div className="mt-2 text-amber-700 bg-amber-50 rounded px-3 py-1 text-sm">
                {t.badgeReserved}
              </div>
            )}
          </div>
        </div>
        <div className="px-10 pb-10 flex flex-wrap gap-3">
          <a
            href="#lead"
            className={`px-5 py-3 rounded-lg font-medium ${
              blocked ? "bg-slate-200 text-slate-500" : "bg-slate-900 text-white"
            }`}
          >
            {t.ctaInquire}
          </a>
          <a
            href={`${PUBLIC_API_URL}/api/public/packages/${pkg.slug}/pdf`}
            target="_blank"
            className="px-5 py-3 rounded-lg border"
          >
            {t.ctaPdf}
          </a>
        </div>
      </section>

      {/* Why this concept works */}
      {pkg.business_case && (
        <Section title={t.sections.why}>
          <p>{pkg.business_case}</p>
        </Section>
      )}

      {/* Suitable industries */}
      {pkg.target_industries?.length > 0 && (
        <Section title={t.sections.industries}>
          <ul className="grid md:grid-cols-2 gap-2 list-disc list-inside text-slate-700">
            {pkg.target_industries.map((i) => <li key={i}>{i}</li>)}
          </ul>
        </Section>
      )}

      {/* Brand concept */}
      {pkg.brand_story && (
        <Section title={t.sections.brand}>
          <p>{pkg.brand_story}</p>
        </Section>
      )}

      {/* Domain + brand concept */}
      <Section title={t.sections.domain}>
        <p>
          <strong>{pkg.domain_name}</strong> — {t.domainStatusLabel.toLowerCase()}: {DOMAIN_STATUS_LABELS[pkg.domain_status] || pkg.domain_status}
        </p>
        <p className="mt-2 text-slate-600 text-sm">
          {PACKAGE_DETAIL_BODY.domainExplainer}
        </p>
      </Section>

      {/* Ideal for */}
      {pkg.ideal_for && (
        <Section title={t.sections.idealFor}>
          <p>{pkg.ideal_for}</p>
        </Section>
      )}

      {/* Visual identity */}
      <Section title={t.sections.visual}>
        <div className="grid md:grid-cols-3 gap-8">
          <div>
            <h4 className="font-semibold mb-3 text-sm uppercase text-slate-500">
              {t.sections.visualPalette}
            </h4>
            <div className="flex gap-2 flex-wrap">
              {(pkg.color_palette || []).map((c) => (
                <div key={c} className="text-center">
                  <div className="w-16 h-16 rounded-lg border" style={{ backgroundColor: c }} />
                  <div className="text-xs font-mono mt-1">{c}</div>
                </div>
              ))}
            </div>
          </div>
          <div>
            <h4 className="font-semibold mb-3 text-sm uppercase text-slate-500">
              {t.sections.visualFont}
            </h4>
            <p>{pkg.font_recommendation || t.fontFallback}</p>
          </div>
          <div>
            <h4 className="font-semibold mb-3 text-sm uppercase text-slate-500">
              {t.sections.visualLogo}
            </h4>
            <p className="text-sm text-slate-700">{pkg.logo_prompt || t.logoFallback}</p>
          </div>
        </div>
      </Section>

      {/* Included */}
      {pkg.included_assets?.length > 0 && (
        <Section title={t.sections.included}>
          <ul className="grid md:grid-cols-2 gap-2 list-disc list-inside text-slate-700">
            {pkg.included_assets.map((i) => <li key={i}>{i}</li>)}
          </ul>
        </Section>
      )}

      {/* Legal note */}
      <section className="rounded-2xl border bg-amber-50 p-6 text-sm text-amber-900">
        <h3 className="font-semibold mb-2">{t.sections.legal}</h3>
        <p>{pkg.legal_disclaimer || LEGAL_NOTE_LONG}</p>
      </section>

      <LeadForm packageId={pkg.id} apiUrl={PUBLIC_API_URL} disabled={blocked} />

      {/* JSON-LD structured data */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify({
            "@context": "https://schema.org",
            "@type": "Product",
            "name": `${pkg.company_name} ${pkg.legal_suffix}`,
            "description": pkg.short_description || "",
            "offers": {
              "@type": "Offer",
              "price": pkg.price,
              "priceCurrency": "EUR",
              "availability":
                pkg.status === "sold"
                  ? "https://schema.org/SoldOut"
                  : "https://schema.org/InStock",
            },
          }),
        }}
      />
    </article>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h2 className="text-2xl font-semibold mb-3">{title}</h2>
      <div className="text-slate-700 leading-relaxed">{children}</div>
    </section>
  );
}
