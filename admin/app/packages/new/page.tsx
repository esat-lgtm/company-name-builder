"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, Package } from "@/lib/api";

export default function NewPackagePage() {
  const router = useRouter();
  const [form, setForm] = useState({
    company_name: "",
    legal_suffix: "s.r.o.",
    domain_name: "",
    domain_status: "available",
    category: "consulting",
    style_tags: "modern",
    price: "990",
    status: "draft",
    risk_level: "unknown",
  });
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const payload: any = {
        ...form,
        style_tags: form.style_tags.split(",").map((s) => s.trim()).filter(Boolean),
        target_industries: [],
      };
      const created = await api<Package>("/api/admin/packages", { method: "POST", body: JSON.stringify(payload) });
      router.push(`/packages/${created.id}`);
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <form onSubmit={submit} className="max-w-2xl space-y-4">
      <h1 className="text-2xl font-semibold">New package</h1>
      {(["company_name", "domain_name", "category", "style_tags", "price"] as const).map((k) => (
        <div key={k}>
          <label className="block text-sm text-slate-500">{k}</label>
          <input className="w-full border rounded px-3 py-2" value={(form as any)[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
        </div>
      ))}
      <div className="grid grid-cols-3 gap-4">
        <SelectField label="domain_status" value={form.domain_status} options={["owned", "available", "reserved", "sold", "unknown"]} onChange={(v) => setForm({ ...form, domain_status: v })} />
        <SelectField label="status" value={form.status} options={["draft", "published", "reserved", "sold", "paused"]} onChange={(v) => setForm({ ...form, status: v })} />
        <SelectField label="risk_level" value={form.risk_level} options={["low", "medium", "high", "unknown"]} onChange={(v) => setForm({ ...form, risk_level: v })} />
      </div>
      {error && <p className="text-red-600 text-sm">{error}</p>}
      <button className="px-4 py-2 bg-slate-900 text-white rounded">Create</button>
    </form>
  );
}

function SelectField({ label, value, options, onChange }: { label: string; value: string; options: string[]; onChange: (v: string) => void }) {
  return (
    <div>
      <label className="block text-sm text-slate-500">{label}</label>
      <select className="w-full border rounded px-3 py-2" value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => <option key={o}>{o}</option>)}
      </select>
    </div>
  );
}
