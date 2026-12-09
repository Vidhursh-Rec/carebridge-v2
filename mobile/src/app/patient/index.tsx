// Screen 4 — Home (familiar medicine-app layout, Jakob's law): greeting + today's count, a week date strip,
// and the day's timeline of doses and visits with a big "Dose taken" button. Warning signs + SOS stay pinned.
// Before approval: status only (the hospital desk uploads the summary).
import { useFocusEffect } from "expo-router";
import { AlertTriangle, CalendarDays, Check, Clock, Phone, Pill, Stethoscope, Undo2 } from "lucide-react-native";
import { useCallback, useMemo, useState } from "react";
import { Linking, Pressable, RefreshControl, ScrollView, View } from "react-native";

import { PatientHeader } from "@/components/patient/PatientHeader";
import { DocStatus, UploadStatus } from "@/components/patient/UploadStatus";
import { AppText, Badge, Button, Notice, Screen, Spinner, Tone } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { DAYS, fontFor, formatTime12, Lang, StringKey } from "@/lib/i18n";
import { plain } from "@/lib/plain";
import { useLang, useSession, useT } from "@/lib/session";
import { openSOS } from "@/lib/sos";
import { colors } from "@/lib/theme";

type Warning = { id: string; text: string; text_ta: string | null; text_hi: string | null };
type Home = { status: DocStatus; emergency_number: string; warnings: Warning[]; missed_count: number };
type Status = "pending" | "completed" | "taken_late" | "missed";
type Task = {
  id: string; type: string; title: string; time: string; date: string; status: Status;
  text: Record<Lang, string | null>; food: Record<Lang, string | null> | null;
  marked_by: string | null; marked_by_id: string | null;
};
type Day = { date: string; is_today: boolean; tasks: Task[] };

const TONE: Record<Status, Tone> = { pending: "gray", completed: "green", taken_late: "amber", missed: "red" };

