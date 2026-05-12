"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Entry = { id: number; action: string; entity_type: string; entity_id: number | null; actor: string | null; meta: Record<string, unknown>; created_at: string };

export default function AuditPage() {
  const [rows, setRows] = useState<Entry[]>([]);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Entry[]>("/api/admin/audit").then(setRows).catch((e) => setError(String(e))); }, []);
  if (error) return <div className="text-red-600">{error}</div>;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Audit log</h1>
      <table className="w-full text-sm bg-white rounded shadow">
        <thead><tr className="text-left text-slate-500 border-b"><th className="p-2">When</th><th className="p-2">Action</th><th className="p-2">Entity</th><th className="p-2">Actor</th><th className="p-2">Meta</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="border-t">
              <td className="p-2">{new Date(r.created_at).toLocaleString()}</td>
              <td className="p-2">{r.action}</td>
              <td className="p-2">{r.entity_type}#{r.entity_id ?? "—"}</td>
              <td className="p-2">{r.actor ?? "—"}</td>
              <td className="p-2 text-xs text-slate-600"><code>{JSON.stringify(r.meta)}</code></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
