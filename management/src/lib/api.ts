const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const SESSION_KEY = "carebridge.admin";
const DEVICE_KEY = "carebridge.device";

export class ApiError extends Error {
  status: number;
  code?: string;
  constructor(status: number, message: string, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

// Access token lives 15 min; the refresh token (rotated on each use) gets a new one.
// Session storage: closing the tab on a shared desk computer logs the admin out.
export type Admin = { token: string; refreshToken: string; name: string; id: string };

export function getAdmin(): Admin | null {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    const a = raw ? (JSON.parse(raw) as Admin) : null;
    return a?.refreshToken ? a : null;
  } catch {
    return null;
  }
}

export function setAdmin(a: Admin | null) {
  try {
    if (a) sessionStorage.setItem(SESSION_KEY, JSON.stringify(a));
    else sessionStorage.removeItem(SESSION_KEY);
    localStorage.removeItem(SESSION_KEY); // V1 kept the token here
  } catch {
    // storage blocked: session lasts for this page only
  }
}

/** Random id this browser keeps: the OTP is asked once per day per device. */
export function deviceId(): string {
  try {
    let id = localStorage.getItem(DEVICE_KEY);
    if (!id) {
      const buf = crypto.getRandomValues(new Uint8Array(24));
      id = Array.from(buf, (b) => b.toString(16).padStart(2, "0")).join("");
      localStorage.setItem(DEVICE_KEY, id);
    }
    return id;
  } catch {
    return Array.from(crypto.getRandomValues(new Uint8Array(24)), (b) => b.toString(16).padStart(2, "0")).join("");
  }
}

let refreshing: Promise<boolean> | null = null;

function refresh(): Promise<boolean> {
  refreshing ??= (async () => {
    const admin = getAdmin();
    if (!admin) return false;
    try {
      const res = await fetch(BASE + "/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: admin.refreshToken }),
      });
      if (!res.ok) return false;
      const d = await res.json();
      setAdmin({ ...admin, token: d.token, refreshToken: d.refresh_token });
      return true;
    } catch {
      return false;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

type Opts = { method?: string; body?: unknown; form?: FormData };

async function send(path: string, opts: Opts): Promise<Response> {
  const admin = getAdmin();
  try {
    return await fetch(BASE + path, {
      method: opts.method ?? (opts.body !== undefined || opts.form ? "POST" : "GET"),
      headers: {
        ...(admin ? { Authorization: `Bearer ${admin.token}` } : {}),
        ...(opts.body !== undefined ? { "Content-Type": "application/json" } : {}),
      },
      body: opts.form ?? (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
    });
  } catch {
    throw new ApiError(0, "Cannot reach the CareBridge server.");
  }
}

export async function api<T = unknown>(path: string, opts: Opts = {}): Promise<T> {
  let res = await send(path, opts);
  let data = await res.json().catch(() => null);
  if (res.status === 401 && getAdmin() && data?.detail?.code === "TOKEN_EXPIRED" && (await refresh())) {
    res = await send(path, opts);
    data = await res.json().catch(() => null);
  }
  if (!res.ok) {
    if (res.status === 401 && getAdmin()) {
      setAdmin(null);
      window.location.assign("/login");
    }
    const d = data?.detail;
    throw new ApiError(res.status, typeof d === "string" ? d : d?.message ?? `Error ${res.status}`, d?.code);
  }
  return data as T;
}

export async function logout() {
  await api("/auth/logout", { method: "POST" }).catch(() => {});
  setAdmin(null);
}