function iso(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function DateStrip({ selected, onSelect, lang }: { selected: string; onSelect: (d: string) => void; lang: Lang }) {
  const days = useMemo(() => {
    const out: Date[] = [];
    const start = new Date();
    start.setDate(start.getDate() - 2);
    for (let i = 0; i < 14; i++) out.push(new Date(start.getFullYear(), start.getMonth(), start.getDate() + i));
    return out;
  }, []);
  const today = iso(new Date());
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerClassName="gap-2 px-5">
      {days.map((d) => {
        const key = iso(d);
        const active = key === selected;
        return (
          <Pressable key={key} onPress={() => onSelect(key)} accessibilityRole="button" accessibilityState={{ selected: active }}
            className={`w-14 items-center rounded-2xl border py-2.5 ${active ? "border-brand-dark bg-brand-dark" : "border-line bg-white"}`}>
            <AppText className="text-lg" style={{ fontFamily: fontFor("en", "bold"), color: active ? "#f4efe2" : colors.ink }}>
              {d.getDate()}
            </AppText>
            <AppText className="text-xs" style={{ fontFamily: fontFor(lang), color: active ? colors.marigold : colors.muted }}>
              {DAYS[lang].short[d.getDay()]}
            </AppText>
            {key === today ? <View className="mt-1 h-1.5 w-1.5 rounded-full" style={{ backgroundColor: colors.marigold }} /> : null}
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

export default function HomeTab() {
  const t = useT();
  const lang = useLang();
  const { session } = useSession();
  const [home, setHome] = useState<Home | null>(null);
  const [day, setDay] = useState<Day | null>(null);
  const [selected, setSelected] = useState(iso(new Date()));
  const [saving, setSaving] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async (date: string) => {
    try {
      const h = await api<Home>("/patient/home");
      setHome(h);
      if (h.status === "approved") setDay(await api<Day>(`/patient/day?date=${date}`));
      setError(null);
    } catch (e) {
      if (e instanceof ApiError && e.status === 0) setError(t("networkError"));
    }
  }, [t]);

  useFocusEffect(useCallback(() => { load(selected); }, [load, selected]));

  async function mark(task: Task, done: boolean) {
    setSaving(task.id);
    try {
      const updated = await api<Task>(`/task/${task.id}/done`, { method: "PATCH", body: { done } });
      setDay((d) => d && { ...d, tasks: d.tasks.map((x) => (x.id === task.id ? { ...x, ...updated } : x)) });
      api<Home>("/patient/home").then(setHome).catch(() => {});
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setSaving(null);
    }
  }

  const approved = home?.status === "approved";
  const tasks = day?.tasks ?? [];
  const meds = tasks.filter((x) => x.type === "med").length;
  const visits = tasks.length - meds;
  const hour = new Date().getHours();
  const greet: StringKey = hour < 12 ? "goodMorning" : hour < 17 ? "goodAfternoon" : "goodEvening";
  const firstName = (session?.name ?? "").split(" ")[0];

  return (
    <Screen header={<PatientHeader title={t(greet, { name: firstName })} />}>
      <ScrollView
        contentContainerClassName="gap-4 pb-8 pt-1"
        refreshControl={<RefreshControl refreshing={refreshing} tintColor={colors.brand}
          onRefresh={async () => { setRefreshing(true); await load(selected); setRefreshing(false); }} />}
      >
        <View className="gap-4 px-5">
          {approved && day?.is_today ? (
            <AppText className="text-base text-muted">{t("todaySummary", { meds: String(meds), visits: String(visits) })}</AppText>
          ) : null}
          {error ? <Notice tone="red">{error}</Notice> : null}
          {!home ? <Spinner /> : null}

          {/* Pinned Warning Signs + SOS: original English text with the doctor-approved translation below. */}
          {approved && home.warnings.length ? (
            <Notice tone="red" title={t("warningSigns")} icon={<AlertTriangle size={20} color={colors.alert} />}>
              <View className="mt-1 gap-1.5">
                {home.warnings.map((w) => {
                  const translated = lang === "ta" ? w.text_ta : lang === "hi" ? w.text_hi : null;
                  return (
                    <View key={w.id} className="flex-row items-start gap-2">
                      <View className="flex-1">
                        <AppText className="text-sm text-red-700" style={{ fontFamily: fontFor("en") }}>• {plain(w.text)}</AppText>
                        {translated ? <AppText className="ml-3 text-sm text-red-600">{plain(translated)}</AppText> : null}
                      </View>
                      <Pressable onPress={() => openSOS(t)} hitSlop={8} accessibilityRole="button" accessibilityLabel={t("sosTitle")}
                        className="h-8 w-8 items-center justify-center rounded-full bg-alert">
                        <Phone size={14} color="#ffffff" />
                      </Pressable>
                    </View>
                  );
                })}
                <Pressable onPress={() => Linking.openURL(`tel:${home.emergency_number}`)}
                  className="mt-2 flex-row items-center gap-2 self-start rounded-full bg-alert px-4 py-2">
                  <Phone size={16} color="#ffffff" />
                  <AppText weight="bold" className="text-white">{t("emergency", { number: home.emergency_number })}</AppText>
                </Pressable>
              </View>
            </Notice>
          ) : null}

          {home && approved && home.missed_count > 0 ? (
            <Notice tone="red" icon={<AlertTriangle size={18} color={colors.alert} />}>{t("statusMissed", { n: String(home.missed_count) })}</Notice>
          ) : home && !approved && (home.status === "pending_review" || home.status === "processing" || home.status === "queued") ? (
            <Notice tone="amber" icon={<Clock size={18} color={colors.warn} />}>{t("statusWaiting")}</Notice>
          ) : null}

          {home && !approved ? <UploadStatus status={home.status} onChange={() => load(selected)} /> : null}
        </View>

        {approved ? (
          <>
            <DateStrip selected={selected} onSelect={(d) => { setSelected(d); setDay(null); }} lang={lang} />

            <View className="px-5">
              <AppText weight="bold" className="mb-3 text-lg text-ink">{t("yourSchedule")}</AppText>
              {!day ? <Spinner /> : null}
              {day && tasks.length === 0 ? (
                <View className="items-center rounded-2xl border border-dashed border-line px-4 py-6">
                  <AppText className="text-muted">{t("nothingDue")}</AppText>
                  {!day.is_today ? (
                    <Button small variant="secondary" className="mt-3" title={t("backToToday")}
                      onPress={() => { const d = iso(new Date()); setSelected(d); setDay(null); }} />
                  ) : null}
                </View>
              ) : null}

              {tasks.map((task, i) => {
                const isMed = task.type === "med";
                const done = task.status === "completed" || task.status === "taken_late";
                const food = task.food?.[lang] ?? task.food?.en;
                const canUndo = done && (session?.role === "patient" || task.marked_by_id === session?.id);
                const last = i === tasks.length - 1;
                return (
                  <View key={task.id} className="flex-row gap-3">
                    {/* time rail */}
                    <View className="w-16 items-end">
                      <AppText className="pt-4 text-xs text-muted" style={{ fontFamily: fontFor("en", "semibold") }}>
                        {formatTime12(task.time)}
                      </AppText>
                      {!last ? <View className="mr-1 mt-2 w-px flex-1 bg-line" /> : null}
                    </View>

                    <View className={`mb-3 flex-1 rounded-2xl border p-4 ${task.status === "missed" ? "border-red-200 bg-white" : done ? "border-mint bg-mint" : "border-line bg-white"}`}>
                      <View className="flex-row items-center gap-3">
                        <View className={`h-10 w-10 items-center justify-center rounded-xl ${isMed ? "bg-brand-dark" : "bg-marigold"}`}>
                          {isMed ? <Pill size={20} color="#f4efe2" /> : task.type === "appointment"
                            ? <Stethoscope size={20} color={colors.ink} /> : <CalendarDays size={20} color={colors.ink} />}
                        </View>
                        <View className="flex-1">
                          {isMed ? (
                            // Drug name + dose exactly as written, never translated
                            <AppText className={`text-base ${done ? "text-brand-dark" : "text-ink"}`} style={{ fontFamily: fontFor("en", "semibold") }}>{task.title}</AppText>
                          ) : (
                            <>
                              <AppText weight="semibold" className="text-xs uppercase tracking-wide text-marigold-ink">{t(task.type as StringKey)}</AppText>
                              <AppText weight="semibold" className="text-base text-ink">{plain(task.text?.[lang] ?? task.text?.en ?? task.title)}</AppText>
                            </>
                          )}
                          {food ? <AppText className="text-sm text-muted">{food}</AppText> : null}
                        </View>
                        {isMed ? <Badge label={t(task.status)} tone={TONE[task.status]} /> : null}
                      </View>

                      {isMed && day?.is_today ? (
                        done ? (
                          <View className="mt-3 flex-row items-center justify-between">
                            <AppText className="flex-1 text-xs text-muted">{task.marked_by ? t("markedByShort", { name: task.marked_by }) : ""}</AppText>
                            {canUndo ? (
                              <Pressable onPress={() => mark(task, false)} disabled={saving === task.id}
                                className="flex-row items-center gap-1 rounded-full border border-line bg-white px-3 py-1.5">
                                <Undo2 size={14} color={colors.ink} />
                                <AppText weight="semibold" className="text-xs text-ink">{t("undo")}</AppText>
                              </Pressable>
                            ) : null}
                          </View>
                        ) : (
                          <Pressable onPress={() => mark(task, true)} disabled={saving === task.id} accessibilityRole="button"
                            className={`mt-3 flex-row items-center justify-center gap-2 rounded-full bg-brand py-3 ${saving === task.id ? "opacity-60" : ""}`}>
                            <Check size={18} color="#ffffff" strokeWidth={3} />
                            <AppText weight="bold" className="text-white">{t("doseTaken")}</AppText>
                          </Pressable>
                        )
                      ) : null}
                    </View>
                  </View>
                );
              })}
            </View>
          </>
        ) : null}
      </ScrollView>
    </Screen>
  );
}
