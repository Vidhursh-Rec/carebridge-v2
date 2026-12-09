// Doctor: the patient's visits. Add a follow-up, move it (reschedule) or cancel it.
// No date-picker library: a 3-week day strip + time chips cover clinic hours.
import { CalendarPlus, X } from "lucide-react-native";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Alert, Pressable, ScrollView, View } from "react-native";

import { AppText, Badge, Button, Card, Field, Notice, SectionHeader, Spinner, Tone } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { colors } from "@/lib/theme";

type Appt = {
  task_id: string; type: "appointment" | "test" | "referral"; date: string; time: string;
  status: "pending" | "completed" | "taken_late" | "missed"; with: string; note: string | null; added_by_doctor: boolean;
};
const TIMES = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00"];
const TONE: Record<Appt["status"], Tone> = { pending: "gray", completed: "green", taken_late: "amber", missed: "red" };
const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

function iso(d: Date) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function Editor({ initial, onSave, onClose, busy }: {
  initial?: { day: string; time: string; note: string }; busy: boolean;
  onSave: (v: { day: string; time: string; note: string }) => void; onClose: () => void;
}) {
  const days = useMemo(() => Array.from({ length: 21 }, (_, i) => {
    const d = new Date(); d.setDate(d.getDate() + i + 1); return d;
  }), []);
  const [day, setDay] = useState(initial?.day ?? iso(days[6]));
  const [time, setTime] = useState(initial?.time ?? "10:00");
  const [note, setNote] = useState(initial?.note ?? "");
  return (
    <Card className="mb-3">
      <View className="mb-2 flex-row items-center justify-between">
        <AppText weight="semibold">{initial ? "Move visit" : "New follow-up"}</AppText>
        <Pressable onPress={onClose} hitSlop={10}><X size={18} color={colors.muted} /></Pressable>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerClassName="gap-2 pb-2">
        {days.map((d) => {
          const k = iso(d); const on = k === day;
          return (
            <Pressable key={k} onPress={() => setDay(k)}
              className={`w-12 items-center rounded-xl border py-2 ${on ? "border-brand bg-brand" : "border-line bg-white"}`}>
              <AppText weight="bold" className={on ? "text-white" : "text-ink"}>{d.getDate()}</AppText>
              <AppText className={`text-xs ${on ? "text-white" : "text-muted"}`}>{DAYS[d.getDay()]}</AppText>
            </Pressable>
          );
        })}
      </ScrollView>
      <View className="mb-3 flex-row flex-wrap gap-2">
        {TIMES.map((t) => (
          <Pressable key={t} onPress={() => setTime(t)}
            className={`rounded-full border px-3 py-1.5 ${t === time ? "border-brand bg-brand" : "border-line bg-white"}`}>
            <AppText className={`text-sm ${t === time ? "text-white" : "text-ink"}`}>{t}</AppText>
          </Pressable>
        ))}
      </View>
      <Field label="Note for the patient (optional)" value={note} onChangeText={setNote} maxLength={200}
        placeholder="e.g. Bring your sugar chart" />
      <Button title={`Save · ${formatDate(day)} ${time}`} onPress={() => onSave({ day, time, note })} loading={busy} />
    </Card>
  );
}

export function Appointments({ patientId }: { patientId: string }) {
  const [list, setList] = useState<Appt[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<"new" | Appt | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      setList(await api<Appt[]>(`/doctor/patient/${patientId}/appointments`));
      setError(null);
    } catch {
      setError("Could not load visits.");
    }
  }, [patientId]);
  useEffect(() => { load(); }, [load]);

  async function save(v: { day: string; time: string; note: string }) {
    setBusy(true);
    try {
      const body = { day: v.day, time: v.time, note: v.note || null };
      if (editing === "new") await api(`/doctor/patient/${patientId}/appointments`, { body });
      else if (editing) await api(`/doctor/appointments/${editing.task_id}`, { method: "PATCH", body });
      setEditing(null);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  }

  function cancel(a: Appt) {
    Alert.alert("Cancel this visit?", `${a.with} on ${formatDate(a.date)} at ${a.time}. The patient's reminder is removed.`, [
      { text: "Keep", style: "cancel" },
      {
        text: "Cancel visit", style: "destructive",
        onPress: async () => {
          try { await api(`/doctor/appointments/${a.task_id}`, { method: "DELETE" }); await load(); }
          catch (e) { setError(e instanceof ApiError ? e.message : "Could not cancel."); }
        },
      },
    ]);
  }

  return (
    <View>
      <View className="flex-row items-center justify-between">
        <SectionHeader>Visits</SectionHeader>
        {editing ? null : (
          <Button small title="New follow-up" icon={<CalendarPlus size={16} color="#ffffff" />} onPress={() => setEditing("new")} />
        )}
      </View>
      {error ? <View className="mb-3"><Notice tone="red">{error}</Notice></View> : null}
      {editing ? (
        <Editor busy={busy} onClose={() => setEditing(null)} onSave={save}
          initial={editing === "new" ? undefined : { day: editing.date, time: editing.time, note: editing.note ?? "" }} />
      ) : null}
      {!list ? <Spinner /> : list.length === 0 && !editing ? (
        <View className="items-center rounded-xl border border-dashed border-line px-4 py-6">
          <AppText className="text-muted">No visits planned yet.</AppText>
          <Button small className="mt-3" title="Plan a follow-up" icon={<CalendarPlus size={16} color="#ffffff" />} onPress={() => setEditing("new")} />
        </View>
      ) : list.map((a) => (
        <Card key={a.task_id} className="mb-3">
          <View className="flex-row items-start gap-3">
            <View className="flex-1">
              <AppText weight="semibold">{a.with || "Visit"}</AppText>
              <AppText className="text-sm text-muted">
                {a.type === "appointment" ? "Appointment" : a.type === "test" ? "Test" : "Referral"} · {formatDate(a.date)} · {a.time}
              </AppText>
              {a.note ? <AppText className="mt-1 text-sm text-ink">{a.note}</AppText> : null}
            </View>
            <Badge label={a.status === "pending" ? "Upcoming" : a.status} tone={TONE[a.status]} />
          </View>
          {a.status === "pending" ? (
            <View className="mt-3 flex-row items-center justify-between">
              <Button small variant="secondary" title="Move to another day" onPress={() => setEditing(a)} />
              <Pressable onPress={() => cancel(a)} hitSlop={8} accessibilityRole="button" className="px-2 py-2">
                <AppText weight="semibold" className="text-sm text-alert">Cancel visit</AppText>
              </Pressable>
            </View>
          ) : null}
        </Card>
      ))}
    </View>
  );
}
