import CatalogUnavailable from "@/components/CatalogUnavailable";
import Link from "next/link";

import PackageCard from "@/components/PackageCard";
import { listPackages } from "@/lib/api";
import { HOME, LEGAL_NOTE_SHORT } from "@/lib/copy";

// Render on every request — this page calls the backend, and the backend
// is not reachable inside `next build` (the Docker build sandbox has no
// route to the `backend` service yet). Without this directive, the prod
// image would fail to build with `ENOTFOUND <NEXT_PUBLIC_API_URL host>`.
export const dynamic = "force-dynamic";

export default async function HomePage() {
  const packages = await listPackages({ limit: "9" });
  return (
    <div>
      <section className="bg-gradient-to-br from-slate-900 to-slate-700 text-white">
        <div className="max-w-6xl mx-auto px-6 py-20">
          <h1 className="text-5xl font-bold leading-tight max-w-3xl">
            {HOME.hero.headline}
          </h1>
          <p className="mt-6 text-lg max-w-2xl text-slate-200">
            {HOME.hero.sub}
          </p>
          <p className="mt-4 text-sm max-w-2xl text-slate-300">
            {LEGAL_NOTE_SHORT}
          </p>
          <div className="mt-8 flex gap-3">
            <Link
              href="/nazvy-firiem"
              className="px-5 py-3 rounded-lg bg-white text-slate-900 font-medium"
            >
              {HOME.hero.primaryCta}
            </Link>
            <Link
              href="/kategoria/premium-skratky"
              className="px-5 py-3 rounded-lg border border-white/30"
            >
              {HOME.hero.secondaryCta}
            </Link>
          </div>
        </div>
      </section>
      <section className="max-w-6xl mx-auto px-6 py-16">
        <div className="flex items-end justify-between mb-6">
          <h2 className="text-2xl font-semibold">{HOME.featured.title}</h2>
          <Link href="/nazvy-firiem" className="text-blue-600 hover:underline text-sm">
            {HOME.featured.seeAll} →
          </Link>
        </div>
        <div className="grid md:grid-cols-3 gap-6">
          {packages === undefined ? <CatalogUnavailable /> : packages.map((p) => <PackageCard key={p.id} p={p} />)}
        </div>
      </section>
    </div>
  );
}
