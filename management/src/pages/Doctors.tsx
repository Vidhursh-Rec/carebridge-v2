// Screen 2 — doctors as one table (availability toggle, workload) + a list of plans waiting for review.
// Marking a doctor unavailable moves all their pending plans automatically (server side, one transaction).
import { AlertTriangle, ArrowRightLeft, X } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { RefreshButton } from "@/components/RefreshButton";
import { Pill } from "@/components/StatusBadge";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Switch } from "@/components/ui/switch";
import { api, ApiError } from "@/lib/api";
import { hoursSince, TYPE_LABEL } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";
import { cn } from "@/lib/utils";

type Pending = { approval_id: string; patient_id: string; patient_name: string; assigned_at: string; overdue: boolean };
type Doctor = {
  id: string; name: string; specialty: string; available: boolean; active_load: number;
  schedule: Record<string, [string, string]>; pending: Pending[]; overdue_count: number;
  approved_7d: number; patients: number;
};
type Suggestion = { id: string; name: string; specialty: string; active_load: number };
type Moved = { patient_id: string; from_doctor: string; to_doctor: string; to_doctor_name: string };

const WEEK = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const TODAY = WEEK[(new Date().getDay() + 6) % 7];

type Accuracy = {
  plans: { approved: number; unchanged: number }; items: { total: number; unchanged: number };
  by_type: { type: string; unchanged: number; total: number }[];
};
const pct = (a: number, b: number) => (b ? `${Math.round((100 * a) / b)}%` : "–");

type Appt = { id: string; at: string; type: string; status: string; title: string; patient_id: string;
  patient_name: string; doctor_id: string; doctor_name: string };

