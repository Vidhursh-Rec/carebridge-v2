// Admin login: ID + password, then a one-time code on the admin's phone (once per day per browser).
import { Eye, EyeOff } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Navigate, useNavigate } from "react-router";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { api, ApiError, deviceId, getAdmin, setAdmin } from "@/lib/api";

export default function Login() {
  const navigate = useNavigate();
  const [id, setId] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [phoneHint, setPhoneHint] = useState<string | null>(null); // set = OTP step
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (getAdmin()) return <Navigate to="/patients" replace />;

  type LoginOut = { token?: string; refresh_token: string; name: string; id: string; otp_required?: boolean; phone_hint?: string };

  function finish(r: LoginOut) {
    setAdmin({ token: r.token!, refreshToken: r.refresh_token, name: r.name, id: r.id });
    navigate("/patients", { replace: true });
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (phoneHint === null) {
        const r = await api<LoginOut>("/auth/staff/login", {
          body: { role: "management", id, password, device_id: deviceId() },
        });
        if (r.token) return finish(r);
        setPhoneHint(r.phone_hint ?? "");
      } else {
        finish(await api<LoginOut>("/auth/staff/verify", {
          body: { role: "management", id, device_id: deviceId(), otp: otp.trim() },
        }));
      }
    } catch (err) {
      const status = err instanceof ApiError ? err.status : -1;
      setError(status === 0 || status === 429 ? (err as ApiError).message
        : phoneHint === null ? "Invalid admin ID or password." : "That code is wrong or has expired.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-6">
      <form onSubmit={submit} className="w-full max-w-sm">
        <div className="mb-8 flex flex-col items-center text-center">
          <img src="/brand/carebridge-horizontal.svg" alt="CareBridge" className="mb-6 h-14 w-auto" />
          <h1 className="text-2xl font-semibold leading-tight tracking-[-0.01em] text-balance text-ink">Hospital console</h1>
          <p className="mt-1 text-muted-text">Monitor discharge plans and doctor workload.</p>
        </div>
        <div className="space-y-4">
          {phoneHint !== null ? (
            <div className="space-y-1.5">
              <Label htmlFor="otp">Code sent to {phoneHint}</Label>
              <Input id="otp" value={otp} onChange={(e) => setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))}
                inputMode="numeric" autoComplete="one-time-code" className="h-11 tracking-[0.3em]" autoFocus />
            </div>
          ) : (
          <>
          <div className="space-y-1.5">
            <Label htmlFor="id">Staff ID</Label>
            <Input id="id" autoComplete="username" value={id} onChange={(e) => setId(e.target.value)} className="h-11" autoFocus />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="password">Password</Label>
            <div className="relative">
              <Input id="password" type={showPw ? "text" : "password"} value={password} autoComplete="current-password"
                onChange={(e) => setPassword(e.target.value)} className="h-11 pr-11" />
              <button type="button" onClick={() => setShowPw(!showPw)} aria-label={showPw ? "Hide password" : "Show password"}
                className="absolute inset-y-0 right-0 flex w-11 items-center justify-center text-muted-text hover:text-ink">
                {showPw ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
              </button>
            </div>
          </div>
          </>
          )}
          {error ? (
            <Alert variant="destructive"><AlertDescription>{error}</AlertDescription></Alert>
          ) : null}
          <Button type="submit" disabled={busy || !id || !password || (phoneHint !== null && otp.length < 6)}
            className="h-11 w-full rounded-full">
            {busy ? <Spinner /> : null} {phoneHint === null ? "Log in" : "Verify"}
          </Button>
          {phoneHint !== null ? (
            <button type="button" onClick={() => { setPhoneHint(null); setOtp(""); setError(null); }}
              className="w-full text-sm text-muted-text underline-offset-4 hover:underline">
              Back
            </button>
          ) : null}
        </div>
      </form>
    </div>
  );
}
