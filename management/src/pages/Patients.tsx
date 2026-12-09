// Screen 1 — Patients: one scannable table. A slim alert row appears only when a plan needs a doctor.
import { AlertTriangle, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router";

import { RefreshButton } from "@/components/RefreshButton";
import { Pill } from "@/components/StatusBadge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { DOC_STATUS, type DocStatus, formatDate } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";
import { cn } from "@/lib/utils";

type Row = {
  patient_id: string; name: string; language: string; status: DocStatus; discharge_date: string | null;
  doctor_id: string | null; doctor_name: string | null; overdue: boolean; family: number; missed: number;
};
type Filter = "all" | "waiting" | "overdue" | "approved" | "missed";

const FILTERS: { key: Filter; label: string; test: (r: Row) => boolean }[] = [
  { key: "all", label: "All", test: () => true },
  { key: "waiting", label: "Awaiting approval", test: (r) => r.status === "pending_review" },
  { key: "overdue", label: "Overdue", test: (r) => r.overdue },
  { key: "approved", label: "Approved", test: (r) => r.status === "approved" },
  { key: "missed", label: "Missed doses", test: (r) => r.missed > 0 },
];
const LANG = { en: "English", ta: "Tamil", hi: "Hindi" } as Record<string, string>;

export default function Patients() {
  const navigate = useNavigate();
  const { data, error, reload } = useLoad(() => api<Row[]>("/mgmt/patients"), 30_000);
  const [q, setQ] = useState("");
  const [filter, setFilter] = useState<Filter>("all");

  const rows = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const test = FILTERS.find((f) => f.key === filter)!.test;
    return (data ?? []).filter((r) => test(r) && (!needle || `${r.patient_id} ${r.name} ${r.doctor_name ?? ""}`.toLowerCase().includes(needle)));
  }, [data, q, filter]);

  const all = data ?? [];
  const overdue = all.filter((r) => r.overdue);
  const waiting = all.filter((r) => r.status === "pending_review");
  const attention = overdue.length ? overdue : waiting;

  return (
    <div className="pb-24">
      <div className="mb-5 flex items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold leading-tight tracking-[-0.01em]">Patients</h1>
          {data ? (
            <p className="mt-0.5 text-sm text-muted-text">
              {all.length} patients · {waiting.length} awaiting approval · {all.reduce((n, r) => n + r.missed, 0)} missed doses
            </p>
          ) : null}
        </div>
        <RefreshButton onRefresh={reload} />
      </div>

      {attention.length ? (
        <button onClick={() => setFilter(overdue.length ? "overdue" : "waiting")}
          className={cn("mb-5 flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left text-sm",
            overdue.length ? "border-red-200 bg-red-50 text-red-800" : "border-amber-200 bg-amber-50 text-amber-900")}>
          <AlertTriangle className="size-4 shrink-0" />
          <span className="flex-1">
            <b>{attention.length} {attention.length === 1 ? "plan" : "plans"} {overdue.length ? "overdue (over 12 h)" : "waiting for a doctor"}:</b>{" "}
            {attention.slice(0, 3).map((r) => r.name).join(", ")}{attention.length > 3 ? ` +${attention.length - 3}` : ""}
          </span>
          <span className="font-semibold underline-offset-4 hover:underline">Show</span>
        </button>
      ) : null}

      <div className="mb-3 flex flex-wrap items-center gap-3">
        <div className="relative w-full sm:max-w-xs">
          <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-text" />
          <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name, ID or doctor" className="h-9 bg-white pl-9" />
        </div>
        <div className="flex flex-wrap gap-1 rounded-lg border border-line bg-white p-1">
          {FILTERS.map((f) => {
            const n = all.filter(f.test).length;
            const on = filter === f.key;
            return (
              <button key={f.key} onClick={() => setFilter(f.key)} aria-pressed={on}
                className={cn("rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
                  on ? "bg-mint text-brand-dark" : "text-muted-text hover:text-ink")}>
                {f.label}{data ? <span className="ml-1 tabular-nums opacity-70">{n}</span> : null}
              </button>
            );
          })}
        </div>
      </div>

      {error ? <Alert variant="destructive" className="mb-4"><AlertDescription>{error}</AlertDescription></Alert> : null}

      <div className="overflow-x-auto rounded-lg border border-line bg-white">
        <table className="w-full min-w-[600px] text-sm">
          <thead>
            <tr className="border-b border-line text-left text-xs font-medium uppercase tracking-wide text-muted-text">
              <th className="px-4 py-2.5">Patient</th>
              <th className="px-4 py-2.5">Doctor</th>
              <th className="px-4 py-2.5">Status</th>
              <th className="px-4 py-2.5">Discharged</th>
              <th className="px-4 py-2.5 text-right">Missed</th>
              <th className="px-4 py-2.5 text-right">Family</th>
            </tr>
          </thead>
          <tbody>
            {!data ? [0, 1, 2, 3, 4].map((i) => (
              <tr key={i} className="border-b border-line last:border-0"><td colSpan={6} className="px-4 py-3"><Skeleton className="h-5 w-full" /></td></tr>
            )) : rows.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-10 text-center text-muted-text">
                {all.length === 0 ? <>No patients yet. Add one at the <Link to="/desk" className="font-medium text-brand underline-offset-4 hover:underline">Discharge desk</Link>.</> : "No patients match this filter."}
              </td></tr>
            ) : rows.map((r) => {
              const status = DOC_STATUS[r.status];
              return (
                <tr key={r.patient_id} onClick={() => navigate(`/patients/${r.patient_id}`)}
                  className="cursor-pointer border-b border-line last:border-0 hover:bg-surface">
                  <td className="px-4 py-3">
                    <Link to={`/patients/${r.patient_id}`} className="font-medium text-ink hover:underline" onClick={(e) => e.stopPropagation()}>{r.name}</Link>
                    <div className="text-xs text-muted-text">{r.patient_id} · {LANG[r.language] ?? r.language}</div>
                  </td>
                  <td className="px-4 py-3">{r.doctor_name ?? "—"}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1">
                      <Pill className={status.className}>{status.label}</Pill>
                      {r.overdue ? <Pill className="bg-red-100 text-red-700">Overdue</Pill> : null}
                    </div>
                  </td>
                  <td className="px-4 py-3 tabular-nums text-muted-text">{formatDate(r.discharge_date)}</td>
                  <td className={cn("px-4 py-3 text-right tabular-nums", r.missed ? "font-semibold text-red-700" : "text-muted-text")}>{r.missed}</td>
                  <td className="px-4 py-3 text-right tabular-nums text-muted-text">{r.family}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