function timeOf(iso: string) {
  return new Date(iso).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

/** [["Wed 10 Dec", [...]], ...] in date order. */
function groupByDay(list: Appt[]): [string, Appt[]][] {
  const out = new Map<string, Appt[]>();
  for (const a of list) {
    const d = new Date(a.at);
    const key = d.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" });
    out.set(key, [...(out.get(key) ?? []), a]);
  }
  return [...out.entries()];
}
const BUSY_AT = 5; // pending plans that fill the workload bar

export default function Doctors() {
  const { data, error, reload } = useLoad(() => api<Doctor[]>("/mgmt/doctors"), 30_000);
  const appts = useLoad(() => api<Appt[]>("/mgmt/appointments?days=14"), 60_000);
  const acc = useLoad(() => api<Accuracy>("/mgmt/accuracy"), 60_000);
  const [confirmOff, setConfirmOff] = useState<Doctor | null>(null);
  const [reassigning, setReassigning] = useState<{ doctor: Doctor; p: Pending } | null>(null);
  const [options, setOptions] = useState<Suggestion[] | "error" | null>(null);
  const [choice, setChoice] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ tone: "ok" | "err"; title: string; lines: string[] } | null>(null);

  async function setAvailable(d: Doctor, available: boolean) {
    setBusy(true);
    try {
      const r = await api<{ moved: Moved[]; not_moved: { reason: string }[] }>(`/mgmt/doctors/${d.id}/availability`, {
        method: "PATCH", body: { available },
      });
      setResult({
        tone: r.not_moved.length ? "err" : "ok",
        title: available ? `${d.name} is available again` : `${d.name} marked unavailable`,
        lines: [
          ...r.moved.map((m) => `${d.pending.find((p) => p.patient_id === m.patient_id)?.patient_name ?? m.patient_id} moved to ${m.to_doctor_name}`),
          ...r.not_moved.map((n) => `Not moved: ${n.reason}`),
          ...(!available && !r.moved.length && !r.not_moved.length ? ["No pending plans to move."] : []),
        ],
      });
      await reload();
    } catch (e) {
      setResult({ tone: "err", title: "Could not change availability", lines: [e instanceof ApiError ? e.message : ""] });
    } finally {
      setBusy(false);
      setConfirmOff(null);
    }
  }

  async function openReassign(doctor: Doctor, p: Pending) {
    setReassigning({ doctor, p });
    setOptions(null);
    setChoice("");
    try {
      const s = await api<Suggestion[]>(`/mgmt/approval/${p.approval_id}/suggestions`);
      setOptions(s);
      setChoice(s[0]?.id ?? "");
    } catch {
      setOptions("error"); // an outage must not read as "no doctor is available"
    }
  }

  async function doReassign() {
    if (!reassigning) return;
    setBusy(true);
    try {
      const r = await api<Moved>(`/mgmt/approval/${reassigning.p.approval_id}/reassign`, {
        method: "PATCH", body: { doctor_id: choice || null },
      });
      setResult({ tone: "ok", title: "Plan reassigned", lines: [`${reassigning.p.patient_name} moved from ${reassigning.doctor.name} to ${r.to_doctor_name}`] });
      setReassigning(null);
      await reload();
    } catch (e) {
      // 409: the doctor approved it a moment ago, or it was already moved — exactly one action wins.
      setResult({ tone: "err", title: "Could not reassign", lines: [e instanceof ApiError ? e.message : ""] });
      setReassigning(null);
      await reload();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div className="mb-5 flex items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold leading-tight tracking-[-0.01em]">Doctors</h1>
          {data ? (
            <p className="mt-0.5 text-sm text-muted-text">
              {data.filter((d) => d.available).length} of {data.length} available · {data.reduce((n, d) => n + d.pending.length, 0)} plans waiting
              · {data.reduce((n, d) => n + d.approved_7d, 0)} approved this week
            </p>
          ) : null}
        </div>
        <RefreshButton onRefresh={reload} />
      </div>

      {error ? <Alert variant="destructive" className="mb-4"><AlertDescription>{error}</AlertDescription></Alert> : null}
      {result ? (
        <Alert className={`relative mb-4 pr-12 ${result.tone === "ok" ? "border-mint bg-mint" : "border-amber-200 bg-amber-50"}`}>
          <button onClick={() => setResult(null)} aria-label="Dismiss"
            className="absolute right-2 top-2 flex size-8 items-center justify-center rounded-full text-muted-text hover:bg-white/70 hover:text-ink">
            <X className="size-4" />
          </button>
          <AlertTitle className={result.tone === "ok" ? "text-brand" : "text-amber-800"}>{result.title}</AlertTitle>
          <AlertDescription>{result.lines.map((l, i) => <div key={i}>{l}</div>)}</AlertDescription>
        </Alert>
      ) : null}

      {(() => {
        const waiting = (data ?? []).flatMap((d) => d.pending.map((p) => ({ d, p })));
        return waiting.length ? (
          <section className="mb-6">
            <h2 className="mb-2 text-sm font-semibold">Waiting for review <span className="font-normal text-muted-text">· {waiting.length}</span></h2>
            <div className="divide-y divide-line rounded-lg border border-line bg-white">
              {waiting.map(({ d, p }) => (
                <div key={p.approval_id} className="flex items-center gap-3 px-4 py-2.5 text-sm">
                  <div className="min-w-0 flex-1">
                    <Link to={`/patients/${p.patient_id}`} className="font-medium hover:underline">{p.patient_name}</Link>
                    <span className="text-muted-text"> · {p.patient_id} · with {d.name} · {hoursSince(p.assigned_at)} h</span>
                  </div>
                  {p.overdue ? <Pill className="bg-red-100 text-red-700">Overdue</Pill> : null}
                  <Button size="sm" variant="outline" onClick={() => openReassign(d, p)}><ArrowRightLeft /> Reassign</Button>
                </div>
              ))}
            </div>
          </section>
        ) : null;
      })()}

      <div className="overflow-x-auto rounded-lg border border-line bg-white pb-0">
        <table className="w-full min-w-[620px] text-sm">
          <thead>
            <tr className="border-b border-line text-left text-xs font-medium uppercase tracking-wide text-muted-text">
              <th className="px-4 py-2.5">Doctor</th>
              <th className="px-4 py-2.5">Today</th>
              <th className="px-4 py-2.5 text-right">Patients</th>
              <th className="px-4 py-2.5 text-right">Pending</th>
              <th className="px-4 py-2.5 text-right">Approved 7d</th>
              <th className="px-4 py-2.5 text-right">Available</th>
            </tr>
          </thead>
          <tbody>
            {!data ? [0, 1, 2, 3].map((i) => (
              <tr key={i} className="border-b border-line last:border-0"><td colSpan={6} className="px-4 py-3"><Skeleton className="h-5 w-full" /></td></tr>
            )) : data.map((d) => (
              <tr key={d.id} className="border-b border-line last:border-0">
                <td className="px-4 py-3">
                  <div className="font-medium">{d.name}</div>
                  <div className="text-xs text-muted-text">{d.specialty} · {d.id}</div>
                </td>
                <td className="px-4 py-3 tabular-nums text-muted-text">{d.schedule[TODAY] ? d.schedule[TODAY].join("–") : "Off"}</td>
                <td className="px-4 py-3 text-right tabular-nums">{d.patients}</td>
                <td className={cn("px-4 py-3 text-right tabular-nums", d.overdue_count ? "font-semibold text-red-700" : d.active_load >= BUSY_AT ? "font-semibold text-amber-800" : "")}>
                  {d.active_load}{d.overdue_count ? ` (${d.overdue_count} overdue)` : ""}
                </td>
                <td className="px-4 py-3 text-right tabular-nums text-muted-text">{d.approved_7d}</td>
                <td className="px-4 py-3">
                  <div className="flex items-center justify-end gap-2">
                    <span className={cn("text-xs", d.available ? "text-brand" : "text-red-700")}>{d.available ? "Available" : "Off"}</span>
                    <Switch checked={d.available} disabled={busy}
                      onCheckedChange={(v) => (v ? setAvailable(d, true) : setConfirmOff(d))}
                      aria-label={`${d.name} availability`} />
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {/* The board's accuracy number: how much of the AI plan doctors approve without changing anything */}
      {acc.data && acc.data.items.total ? (
        <section className="mt-6 rounded-lg border border-line bg-white px-4 py-3">
          <div className="flex flex-wrap items-baseline gap-x-6 gap-y-1">
            <h2 className="text-sm font-semibold">AI accuracy <span className="font-normal text-muted-text">· approved without changes</span></h2>
            <span className="text-sm"><b className="text-lg tabular-nums">{pct(acc.data.plans.unchanged, acc.data.plans.approved)}</b>
              <span className="text-muted-text"> of plans ({acc.data.plans.unchanged}/{acc.data.plans.approved})</span></span>
            <span className="text-sm"><b className="text-lg tabular-nums">{pct(acc.data.items.unchanged, acc.data.items.total)}</b>
              <span className="text-muted-text"> of items ({acc.data.items.unchanged}/{acc.data.items.total})</span></span>
          </div>
          <div className="mt-3 grid gap-x-6 gap-y-2 sm:grid-cols-3 lg:grid-cols-6">
            {acc.data.by_type.map((t) => (
              <div key={t.type}>
                <div className="flex justify-between text-xs text-muted-text">
                  <span>{TYPE_LABEL[t.type] ?? t.type}</span><span className="tabular-nums">{t.unchanged}/{t.total}</span>
                </div>
                <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-surface">
                  <div className="h-full rounded-full bg-brand" style={{ width: pct(t.unchanged, t.total) }} />
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      <div className="mt-6 grid gap-6 pb-24 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        {/* Week at a glance: who is in when */}
        <section className="rounded-lg border border-line bg-white">
          <h2 className="border-b border-line px-4 py-3 text-sm font-semibold">This week's hours</h2>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] text-sm">
              <thead>
                <tr className="text-left text-xs font-medium uppercase tracking-wide text-muted-text">
                  <th className="px-4 py-2">Doctor</th>
                  {WEEK.map((d) => (
                    <th key={d} className={cn("px-2 py-2 text-center", d === TODAY && "text-brand-dark")}>{d.slice(0, 3)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(data ?? []).map((d) => (
                  <tr key={d.id} className="border-t border-line">
                    <td className="whitespace-nowrap px-4 py-2.5 font-medium">{d.name}</td>
                    {WEEK.map((day) => {
                      const h = d.schedule[day];
                      return (
                        <td key={day} className={cn("px-1 py-1.5 text-center", day === TODAY && "bg-mint/50")}>
                          {h ? (
                            <span className={cn("inline-block rounded px-1.5 py-1 text-xs tabular-nums",
                              d.available ? "bg-mint text-brand-dark" : "bg-gray-100 text-gray-500 line-through")}>
                              {h[0].slice(0, 5)}<br />{h[1].slice(0, 5)}
                            </span>
                          ) : <span className="text-xs text-gray-300">off</span>}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* What is coming up for patients */}
        <section className="rounded-lg border border-line bg-white">
          <h2 className="border-b border-line px-4 py-3 text-sm font-semibold">
            Upcoming visits <span className="font-normal text-muted-text">· next 14 days</span>
          </h2>
          {!appts.data ? <div className="p-4"><Skeleton className="h-32 w-full" /></div> : appts.data.length === 0 ? (
            <div className="px-4 py-8 text-center text-sm text-muted-text">
              No appointments or tests in the next 14 days.
              <div className="mt-3"><Button asChild variant="outline" size="sm"><Link to="/patients">Open patients</Link></Button></div>
            </div>
          ) : (
            <div className="max-h-[26rem] overflow-auto">
              {groupByDay(appts.data).map(([day, list]) => (
                <div key={day}>
                  <div className="sticky top-0 bg-surface px-4 py-1.5 text-xs font-semibold text-muted-text">{day}</div>
                  {list.map((a) => (
                    <div key={a.id} className="flex items-baseline gap-3 border-t border-line px-4 py-2.5 text-sm">
                      <span className="w-16 shrink-0 tabular-nums text-muted-text">{timeOf(a.at)}</span>
                      <div className="min-w-0 flex-1">
                        <Link to={`/patients/${a.patient_id}`} className="font-medium hover:underline">{a.patient_name}</Link>
                        <div className="truncate text-xs text-muted-text">{a.type === "test" ? "Test: " : ""}{a.title}</div>
                      </div>
                      <span className="shrink-0 text-xs text-muted-text">{a.doctor_name}</span>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Confirm: unavailable moves pending plans automatically */}
      <Dialog open={!!confirmOff} onOpenChange={(o) => !o && setConfirmOff(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Mark {confirmOff?.name} unavailable?</DialogTitle>
            <DialogDescription>
              {confirmOff?.pending.length
                ? `Their ${confirmOff.pending.length} pending plan(s) will move automatically to the best available doctor (same specialty first, then lowest workload).`
                : "They have no pending plans right now."}
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirmOff(null)}>Cancel</Button>
            <Button disabled={busy} onClick={() => confirmOff && setAvailable(confirmOff, false)}>
              {busy ? <Spinner /> : null} Mark unavailable
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Manual reassign with suggestions */}
      <Dialog open={!!reassigning} onOpenChange={(o) => !o && setReassigning(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Reassign {reassigning?.p.patient_name}'s plan</DialogTitle>
            <DialogDescription>Currently with {reassigning?.doctor.name}. The new doctor sees the full plan with source quotes.</DialogDescription>
          </DialogHeader>
          {options === null ? <Skeleton className="h-10 w-full" /> : options.length === 0 ? (
            <p className="text-sm text-red-700">No other doctor is available.</p>
          ) : options === "error" ? (
            <div className="flex items-center justify-between gap-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
              Couldn't load the doctor list.
              <Button size="sm" variant="outline" onClick={() => reassigning && openReassign(reassigning.doctor, reassigning.p)}>Try again</Button>
            </div>
          ) : (<>
            <Select value={choice} onValueChange={setChoice}>
              <SelectTrigger className="w-full" aria-label="New doctor"><SelectValue /></SelectTrigger>
              <SelectContent>
                {options.map((o, i) => (
                  <SelectItem key={o.id} value={o.id}>
                    {o.name} · {o.specialty} · {o.active_load} pending{i === 0 ? " (best match)" : ""}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {(() => {
              const picked = options.find((o) => o.id === choice);
              return picked && reassigning && picked.specialty !== reassigning.doctor.specialty ? (
                <p className="flex items-start gap-2 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
                  <AlertTriangle className="mt-0.5 size-4 shrink-0" />
                  Different specialty: {picked.specialty}, not {reassigning.doctor.specialty}.
                </p>
              ) : null;
            })()}
          </>)}
          <DialogFooter>
            <Button variant="outline" onClick={() => setReassigning(null)}>Cancel</Button>
            <Button disabled={busy || !choice} onClick={doReassign}>
              {busy ? <Spinner /> : null} Reassign
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
