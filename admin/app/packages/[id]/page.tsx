"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api, Package, Lead } from "@/lib/api";

const STATUSES = ["draft", "published", "reserved", "sold", "paused"];
const RISKS = ["low", "medium", "high", "unknown"];
const DOMAINS = ["owned", "available", "reserved", "sold", "unknown"];

export default function EditPackagePage() {
  const { id } = useParams<{ id: string }>();
  const [pkg, setPkg] = useState<Package | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load() {
    const [p, l] = await Promise.all([
      api<Package>(`/api/admin/packages/${id}`),
      api<Lead[]>(`/api/admin/leads?package_id=${id}`),
    ]);
    setPkg(p); setLeads(l);
  }

  useEffect(() => { load().catch((e) => setError(String(e))); }, [id]);

  async function save(updates: Partial<Package>) {
    setBusy(true); setError(null);
    try {
      const p = await api<Package>(`/api/admin/packages/${id}`, { method: "PATCH", body: JSON.stringify(updates) });
      setPkg(p);
    } catch (e) { setError(String(e)); }
    finally { setBusy(false); }
  }

  async function action(path: string) {
    setBusy(true); setError(null);
    try {
      const p = await api<Package>(`/api/admin/packages/${id}/${path}`, { method: "POST" });
      setPkg(p);
    } catch (e) { setError(String(e)); }
    finally { setBusy(false); }
  }

  if (error) return <div className="text-red-600">{error}</div>;
  if (!pkg) return <div>Loading…</div>;

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">{pkg.company_name} {pkg.legal_suffix}</h1>
        <Link className="text-blue-600 hover:underline" target="_blank" href={`${process.env.NEXT_PUBLIC_PUBLIC_URL || "http://localhost:3000"}/nazvy-firiem/${pkg.slug}`}>Preview landing →</Link>
      </div>
      <div className="grid grid-cols-2 gap-4 bg-white rounded shadow p-4">
        <Field label="Company name" value={pkg.company_name} onSave={(v) => save({ company_name: v })} />
        <Field label="Domain" value={pkg.domain_name} onSave={(v) => save({ domain_name: v })} />
        <Field label="Category" value={pkg.category || ""} onSave={(v) => save({ category: v })} />
        <Field label="Slogan" value={pkg.slogan || ""} onSave={(v) => save({ slogan: v })} />
        <Field label="Price (€)" value={String(pkg.price)} onSave={(v) => save({ price: v as any })} />
        <Select label="Status" value={pkg.status} options={STATUSES} onSave={(v) => save({ status: v as any })} />
        <Select label="Risk" value={pkg.risk_level} options={RISKS} onSave={(v) => save({ risk_level: v as any })} />
        <Select label="Domain status" value={pkg.domain_status} options={DOMAINS} onSave={(v) => save({ domain_status: v as any })} />
      </div>

      <div className="bg-white rounded shadow p-4 space-y-2">
        <h2 className="font-semibold">Score</h2>
        <p>{pkg.score ?? "—"} / 100 — recommended: <strong>{pkg.recommended_action}</strong> at {pkg.recommended_price ?? "—"} €</p>
      </div>

      <div className="bg-white rounded shadow p-4 flex flex-wrap gap-2">
        <button disabled={busy} onClick={() => action("rescore")} className="px-3 py-2 border rounded">Rescore</button>
        <button disabled={busy} onClick={() => action("generate-content")} className="px-3 py-2 border rounded">Generate AI content</button>
        <button disabled={busy} onClick={() => action("generate-pdf")} className="px-3 py-2 border rounded">Generate PDF</button>
        {pkg.pdf_path && <a href={`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/admin/packages/${pkg.id}/pdf`} target="_blank" className="px-3 py-2 border rounded">Download PDF</a>}
      </div>

      <div className="bg-white rounded shadow p-4">
        <h2 className="font-semibold mb-2">Leads ({leads.length})</h2>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-slate-500"><th>Name</th><th>Email</th><th>Status</th><th>Archived</th><th>Created</th></tr></thead>
          <tbody>
            {leads.map((l) => <tr key={l.id} className="border-t"><td>{l.name}</td><td>{l.email}</td><td>{l.status}</td><td>{l.archived ? "yes" : "no"}</td><td>{new Date(l.created_at).toLocaleString()}</td></tr>)}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Field({ label, value, onSave }: { label: string; value: string; onSave: (v: string) => void }) {
  const [v, setV] = useState(value);
  useEffect(() => setV(value), [value]);
  return (
    <div>
      <label className="block text-sm text-slate-500">{label}</label>
      <div className="flex gap-2">
        <input className="border rounded px-2 py-1 flex-1" value={v} onChange={(e) => setV(e.target.value)} />
        <button className="px-2 py-1 border rounded" onClick={() => onSave(v)}>Save</button>
      </div>
    </div>
  );
}

function Select({ label, value, options, onSave }: { label: string; value: string; options: string[]; onSave: (v: string) => void }) {
  return (
    <div>
      <label className="block text-sm text-slate-500">{label}</label>
      <select className="border rounded px-2 py-1 w-full" value={value} onChange={(e) => onSave(e.target.value)}>
        {options.map((o) => <option key={o}>{o}</option>)}
      </select>
    </div>
  );
}
