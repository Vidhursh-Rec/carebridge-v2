// Discharge desk: register the patient + upload the summary (only staff upload), then print the A4 sheet.
import { FileUp, Printer } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Link } from "react-router";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { api, ApiError } from "@/lib/api";
import { useLoad } from "@/lib/useLoad";

type Doctor = { id: string; name: string; specialty: string; available: boolean };

const today = () => new Date().toISOString().slice(0, 10);
const FIELD = "h-11";
const SELECT = "h-11 w-full rounded-md border border-input bg-white px-3 text-sm";

export default function Desk() {
  const doctors = useLoad(() => api<Doctor[]>("/mgmt/doctors"));
  const [form, setForm] = useState({
    patient_id: "", name: "", age: "", sex: "", doctor_id: "", ward: "", diagnosis: "",
    admitted_on: "", discharged_on: today(), language: "en",
  });
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null); // patient id once queued

  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });
  const ready = form.patient_id && form.name && form.age && form.sex && form.doctor_id && form.admitted_on
    && form.discharged_on && file;

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!ready) return;
    setBusy(true);
    setError(null);
    const fd = new FormData();
    Object.entries(form).forEach(([k, v]) => fd.append(k, v));
    fd.append("file", file!);
    try {
      const r = await api<{ patient_id: string }>("/mgmt/discharge", { form: fd });
      setDone(r.patient_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <div className="mx-auto max-w-xl">
        <h1 className="text-2xl font-semibold leading-tight tracking-[-0.01em]">Summary received for {done}</h1>
        <p className="mt-2 text-muted-text">
          The AI is reading it now; the doctor gets it in their approval list. Print the sheet now (QR + bio-data);
          medicines, appointments and warning signs print once the doctor approves. Reprinting gives a new code
          and the old one stops working.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button asChild className="h-11 rounded-full"><Link to={`/patients/${done}/sheet`}><Printer /> Discharge sheet</Link></Button>
          <Button asChild variant="outline" className="h-11 rounded-full"><Link to={`/patients/${done}`}>Open patient</Link></Button>
          <Button variant="ghost" className="h-11 rounded-full" onClick={() => { setDone(null); setFile(null);
            setForm({ ...form, patient_id: "", name: "", age: "", sex: "", ward: "", diagnosis: "", admitted_on: "" }); }}>
            Next patient
          </Button>
        </div>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="mx-auto max-w-3xl">
      <h1 className="text-2xl font-semibold leading-tight tracking-[-0.01em] sm:text-3xl">Discharge desk</h1>
      <p className="mt-1 text-muted-text">Register the patient and upload their discharge summary. Patients never upload.</p>

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        <div className="space-y-1.5"><Label htmlFor="pid">Patient ID</Label>
          <Input id="pid" className={FIELD} value={form.patient_id} onChange={set("patient_id")} maxLength={20} /></div>
        <div className="space-y-1.5"><Label htmlFor="name">Name</Label>
          <Input id="name" className={FIELD} value={form.name} onChange={set("name")} maxLength={80} /></div>
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1.5"><Label htmlFor="age">Age</Label>
            <Input id="age" className={FIELD} type="number" min={0} max={130} value={form.age} onChange={set("age")} /></div>
          <div className="space-y-1.5"><Label htmlFor="sex">Sex</Label>
            <select id="sex" className={SELECT} value={form.sex} onChange={set("sex")}>
              <option value="">Choose</option><option value="F">Female</option><option value="M">Male</option><option value="O">Other</option>
            </select></div>
        </div>
        <div className="space-y-1.5"><Label htmlFor="ward">Ward</Label>
          <Input id="ward" className={FIELD} value={form.ward} onChange={set("ward")} maxLength={40} /></div>
        <div className="space-y-1.5"><Label htmlFor="adm">Admitted on</Label>
          <Input id="adm" className={FIELD} type="date" value={form.admitted_on} onChange={set("admitted_on")} /></div>
        <div className="space-y-1.5"><Label htmlFor="dis">Discharged on</Label>
          <Input id="dis" className={FIELD} type="date" value={form.discharged_on} onChange={set("discharged_on")} /></div>
        <div className="space-y-1.5"><Label htmlFor="doc">Doctor</Label>
          <select id="doc" className={SELECT} value={form.doctor_id} onChange={set("doctor_id")}>
            <option value="">Choose</option>
            {doctors.data?.map((d) => (
              <option key={d.id} value={d.id}>{d.name} · {d.specialty}{d.available ? "" : " (unavailable)"}</option>
            ))}
          </select></div>
        <div className="space-y-1.5"><Label htmlFor="lang">App language</Label>
          <select id="lang" className={SELECT} value={form.language} onChange={set("language")}>
            <option value="en">English</option><option value="ta">Tamil</option><option value="hi">Hindi</option>
          </select></div>
        <div className="space-y-1.5 sm:col-span-2"><Label htmlFor="dx">Diagnosis (printed on the sheet)</Label>
          <Input id="dx" className={FIELD} value={form.diagnosis} onChange={set("diagnosis")} maxLength={300} /></div>
        <div className="space-y-1.5 sm:col-span-2"><Label htmlFor="file">Discharge summary (PDF, JPG, PNG or text, under 10 MB)</Label>
          <Input id="file" className="h-11 pt-2.5" type="file" accept=".pdf,.jpg,.jpeg,.png,.txt"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)} /></div>
      </div>

      {error ? <Alert variant="destructive" className="mt-4"><AlertDescription>{error}</AlertDescription></Alert> : null}
      <Button type="submit" disabled={busy || !ready} className="mt-6 h-11 rounded-full px-6">
        {busy ? <Spinner /> : <FileUp />} Upload summary
      </Button>
    </form>
  );
}
