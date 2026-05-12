"use client";
import { useEffect, useState } from "react";
import { api, Package, Lead } from "@/lib/api";

export default function Dashboard() {
  const [packages, setPackages] = useState<Package[]>([]);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api<Package[]>("/api/admin/packages"), api<Lead[]>("/api/admin/leads")])
      .then(([p, l]) => { setPackages(p); setLeads(l); })
      .catch((e) => setError(String(e)));
  }, []);

  const total = packages.length;
  const published = packages.filter((p) => p.status === "published").length;
  const sold = packages.filter((p) => p.status === "sold").length;
  const openLeads = leads.filter((l) => !l.archived && l.status === "new").length;

  if (error) return <div className="text-red-600">{error} <p className="text-sm text-slate-500 mt-2">Set admin token at /login.</p></div>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Dashboard</h1>
      <div className="grid grid-cols-4 gap-4">
        <Stat title="Packages" value={total} />
        <Stat title="Published" value={published} />
        <Stat title="Sold" value={sold} />
        <Stat title="Open leads" value={openLeads} />
      </div>
      <div>
        <h2 className="text-lg font-semibold mb-2">Recent leads</h2>
        <table className="w-full bg-white rounded shadow text-sm">
          <thead><tr className="text-left text-slate-500"><th className="p-2">Name</th><th className="p-2">Email</th><th className="p-2">Package</th><th className="p-2">Status</th></tr></thead>
          <tbody>
            {leads.slice(0, 10).map((l) => (
              <tr key={l.id} className="border-t">
                <td className="p-2">{l.name}</td>
                <td className="p-2">{l.email}</td>
                <td className="p-2">#{l.package_id}</td>
                <td className="p-2"><span className="px-2 py-1 rounded bg-slate-100">{l.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Stat({ title, value }: { title: string; value: number }) {
  return (
    <div className="bg-white rounded-lg shadow p-4">
      <div className="text-sm text-slate-500">{title}</div>
      <div className="text-3xl font-semibold mt-1">{value}</div>
    </div>
  );
}
