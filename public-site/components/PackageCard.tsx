import Link from "next/link";

import type { Package } from "@/lib/api";
import { PACKAGE_CARD } from "@/lib/copy";

export default function PackageCard({ p }: { p: Package }) {
  return (
    <div className="rounded-2xl border bg-white shadow-sm hover:shadow-md transition p-6 flex flex-col">
      <div className="flex gap-2 mb-3">
        {p.color_palette?.slice(0, 4).map((c, i) => (
          <span
            key={i}
            className="inline-block w-6 h-6 rounded-full border"
            style={{ backgroundColor: c }}
          />
        ))}
      </div>
      <h3 className="text-xl font-semibold">
        {p.company_name} {p.legal_suffix}
      </h3>
      <p className="text-sm text-slate-500 mt-1">{p.domain_name}</p>
      {p.short_description && (
        <p className="text-sm text-slate-700 mt-3 line-clamp-3">{p.short_description}</p>
      )}
      <div className="flex flex-wrap gap-1 mt-3">
        {p.style_tags?.slice(0, 4).map((t) => (
          <span
            key={t}
            className="text-xs bg-slate-100 px-2 py-0.5 rounded-full text-slate-600"
          >
            {t}
          </span>
        ))}
      </div>
      <div className="mt-auto pt-4 flex items-end justify-between">
        <div className="text-2xl font-bold">{p.price} €</div>
        <div className="flex gap-2">
          <Link
            href={`/nazvy-firiem/${p.slug}`}
            className="px-3 py-1.5 bg-slate-900 text-white rounded text-sm"
          >
            {PACKAGE_CARD.ctaView}
          </Link>
          <Link
            href={`/nazvy-firiem/${p.slug}#lead`}
            className="px-3 py-1.5 border rounded text-sm"
          >
            {PACKAGE_CARD.ctaInquire}
          </Link>
        </div>
      </div>
      {p.status === "sold" && (
        <div className="mt-3 text-center text-sm rounded bg-red-50 text-red-700 py-1">
          {PACKAGE_CARD.badgeSold}
        </div>
      )}
      {p.status === "reserved" && (
        <div className="mt-3 text-center text-sm rounded bg-amber-50 text-amber-700 py-1">
          {PACKAGE_CARD.badgeReserved}
        </div>
      )}
    </div>
  );
}
