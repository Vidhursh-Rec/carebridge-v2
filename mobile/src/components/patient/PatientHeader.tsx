// Top bar on every patient / family tab: title, SOS (112 / 108), language button, log out.
import { router } from "expo-router";
import { LogOut, Phone } from "lucide-react-native";
import { Pressable, View } from "react-native";

import { LanguageButton } from "@/components/LanguageButton";
import { AppText } from "@/components/ui";
import { useSession, useT } from "@/lib/session";
import { openSOS } from "@/lib/sos";
import { colors } from "@/lib/theme";

export function PatientHeader({ title }: { title: string }) {
  const t = useT();
  const { signOut } = useSession();
  return (
    <View className="flex-row items-center gap-2 border-b border-line px-5 py-3">
      <AppText weight="bold" className="flex-1 text-xl" numberOfLines={1}>
        {title}
      </AppText>
      <Pressable onPress={() => openSOS(t)} accessibilityRole="button" accessibilityLabel={t("sosTitle")}
        className="flex-row items-center gap-1 rounded-full bg-alert px-3 py-1.5">
        <Phone size={14} color="#ffffff" />
        <AppText weight="bold" className="text-xs text-white">SOS</AppText>
      </Pressable>
      <LanguageButton />
      <Pressable
        onPress={async () => { await signOut(); router.replace("/login"); }}
        accessibilityLabel={t("logout")}
        className="p-2"
      >
        <LogOut size={20} color={colors.muted} />
      </Pressable>
    </View>
  );
}
