"use client";
import { useState } from "react";
import { API_URL } from "@/lib/api";

export default function ImportPage() {
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  async function upload() {
    if (!file) return;
    setError(null);
    const fd = new FormData();
    fd.append("file", file);
    const token = window.localStorage.getItem("cnb_admin_token") || "";
    const res = await fetch(`${API_URL}/api/admin/packages/import-csv`, {
      method: "POST",
      body: fd,
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) { setError(`${res.status}: ${await res.text()}`); return; }
    setResult(await res.json());
  }

  return (
    <div className="max-w-xl space-y-4">
      <h1 className="text-2xl font-semibold">Import packages from CSV</h1>
      <p className="text-sm text-slate-500">CSV columns: <code>company_name, legal_suffix, domain_name, domain_status, category, style_tags (semicolon-separated), target_industries (semicolon), short_description, price, status, risk_level</code></p>
      <input type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files?.[0] || null)} />
      <button onClick={upload} className="px-3 py-2 bg-slate-900 text-white rounded">Upload</button>
      {error && <p className="text-red-600 text-sm">{error}</p>}
      {result && <pre className="bg-slate-100 p-3 rounded text-xs overflow-auto">{JSON.stringify(result, null, 2)}</pre>}
    </div>
  );
}
