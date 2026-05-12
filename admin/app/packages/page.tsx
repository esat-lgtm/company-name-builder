"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api, Package } from "@/lib/api";

export default function PackagesPage() {
  const [items, setItems] = useState<Package[]>([]);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [risk, setRisk] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function load() {
    const qs = new URLSearchParams();
    if (q) qs.set("q", q);
    if (status) qs.set("status", status);
    if (risk) qs.set("risk_level", risk);
    try {
      const data = await api<Package[]>(`/api/admin/packages?${qs.toString()}`);
      setItems(data);
    } catch (e) {
      setError(String(e));
    }
  }
  useEffect(() => { load(); }, []);

  const counts = useMemo(() => ({
    total: items.length,
    published: items.filter((p) => p.status === "published").length,
    sold: items.filter((p) => p.status === "sold").length,
  }), [items]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Packages</h1>
        <div className="flex gap-2">
          <Link href="/packages/new" className="px-3 py-2 bg-slate-900 text-white rounded">+ New</Link>
          <Link href="/packages/import" className="px-3 py-2 border rounded">Import CSV</Link>
        </div>
      </div>
      <div className="text-sm text-slate-500">{counts.total} packages — {counts.published} published, {counts.sold} sold</div>

      <div className="flex gap-2 items-end">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="search name / domain" className="border rounded px-3 py-2" />
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="border rounded px-3 py-2">
          <option value="">all statuses</option>
          {["draft", "published", "reserved", "sold", "paused"].map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={risk} onChange={(e) => setRisk(e.target.value)} className="border rounded px-3 py-2">
          <option value="">all risk</option>
          {["low", "medium", "high", "unknown"].map((s) => <option key={s}>{s}</option>)}
        </select>
        <button onClick={load} className="px-3 py-2 border rounded">Apply</button>
      </div>

      {error && <div className="text-red-600 text-sm">{error}</div>}

      <table className="w-full text-sm bg-white rounded shadow">
        <thead>
          <tr className="text-left text-slate-500 border-b">
            <th className="p-2">Company name</th>
            <th className="p-2">Slug</th>
            <th className="p-2">Domain</th>
            <th className="p-2">Category</th>
            <th className="p-2">Price</th>
            <th className="p-2">Status</th>
            <th className="p-2">Risk</th>
            <th className="p-2">Leads</th>
            <th className="p-2">PDF</th>
            <th className="p-2">Action</th>
            <th className="p-2"></th>
          </tr>
        </thead>
        <tbody>
          {items.map((p) => (
            <tr key={p.id} className="border-t">
              <td className="p-2 font-medium">{p.company_name} {p.legal_suffix}</td>
              <td className="p-2 text-slate-600 font-mono text-xs">{p.slug}</td>
              <td className="p-2 text-slate-600">{p.domain_name}</td>
              <td className="p-2">{p.category}</td>
              <td className="p-2">{p.price} €</td>
              <td className="p-2"><span className="px-2 py-0.5 rounded bg-slate-100">{p.status}</span></td>
              <td className="p-2">{p.risk_level}</td>
              <td className="p-2">{p.leads_count ?? 0}</td>
              <td className="p-2">{p.pdf_path ? "✓" : "—"}</td>
              <td className="p-2 text-slate-600">{p.recommended_action}</td>
              <td className="p-2"><Link className="text-blue-600 hover:underline" href={`/packages/${p.id}`}>Edit</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
