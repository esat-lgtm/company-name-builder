// Lightweight admin API client. Stores the JWT returned by /api/admin/login
// in localStorage. The token is short-lived (8h by default); on 401 we wipe
// it so the next request redirects the user back to /login.

export const API_URL =
  (typeof window === "undefined" ? process.env.API_URL : process.env.NEXT_PUBLIC_API_URL) ||
  "http://localhost:8000";

const TOKEN_KEY = "cnb_admin_token";

export function getToken(): string {
  if (typeof window === "undefined") return process.env.ADMIN_API_TOKEN || "";
  return window.localStorage.getItem(TOKEN_KEY) || "";
}

export function setToken(t: string): void {
  if (typeof window !== "undefined") window.localStorage.setItem(TOKEN_KEY, t);
}

export function clearToken(): void {
  if (typeof window !== "undefined") window.localStorage.removeItem(TOKEN_KEY);
}

export async function login(username: string, password: string): Promise<void> {
  const res = await fetch(`${API_URL}/api/admin/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error(`Login failed (${res.status})`);
  const data = (await res.json()) as { access_token: string };
  setToken(data.access_token);
}

export async function api<T = unknown>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init.headers as Record<string, string> | undefined),
  };
  const t = getToken();
  if (t) headers["Authorization"] = `Bearer ${t}`;
  const res = await fetch(`${API_URL}${path}`, { ...init, headers, cache: "no-store" });
  if (res.status === 401) {
    clearToken();
    if (typeof window !== "undefined" && window.location.pathname !== "/login") {
      window.location.href = "/login";
    }
    throw new Error("Not authenticated");
  }
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export type Package = {
  id: number;
  slug: string;
  company_name: string;
  legal_suffix: string;
  domain_name: string;
  domain_status: string;
  category: string | null;
  style_tags: string[];
  target_industries: string[];
  short_description: string | null;
  slogan: string | null;
  price: string;
  status: string;
  risk_level: string;
  score: number | null;
  recommended_price: string | null;
  recommended_action: string | null;
  pdf_path: string | null;
  leads_count: number | null;
  color_palette: string[];
};

export type Lead = {
  id: number;
  package_id: number;
  name: string;
  email: string;
  phone: string | null;
  company: string | null;
  message: string | null;
  offer_amount: string | null;
  status: string;
  archived: boolean;
  created_at: string;
};
