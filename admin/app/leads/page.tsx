"use client";
import { useEffect, useState } from "react";
import { api, Lead } from "@/lib/api";

const STATUSES = ["new", "contacted", "negotiating", "won", "lost", "spam"];

export default function LeadsPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try { setLeads(await api<Lead[]>("/api/admin/leads")); } catch (e) { setError(String(e)); }
  }
  useEffect(() => { load(); }, []);

  async function setStatus(l: Lead, status: string) {
    await api(`/api/admin/leads/${l.id}`, { method: "PATCH", body: JSON.stringify({ status }) });
    load();
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Leads</h1>
      {error && <p className="text-red-600">{error}</p>}
      <table className="w-full text-sm bg-white rounded shadow">
        <thead><tr className="text-left text-slate-500 border-b"><th className="p-2">Created</th><th className="p-2">Name</th><th className="p-2">Email</th><th className="p-2">Package</th><th className="p-2">Offer</th><th className="p-2">Status</th><th className="p-2">Archived</th></tr></thead>
        <tbody>
          {leads.map((l) => (
            <tr key={l.id} className="border-t">
              <td className="p-2">{new Date(l.created_at).toLocaleString()}</td>
              <td className="p-2">{l.name}</td>
              <td className="p-2">{l.email}</td>
              <td className="p-2">#{l.package_id}</td>
              <td className="p-2">{l.offer_amount ? `${l.offer_amount} €` : "—"}</td>
              <td className="p-2">
                <select className="border rounded px-1 py-0.5" value={l.status} onChange={(e) => setStatus(l, e.target.value)}>
                  {STATUSES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </td>
              <td className="p-2">{l.archived ? "yes" : "no"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
