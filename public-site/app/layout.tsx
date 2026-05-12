import "./globals.css";
import type { Metadata } from "next";
import Link from "next/link";

import { FOOTER, NAV, SEO, SITE } from "@/lib/copy";

export const metadata: Metadata = {
  title: `${SITE.name} — ${SITE.tagline}`,
  description: SEO.siteDescription,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="sk">
      <body>
        <header className="border-b bg-white/80 backdrop-blur sticky top-0 z-10">
          <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
            <Link href="/" className="font-bold text-lg">{SITE.name}</Link>
            <nav className="text-sm text-slate-600 flex gap-6">
              <Link href="/nazvy-firiem">{NAV.marketplace}</Link>
              <Link href="/kategoria/it-softver">{NAV.itSoftware}</Link>
              <Link href="/kategoria/eko-bio">{NAV.ecoBio}</Link>
              <Link href="/kategoria/premium-skratky">{NAV.premium}</Link>
            </nav>
          </div>
        </header>
        <main>{children}</main>
        <footer className="border-t mt-20 bg-slate-50">
          <div className="max-w-6xl mx-auto px-6 py-10 text-sm text-slate-600 space-y-2">
            <p>{FOOTER.disclaimer}</p>
            <p className="text-slate-500">{FOOTER.rights}</p>
          </div>
        </footer>
      </body>
    </html>
  );
}
