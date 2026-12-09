// Language choice as plain text rows (no flag pictures): native name big, English name small.
import { Check } from "lucide-react-native";
import { Pressable, View } from "react-native";

import { AppText } from "@/components/ui";
import { fontFor, Lang, LANGUAGES } from "@/lib/i18n";
import { colors } from "@/lib/theme";

const NAMES: Record<Lang, string> = { en: "English", ta: "Tamil", hi: "Hindi" };
const GLYPH: Record<Lang, string> = { en: "Aa", ta: "அ", hi: "अ" };

export function LanguageTiles({ value, onChange }: { value: Lang; onChange: (l: Lang) => void }) {
  return (
    <View className="gap-3">
      {LANGUAGES.map((l) => {
        const active = l.code === value;
        return (
          <Pressable
            key={l.code}
            onPress={() => onChange(l.code)}
            accessibilityRole="radio"
            accessibilityState={{ selected: active }}
            className={`flex-row items-center gap-4 rounded-2xl border-2 px-4 py-3.5 ${active ? "border-brand bg-mint" : "border-line bg-white"}`}
          >
            <View className={`h-12 w-12 items-center justify-center rounded-xl ${active ? "bg-brand" : "bg-surface"}`}>
              <AppText style={{ fontFamily: fontFor(l.code, "bold"), fontSize: 20, color: active ? "#ffffff" : colors.ink }}>
                {GLYPH[l.code]}
              </AppText>
            </View>
            <View className="flex-1">
              <AppText className="text-lg text-ink" style={{ fontFamily: fontFor(l.code, "semibold") }}>{l.label}</AppText>
              {l.code !== "en" ? <AppText className="text-xs text-muted">{NAMES[l.code]}</AppText> : null}
            </View>
            <View className={`h-6 w-6 items-center justify-center rounded-full border-2 ${active ? "border-brand bg-brand" : "border-line bg-white"}`}>
              {active ? <Check size={14} color="#ffffff" strokeWidth={3} /> : null}
            </View>
          </Pressable>
        );
      })}
    </View>
  );
}
