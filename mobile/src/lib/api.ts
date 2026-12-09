const BASE = process.env.EXPO_PUBLIC_API_URL ?? "";

export class ApiError extends Error {
  constructor(
    public status: number, // 0 = network error
    message: string,
    public code?: string,
    public detail?: unknown,
  ) {
    super(message);
  }
}

// Access token lives 15 min; the refresh token (rotated on each use) gets a new one.
type Tokens = { token: string; refreshToken: string };
let tokens: Tokens | null = null;
let onUnauthorized: (() => void) | null = null;
let onRefreshed: ((t: Tokens) => void) | null = null;
let refreshing: Promise<boolean> | null = null;

export function setAuth(
  newTokens: Tokens | null,
  handlers: { unauthorized?: () => void; refreshed?: (t: Tokens) => void } = {},
) {
  tokens = newTokens;
  onUnauthorized = handlers.unauthorized ?? null;
  onRefreshed = handlers.refreshed ?? null;
}

type Options = { method?: string; body?: unknown; form?: FormData; timeoutMs?: number };

async function send(path: string, opts: Options): Promise<Response> {
  const headers: Record<string, string> = {};
  if (tokens) headers.Authorization = `Bearer ${tokens.token}`;
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), opts.timeoutMs ?? 20000);
  try {
    return await fetch(BASE + path, {
      method: opts.method ?? (opts.body !== undefined || opts.form ? "POST" : "GET"),
      headers,
      body: opts.form ?? (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
      signal: controller.signal,
    });
  } catch {
    throw new ApiError(0, "network");
  } finally {
    clearTimeout(timer);
  }
}

/** One refresh at a time, shared by every request that hit an expired token. */
function refresh(): Promise<boolean> {
  if (!tokens) return Promise.resolve(false);
  refreshing ??= (async () => {
    try {
      const res = await fetch(BASE + "/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: tokens!.refreshToken }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      tokens = { token: data.token, refreshToken: data.refresh_token };
      onRefreshed?.(tokens);
      return true;
    } catch {
      return false;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

export async function api<T = any>(path: string, opts: Options = {}): Promise<T> {
  let res = await send(path, opts);
  let data = await res.json().catch(() => null);
  if (res.status === 401 && tokens && data?.detail?.code === "TOKEN_EXPIRED") {
    if (await refresh()) {
      res = await send(path, opts);
      data = await res.json().catch(() => null);
    }
  }
  if (!res.ok) {
    if (res.status === 401 && tokens) onUnauthorized?.();
    const d = data?.detail;
    const message = typeof d === "string" ? d : d?.message ?? `Error ${res.status}`;
    throw new ApiError(res.status, message, d?.code, d);
  }
  return data as T;
}

/** Random id this device keeps (staff OTP is needed once per day per device). */
export function randomId(bytes = 24): string {
  const buf = new Uint8Array(bytes);
  const c = (globalThis as any).crypto;
  if (c?.getRandomValues) c.getRandomValues(buf);
  else for (let i = 0; i < bytes; i++) buf[i] = Math.floor(Math.random() * 256);
  return Array.from(buf, (b) => b.toString(16).padStart(2, "0")).join("");
}
