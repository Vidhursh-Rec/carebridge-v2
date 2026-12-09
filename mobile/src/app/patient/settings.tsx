// Screen 7 — Settings: language, and privacy (withdraw consent = log out everywhere).
import { CheckCircle2 } from "lucide-react-native";
import { router } from "expo-router";
import { useState } from "react";
import { Alert, ScrollView, View } from "react-native";

import { LanguageTiles } from "@/components/LanguageTiles";
import { PatientHeader } from "@/components/patient/PatientHeader";
import { AppText, Button, Notice, Screen, SectionHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { Lang } from "@/lib/i18n";
import { useSession, useT } from "@/lib/session";
import { colors } from "@/lib/theme";

export default function SettingsTab() {
  const t = useT();
  const { language, setLanguage, signOut } = useSession();
  const [saved, setSaved] = useState(false);

  async function choose(lang: Lang) {
    setSaved(false);
    await setLanguage(lang);
    try {
      await api("/auth/language", { method: "PATCH", body: { language: lang } });
    } catch {
      // Saved on the device; the server copy is refreshed on next login.
    }
    setSaved(true);
  }

  function withdraw() {
    Alert.alert(t("withdrawConsent"), t("withdrawConfirm"), [
      { text: t("back"), style: "cancel" },
      {
        text: t("withdrawConsent"), style: "destructive",
        onPress: async () => {
          await api("/me/consents/withdraw", { method: "POST" }).catch(() => {});
          await signOut();
          router.replace("/login");
        },
      },
    ]);
  }

  return (
    <Screen header={<PatientHeader title={t("tabSettings")} />}>
      <ScrollView contentContainerClassName="p-5">
        <SectionHeader>{t("language")}</SectionHeader>
        <LanguageTiles value={language ?? "en"} onChange={choose} />
        {saved ? (
          <View className="mt-4">
            <Notice tone="green" icon={<CheckCircle2 size={18} color={colors.brand} />}>{t("saved")}</Notice>
          </View>
        ) : null}
        <SectionHeader>{t("privacy")}</SectionHeader>
        <AppText className="mb-3 text-sm text-muted">{t("consentText")}</AppText>
        <Button title={t("withdrawConsent")} variant="danger" onPress={withdraw} />
      </ScrollView>
    </Screen>
  );
}
