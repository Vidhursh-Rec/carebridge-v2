// Language picker. Shown after the splash on every launch when not logged in (saved choice
// pre-selected), and reopened from the language button at the top of other screens.
import { Redirect, router, useLocalSearchParams } from "expo-router";
import { BellRing, ShieldCheck, Users } from "lucide-react-native";
import { useState } from "react";
import { Image, ScrollView, View } from "react-native";

import { LanguageTiles } from "@/components/LanguageTiles";
import { AppText, Button, Screen } from "@/components/ui";
import { api } from "@/lib/api";
import { LOGO_SYMBOL } from "@/lib/brand";
import { colors } from "@/lib/theme";
import { fontFor, Lang, translate } from "@/lib/i18n";
import { useSession } from "@/lib/session";

const PROMISES = [
  { key: "promiseApproved", Icon: ShieldCheck },
  { key: "promiseReminders", Icon: BellRing },
  { key: "promiseFamily", Icon: Users },
] as const;

export default function Splash() {
  const { change } = useLocalSearchParams<{ change?: string }>(); // opened from a language button
  const { language, setLanguage, session } = useSession();
  const [choice, setChoice] = useState<Lang>(language ?? "en");

  if (session && (!change || session.role === "doctor")) {
    return <Redirect href={session.role === "doctor" ? "/doctor" : "/patient"} />;
  }

  async function confirm() {
    await setLanguage(choice);
    if (!session) return router.replace("/login");
    try {
      await api("/auth/language", { method: "PATCH", body: { language: choice } }); // server sends messages in it
    } catch {
      // Device language is already saved; the server copy is updated again on next login.
    }
    router.replace("/patient");
  }

  return (
    <Screen>
      <ScrollView contentContainerClassName="flex-grow justify-between px-6 pb-8 pt-8">
        <View className="items-center">
          {/* Brand mascot, big, in a soft mint circle */}
          <View className="h-44 w-44 items-center justify-center rounded-full bg-mint">
            <Image source={LOGO_SYMBOL} accessibilityLabel="CareBridge" resizeMode="contain" style={{ width: 128, height: 128 }} />
          </View>
          <AppText className="mt-4 text-3xl text-ink" style={{ fontFamily: fontFor("en", "bold"), letterSpacing: -0.5 }}>CareBridge</AppText>
          <AppText className="mt-1 text-center text-base text-muted">{translate(choice, "tagline")}</AppText>

          {/* What the app does, in the chosen language */}
          <View className="mt-7 w-full gap-3">
            {PROMISES.map(({ key, Icon }) => (
              <View key={key} className="flex-row items-center gap-3">
                <View className="h-9 w-9 items-center justify-center rounded-full bg-white">
                  <Icon size={18} color={colors.brand} />
                </View>
                <AppText className="flex-1 text-sm text-ink" style={{ fontFamily: fontFor(choice) }}>{translate(choice, key)}</AppText>
              </View>
            ))}
          </View>
        </View>

        <View className="mt-8">
          {/* Always shown, in the chosen language (English included). */}
          <AppText className="mb-4 text-2xl text-ink" style={{ fontFamily: fontFor(choice, "bold") }}>
            {translate(choice, "chooseLanguage")}
          </AppText>

          <LanguageTiles value={choice} onChange={setChoice} />

          <Button
            title={translate(choice, "continue")}
            className="mt-6"
            onPress={confirm}
          />
        </View>
      </ScrollView>
    </Screen>
  );
}
