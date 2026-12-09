// Doctor — personal reminder list ("what's for you today"): add, tick off, delete.
// Optional link to one of the doctor's patients; open items first, the last 20 done below.
import { useFocusEffect } from "expo-router";
import { Check, Plus, Trash2 } from "lucide-react-native";
import { useCallback, useState } from "react";
import { Pressable, RefreshControl, ScrollView, View } from "react-native";

import { AppText, Button, Field, Notice, Screen, SectionHeader, Spinner } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { colors } from "@/lib/theme";

type Reminder = {
  id: string; text: string; patient_id: string | null; patient_name: string | null;
  due_at: string | null; done_at: string | null; created_at: string;
};
type Patient = { patient_id: string; name: string };
type Due = "none" | "today" | "tomorrow";

function dueAt(d: Due): string | null {
  if (d === "none") return null;
  const t = new Date();
  if (d === "tomorrow") t.setDate(t.getDate() + 1);
  t.setHours(17, 0, 0, 0);
  return t.toISOString();
}

function dueLabel(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  const today = new Date();
  const diff = Math.round((new Date(d.toDateString()).getTime() - new Date(today.toDateString()).getTime()) / 86400000);
  return diff < 0 ? "Overdue" : diff === 0 ? "Today" : diff === 1 ? "Tomorrow" : d.toDateString().slice(4, 10);
}

export default function DoctorReminders() {
  const [rows, setRows] = useState<Reminder[] | null>(null);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [text, setText] = useState("");
  const [due, setDue] = useState<Due>("today");
  const [pid, setPid] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const [r, p] = await Promise.all([api<Reminder[]>("/doctor/reminders"), api<Patient[]>("/doctor/patients")]);
      setRows(r);
      setPatients(p);
      setError(null);
    } catch {
      setError("Could not load reminders.");
    }
  }, []);
  useFocusEffect(useCallback(() => { load(); }, [load]));

  async function add() {
    if (!text.trim()) return;
    setBusy(true);
    try {
      await api("/doctor/reminders", { body: { text, due_at: dueAt(due), patient_id: pid } });
      setText(""); setPid(null);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not add.");
    } finally {
      setBusy(false);
    }
  }

  async function toggle(r: Reminder) {
    await api(`/doctor/reminders/${r.id}`, { method: "PATCH", body: { done: !r.done_at } }).catch(() => {});
    load();
  }

  async function remove(r: Reminder) {
    await api(`/doctor/reminders/${r.id}`, { method: "DELETE" }).catch(() => {});
    load();
  }

  const open = (rows ?? []).filter((r) => !r.done_at);
  const done = (rows ?? []).filter((r) => r.done_at);

  const row = (r: Reminder) => {
    const label = dueLabel(r.due_at);
    return (
      <View key={r.id} className="mb-2 flex-row items-center gap-3 rounded-xl border border-line bg-white px-3 py-3">
        <Pressable onPress={() => toggle(r)} accessibilityRole="checkbox" accessibilityState={{ checked: !!r.done_at }}
          className={`h-6 w-6 items-center justify-center rounded-full border-2 ${r.done_at ? "border-brand bg-brand" : "border-line"}`}>
          {r.done_at ? <Check size={14} color="#ffffff" strokeWidth={3} /> : null}
        </Pressable>
        <View className="flex-1">
          <AppText className={r.done_at ? "text-muted line-through" : "text-ink"}>{r.text}</AppText>
          {(r.patient_name || label) ? (
            <AppText className={`text-xs ${label === "Overdue" && !r.done_at ? "text-alert" : "text-muted"}`}>
              {[label, r.patient_name && `${r.patient_name} · ${r.patient_id}`].filter(Boolean).join(" · ")}
            </AppText>
          ) : null}
        </View>
        <Pressable onPress={() => remove(r)} hitSlop={8} accessibilityLabel="Delete reminder" className="p-1">
          <Trash2 size={16} color={colors.muted} />
        </Pressable>
      </View>
    );
  };

  return (
    <Screen header={
      <View className="border-b border-line px-5 py-3">
        <AppText weight="bold" className="text-xl">My reminders</AppText>
        <AppText className="text-sm text-muted">{open.length} open</AppText>
      </View>
    }>
      <ScrollView contentContainerClassName="p-5 pb-10" keyboardShouldPersistTaps="handled"
        refreshControl={<RefreshControl refreshing={refreshing} tintColor={colors.brand}
          onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} />}>
        <Field label="New reminder" value={text} onChangeText={setText} maxLength={300}
          placeholder="e.g. Check P1004's sugar report" onSubmitEditing={add} returnKeyType="done" />
        <View className="mb-3 flex-row flex-wrap gap-2">
          {(["today", "tomorrow", "none"] as Due[]).map((d) => (
            <Pressable key={d} onPress={() => setDue(d)}
              className={`rounded-full border px-3 py-1.5 ${due === d ? "border-brand bg-brand" : "border-line bg-white"}`}>
              <AppText className={`text-sm ${due === d ? "text-white" : "text-ink"}`}>
                {d === "today" ? "Today" : d === "tomorrow" ? "Tomorrow" : "No date"}
              </AppText>
            </Pressable>
          ))}
        </View>
        {patients.length ? (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerClassName="mb-3 gap-2">
            {patients.map((p) => (
              <Pressable key={p.patient_id} onPress={() => setPid(pid === p.patient_id ? null : p.patient_id)}
                className={`rounded-full border px-3 py-1.5 ${pid === p.patient_id ? "border-brand-dark bg-mint" : "border-line bg-white"}`}>
                <AppText className="text-sm text-ink">{p.name}</AppText>
              </Pressable>
            ))}
          </ScrollView>
        ) : null}
        <Button title="Add reminder" icon={<Plus size={16} color="#ffffff" />} onPress={add} loading={busy} disabled={!text.trim()} />

        {error ? <View className="mt-3"><Notice tone="red">{error}</Notice></View> : null}
        <SectionHeader>To do</SectionHeader>
        {!rows ? <Spinner /> : open.length === 0 ? <AppText className="text-muted">Nothing open. Nice.</AppText> : open.map(row)}
        {done.length ? (<><SectionHeader>Done</SectionHeader>{done.map(row)}</>) : null}
      </ScrollView>
    </Screen>
  );
}
