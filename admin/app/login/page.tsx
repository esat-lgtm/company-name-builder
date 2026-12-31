"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { login } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      await login(username, password);
      router.push("/");
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="max-w-md space-y-4">
      <h1 className="text-2xl font-semibold">Admin login</h1>
      <p className="text-sm text-slate-500">
        Username + password from your server&apos;s <code>ADMIN_USERNAME</code> / <code>ADMIN_PASSWORD_HASH</code>.
      </p>
      <div>
        <label htmlFor="username" className="block text-sm text-slate-500">Username</label>
        <input id="username" autoComplete="username" className="w-full border rounded px-3 py-2" value={username} onChange={(e) => setUsername(e.target.value)} required />
      </div>
      <div>
        <label htmlFor="password" className="block text-sm text-slate-500">Password</label>
        <input id="password" autoComplete="current-password" type="password" className="w-full border rounded px-3 py-2" value={password} onChange={(e) => setPassword(e.target.value)} required />
      </div>
      {error && <p className="text-red-600 text-sm">{error}</p>}
      <button disabled={busy} className="px-4 py-2 bg-slate-900 text-white rounded">
        {busy ? "Signing in…" : "Sign in"}
      </button>
    </form>
  );
}
