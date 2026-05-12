import { LEGAL_NOTE_SHORT } from "@/lib/copy";

/**
 * Small inline legal banner. Used on the marketplace listing, category
 * pages and anywhere else a buyer might land before reaching the package
 * detail page. The mandated phrasings — "predbežné posúdenie", "novú
 * spoločnosť", "Obchodnom registri" — live in `copy.ts` (LEGAL_NOTE_SHORT)
 * so a single edit propagates everywhere.
 */
export default function LegalBanner() {
  return (
    <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
      {LEGAL_NOTE_SHORT}
    </div>
  );
}
