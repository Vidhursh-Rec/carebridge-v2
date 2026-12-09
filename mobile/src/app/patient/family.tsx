// Family tab. Patient: invite family on WhatsApp (one-time code), cancel open invites, remove members.
// Family member: sees who else is in the family.
import { useFocusEffect } from "expo-router";
import { Send, Trash2, Users } from "lucide-react-native";
import { useCallback, useState } from "react";
import { Alert, Linking, RefreshControl, ScrollView, Share, View } from "react-native";

import { PatientHeader } from "@/components/patient/PatientHeader";
import { AppText, Button, Card, Notice, Screen, SectionHeader, Spinner } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { formatDateLang, formatTime12, Lang } from "@/lib/i18n";
import { useLang, useSession, useT } from "@/lib/session";
import { colors } from "@/lib/theme";

type Member = { id: string; name: string; phone: string; is_me: boolean };
type Invite = { id: string; expires_at: string; state: "open" | "used" | "revoked" };

function localTime(lang: Lang, iso: string): string {
  const d = new Date(iso);
  const day = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  return `${formatDateLang(lang, day)}, ${formatTime12(`${d.getHours()}:${d.getMinutes()}`)}`;
}

export default function FamilyTab() {
  const t = useT();
  const lang = useLang();
  const { session } = useSession();
  const isPatient = session?.role === "patient";
  const [members, setMembers] = useState<Member[] | null>(null);
  const [invites, setInvites] = useState<Invite[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setMembers(await api<Member[]>("/family/members"));
      if (isPatient) {
        const all = await api<Invite[]>("/family/invites");
        setInvites(all.filter((i) => i.state === "open" && new Date(i.expires_at) > new Date()));
      }
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError && e.status === 0 ? t("networkError") : e instanceof Error ? e.message : String(e));
    }
  }, [isPatient, t]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  async function invite() {
    setBusy(true);
    setError(null);
    try {
      const r = await api<{ share_text: string }>("/family/invites", { method: "POST" });
      const wa = `whatsapp://send?text=${encodeURIComponent(r.share_text)}`;
      // WhatsApp if installed, otherwise the phone's share sheet.
      try {
        await Linking.openURL(wa);
      } catch {
        await Share.share({ message: r.share_text });
      }
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  async function cancelInvite(id: string) {
    await api(`/family/invites/${id}`, { method: "DELETE" }).catch(() => {});
    load();
  }

  function remove(m: Member) {
    Alert.alert(t("remove"), t("removeConfirm", { name: m.name }), [
      { text: t("back"), style: "cancel" },
      {
        text: t("remove"), style: "destructive",
        onPress: async () => { await api(`/family/members/${m.id}`, { method: "DELETE" }).catch(() => {}); load(); },
      },
    ]);
  }

  return (
    <Screen header={<PatientHeader title={t("tabFamily")} />}>
      <ScrollView
        contentContainerClassName="p-5 pb-10"
        refreshControl={<RefreshControl refreshing={refreshing} tintColor={colors.brand}
          onRefresh={async () => { setRefreshing(true); await load(); setRefreshing(false); }} />}
      >
        {isPatient ? (
          <>
            <Button title={t("inviteFamily")} variant="green" onPress={invite} loading={busy}
              icon={<Send size={18} color="#ffffff" />} />
            <AppText className="mt-2 text-sm text-muted">{t("inviteHelp")}</AppText>
          </>
        ) : null}
        {error ? <View className="mt-3"><Notice tone="red">{error}</Notice></View> : null}

        <SectionHeader>{t("members")}</SectionHeader>
        {!members ? <Spinner /> : null}
        {members && members.length === 0 ? <Notice tone="gray">{t("noFamily")}</Notice> : null}
        {members?.map((m) => (
          <Card key={m.id} className="mb-3">
            <View className="flex-row items-center gap-3">
              <Users size={20} color={colors.brand} />
              <View className="flex-1">
                <AppText weight="semibold" className="text-base">{m.is_me ? `${m.name} (${t("you")})` : m.name}</AppText>
                <AppText className="text-sm text-muted">{m.phone}</AppText>
              </View>
              {isPatient ? (
                <Button title={t("remove")} variant="danger" small onPress={() => remove(m)}
                  icon={<Trash2 size={16} color={colors.alert} />} />
              ) : null}
            </View>
          </Card>
        ))}

        {isPatient && invites.length ? (
          <>
            <SectionHeader>{t("openInvites")}</SectionHeader>
            {invites.map((i) => (
              <Card key={i.id} className="mb-3">
                <View className="flex-row items-center gap-3">
                  <AppText className="flex-1 text-sm text-ink">
                    {t("inviteOpenUntil", { time: localTime(lang, i.expires_at) })}
                  </AppText>
                  <Button title={t("cancelInvite")} variant="secondary" small onPress={() => cancelInvite(i.id)} />
                </View>
              </Card>
            ))}
          </>
        ) : null}
      </ScrollView>
    </Screen>
  );
}
