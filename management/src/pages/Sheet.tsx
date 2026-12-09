// A4 discharge sheet, styled like the Owner's Handbook. QR (secret login key only) top right.
// Each "Print" asks the server for a NEW code; the previous sheet's code stops working.
// Medicines, appointments and warning signs appear only once the doctor has approved the plan.
import "./sheet.css";

import { ArrowLeft, Printer } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { api, ApiError } from "@/lib/api";
import { formatDate } from "@/lib/format";

type Med = { drug: string; times: string[]; food: string | null; duration_days: number | null; note: string | null };
type Visit = { type: string; title: string; date: string | null; time: string | null; where: string | null };
type SheetData = {
  hospital: { name: string; address: string };
  patient: { id: string; name: string; age: number | null; sex: string | null; ward: string | null;
    admitted_on: string | null; discharged_on: string | null; diagnosis: string | null };
  doctor: { name: string; specialty: string };
  status: string;
  plan: { meds: Med[]; visits: Visit[]; warnings: string[]; approved_at: string | null } | null;
  login: { code: string; qr_svg: string };
  emergency: string[];
  reprint: boolean;
  printed_at: string;
  printed_by: string;
};

const SEX: Record<string, string> = { M: "Male", F: "Female", O: "Other" };
const VISIT: Record<string, string> = { appointment: "Appointment", test: "Test", referral: "Referral" };

function Bio({ label, value, className }: { label: string; value?: string | number | null; className?: string }) {
  return (
    <div className={className}>
      <div className="eyebrow">{label}</div>
      <div className="v">{value || "—"}</div>
    </div>
  );
}

export default function Sheet() {
  const { id = "" } = useParams();
  const [data, setData] = useState<SheetData | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function generate() {
    setBusy(true);
    setError(null);
    try {
      setData(await api<SheetData>(`/mgmt/patient/${encodeURIComponent(id)}/sheet`, { method: "POST" }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function print() {
    await document.fonts?.ready;
    window.print();
  }

  if (!data) {
    return (
      <div className="mx-auto max-w-xl p-6">
        <Link to={`/patients/${id}`} className="mb-4 inline-flex items-center gap-1 text-sm text-muted-text hover:text-ink">
          <ArrowLeft className="size-4" /> Back to patient
        </Link>
        <h1 className="text-2xl font-semibold leading-tight tracking-[-0.01em]">Discharge sheet · {id}</h1>
        <p className="mt-2 text-muted-text">
          Making the sheet creates a new login code for the QR. Any sheet printed before for this patient stops
          working (use this for a lost or damaged sheet).
        </p>
        {error ? <Alert variant="destructive" className="mt-4"><AlertDescription>{error}</AlertDescription></Alert> : null}
        <Button onClick={generate} disabled={busy} className="mt-6 h-11 rounded-full px-6">
          {busy ? <Spinner /> : <Printer />} Make sheet with new code
        </Button>
      </div>
    );
  }

  const { patient: p, plan } = data;
  return (
    <div className="cb-sheet-wrap">
      <div className="cb-toolbar">
        <Button asChild variant="secondary" className="rounded-full"><Link to={`/patients/${id}`}><ArrowLeft /> Back</Link></Button>
        <Button onClick={print} className="rounded-full"><Printer /> Print</Button>
        {data.reprint ? <span>Reprint: the previous sheet's code no longer works.</span> : null}
      </div>

      <article className="cb-sheet" aria-label="Discharge sheet">
        <header className="cb-head">
          <div>
            <img src="/brand/carebridge-horizontal.svg" alt="CareBridge" className="logo" />
            <div className="hospital">{data.hospital.name}</div>
            <div className="addr">{data.hospital.address}</div>
          </div>
          <div className="cb-qr">
            <div className="box" dangerouslySetInnerHTML={{ __html: data.login.qr_svg }} />
            <div className="code">{data.login.code}</div>
            <div className="how">Scan with your phone camera, or open CareBridge and type this code. Works once. Keep it private.</div>
          </div>
        </header>

        <div className="cb-title">
          <div className="eyebrow">Discharge sheet · keep this safe</div>
          <h1>Going home, <em className="pen">step by step</em></h1>
        </div>

        <section className="cb-bio">
          <Bio label="Patient" value={p.name} className="wide" />
          <Bio label="Patient ID" value={p.id} />
          <Bio label="Age / Sex" value={[p.age, p.sex ? SEX[p.sex] : null].filter(Boolean).join(" / ")} />
          <Bio label="Admitted" value={formatDate(p.admitted_on)} />
          <Bio label="Discharged" value={formatDate(p.discharged_on)} />
          <Bio label="Ward" value={p.ward} />
          <Bio label="Doctor" value={`${data.doctor.name}`} />
          <Bio label="Diagnosis" value={p.diagnosis} className="full" />
        </section>

        {plan ? (
          <>
            <section className="cb-sec">
              <h2><span className="n">01</span>Medicines</h2>
              {plan.meds.length ? (
                <table className="cb-table">
                  <thead><tr><th>Medicine and dose</th><th>When</th><th>Food</th><th>For</th></tr></thead>
                  <tbody>
                    {plan.meds.map((m, i) => (
                      <tr key={i}>
                        <td className="drug">{m.drug}</td>
                        <td>{m.times.length ? m.times.join(", ") : m.note || "—"}</td>
                        <td>{m.food || "—"}</td>
                        <td>{m.duration_days ? `${m.duration_days} days` : "Until your doctor says"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : <p>No medicines.</p>}
              <div className="cb-note">Medicine names and doses are printed exactly as your doctor wrote them.</div>
            </section>

            <section className="cb-sec">
              <h2><span className="n">02</span>Appointments and tests</h2>
              {plan.visits.length ? (
                <table className="cb-table">
                  <thead><tr><th>What</th><th>With / where</th><th>Date</th></tr></thead>
                  <tbody>
                    {plan.visits.map((v, i) => (
                      <tr key={i}>
                        <td>{VISIT[v.type] ?? v.type}</td>
                        <td>{[v.title, v.where].filter(Boolean).join(" · ") || "—"}</td>
                        <td>{v.date ? formatDate(v.date) : "Date to be fixed"}{v.time ? `, ${v.time}` : ""}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : <p>No appointments or tests.</p>}
            </section>
          </>
        ) : (
          <div className="cb-wait">
            <b>Your medicines and appointments are on their way.</b>
            <p style={{ margin: "1.5mm 0 0" }}>
              {data.doctor.name} is checking your plan. Once approved, it appears in the CareBridge app with
              reminders for you and your family. Scan the code above to log in now.
            </p>
          </div>
        )}

        <section className="cb-warn">
          <div className="eyebrow">If any of these happen</div>
          <h2>Warning signs: get help now</h2>
          {plan?.warnings.length ? (
            <ul>{plan.warnings.map((w, i) => <li key={i}>{w}</li>)}</ul>
          ) : (
            <ul><li>Chest pain, breathlessness, fainting, heavy bleeding, high fever, or anything that worries you.</li></ul>
          )}
          <div className="sos">
            <span>Emergency</span><b>{data.emergency[0]}</b><span>Ambulance</span><b>{data.emergency[1]}</b>
          </div>
        </section>

        <footer className="cb-foot">
          <span>CareBridge · {data.hospital.name}</span>
          <span>Printed {data.printed_at.slice(0, 16).replace("T", " ")} by {data.printed_by}</span>
        </footer>
      </article>
    </div>
  );
}
