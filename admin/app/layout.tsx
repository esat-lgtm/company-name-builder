import "./globals.css";
import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "CNB Admin",
  description: "Company Name Builder — admin",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="sk">
      <body>
        <div className="min-h-screen flex">
          <aside className="w-60 bg-slate-900 text-slate-100 p-4 space-y-2">
            <div className="text-lg font-bold mb-6">CNB Admin</div>
            <Link href="/" className="block hover:text-white text-slate-300">Dashboard</Link>
            <Link href="/packages" className="block hover:text-white text-slate-300">Packages</Link>
            <Link href="/leads" className="block hover:text-white text-slate-300">Leads</Link>
            <Link href="/audit" className="block hover:text-white text-slate-300">Audit log</Link>
            <Link href="/login" className="block hover:text-white text-slate-300 mt-6 text-xs">Login</Link>
          </aside>
          <main className="flex-1 p-8">{children}</main>
        </div>
      </body>
    </html>
  );
}
