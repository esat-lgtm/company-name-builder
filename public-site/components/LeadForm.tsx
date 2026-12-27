"use client";
import Link from "next/link";
import { useId, useState } from "react";

import { LEAD_FORM } from "@/lib/copy";

export default function LeadForm({
  packageId,
  apiUrl,
  disabled,
}: {
  packageId: number;
  apiUrl: string;
  disabled?: boolean;
}) {
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    company: "",
    message: "",
    offer_amount: "",
    gdpr_consent: false,
    website: "",
  });
  const [status, setStatus] = useState<"idle" | "sending" | "sent" | "error">("idle");
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setStatus("sending");
    setError(null);
    try {
      const body: Record<string, unknown> = { ...form, package_id: packageId };
      if (body.offer_amount === "") delete body.offer_amount;
      const res = await fetch(`${apiUrl}/api/public/leads`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) {
        setError(await res.text());
        setStatus("error");
        return;
      }
      setStatus("sent");
    } catch (e) {
      setError(String(e));
      setStatus("error");
    }
  }

  if (status === "sent") {
    return (
      <div id="lead" className="rounded-2xl border p-8 bg-emerald-50">
        <h3 className="text-xl font-semibold text-emerald-900">
          {LEAD_FORM.thankYou.title}
        </h3>
        <p className="mt-3 text-slate-800">{LEAD_FORM.thankYou.body}</p>
        <p className="mt-4 text-sm text-slate-700">{LEAD_FORM.thankYou.reminder}</p>
      </div>
    );
  }

  if (disabled) {
    return (
      <div id="lead" className="rounded-2xl border p-8 bg-slate-50 text-slate-700">
        <h3 className="text-xl font-semibold">{LEAD_FORM.unavailable.title}</h3>
        <p className="mt-2">{LEAD_FORM.unavailable.body}</p>
        <Link
          href="/nazvy-firiem"
          className="inline-block mt-4 px-4 py-2 border rounded text-sm"
        >
          {LEAD_FORM.unavailable.cta}
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={submit} id="lead" className="rounded-2xl border p-8 bg-white space-y-4">
      <div>
        <h3 className="text-xl font-semibold">{LEAD_FORM.title}</h3>
        <p className="text-sm text-slate-600 mt-1">{LEAD_FORM.intro}</p>
        <p className="text-xs text-slate-500 mt-3 border-l-2 border-amber-300 pl-3">
          {LEAD_FORM.legalNote}
        </p>
      </div>

      {/* Honeypot — hidden from real users via inline CSS + aria-hidden.
          Real browsers leave it empty; bots tend to fill all visible fields. */}
      <div
        aria-hidden="true"
        style={{
          position: "absolute",
          left: "-10000px",
          top: "auto",
          width: 1,
          height: 1,
          overflow: "hidden",
        }}
      >
        <label>
          Website
          <input
            tabIndex={-1}
            autoComplete="off"
            value={form.website}
            onChange={(e) => setForm({ ...form, website: e.target.value })}
          />
        </label>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <Input
          label={`${LEAD_FORM.labels.name} *`}
          value={form.name}
          onChange={(v) => setForm({ ...form, name: v })}
          required
        />
        <Input
          label={`${LEAD_FORM.labels.email} *`}
          type="email"
          value={form.email}
          onChange={(v) => setForm({ ...form, email: v })}
          required
        />
        <Input
          label={LEAD_FORM.labels.phone}
          value={form.phone}
          onChange={(v) => setForm({ ...form, phone: v })}
        />
        <Input
          label={LEAD_FORM.labels.company}
          value={form.company}
          onChange={(v) => setForm({ ...form, company: v })}
        />
        <Input
          label={LEAD_FORM.labels.offer}
          type="number"
          value={form.offer_amount}
          onChange={(v) => setForm({ ...form, offer_amount: v })}
        />
      </div>
      <div>
        <label htmlFor="lead-message" className="block text-sm text-slate-500">{LEAD_FORM.labels.message}</label>
        <textarea
          id="lead-message"
          className="w-full border rounded px-3 py-2 min-h-[100px]"
          value={form.message}
          onChange={(e) => setForm({ ...form, message: e.target.value })}
        />
      </div>
      <label className="flex gap-2 text-sm">
        <input
          type="checkbox"
          checked={form.gdpr_consent}
          onChange={(e) => setForm({ ...form, gdpr_consent: e.target.checked })}
          required
        />
        <span>{LEAD_FORM.gdpr}</span>
      </label>
      {error && <p className="text-red-600 text-sm">{error}</p>}
      <button
        disabled={status === "sending"}
        className="px-4 py-2 bg-slate-900 text-white rounded"
      >
        {status === "sending" ? LEAD_FORM.submitting : LEAD_FORM.submit}
      </button>
    </form>
  );
}

function Input(props: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  type?: string;
  required?: boolean;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="block text-sm text-slate-500">{props.label}</label>
      <input
        id={id}
        className="w-full border rounded px-3 py-2"
        type={props.type || "text"}
        value={props.value}
        onChange={(e) => props.onChange(e.target.value)}
        required={props.required}
      />
    </div>
  );
}
