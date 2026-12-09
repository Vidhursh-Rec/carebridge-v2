// Splash — Night Desk bottle background, the logo mark and the name. ~1.8 s, or tap anywhere to skip.
// Logged in → home; otherwise → language picker (language-first).
import { router } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useCallback, useEffect, useRef } from "react";
import { Image, Pressable, View } from "react-native";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";

import { AppText } from "@/components/ui";
import { SPLASH_MARK } from "@/lib/brand";
import { fontFor } from "@/lib/i18n";
import { useSession } from "@/lib/session";
import { colors } from "@/lib/theme";

const EASE_OUT = Easing.bezier(0.23, 1, 0.32, 1);
const SPLASH_MS = 1800;

export default function Splash() {
  const { session } = useSession();
  const reduced = useReducedMotion();
  const intro = useSharedValue(reduced ? 1 : 0);
  const left = useRef(false);

  const go = useCallback(() => {
    if (left.current) return;
    left.current = true;
    if (session) router.replace(session.role === "doctor" ? "/doctor" : "/patient");
    else router.replace("/language");
  }, [session]);

  useEffect(() => {
    if (!reduced) intro.set(withTiming(1, { duration: 500, easing: EASE_OUT }));
    const timer = setTimeout(go, SPLASH_MS);
    return () => clearTimeout(timer);
  }, [reduced, intro, go]);

  const introStyle = useAnimatedStyle(() => ({
    opacity: intro.get(),
    transform: [{ scale: 0.92 + 0.08 * intro.get() }],
  }));

  return (
    <Pressable onPress={go} accessibilityRole="button" accessibilityLabel="Skip" style={{ flex: 1, backgroundColor: colors.brandDark }}>
      <StatusBar style="light" />
      <View className="flex-1 items-center justify-center px-8">
        <Animated.View style={introStyle} className="items-center">
          <Image source={SPLASH_MARK} accessibilityIgnoresInvertColors resizeMode="contain" style={{ width: 180, height: 180 }} />
          <AppText className="mt-2" style={{ fontFamily: fontFor("en", "bold"), fontSize: 32, letterSpacing: -0.5, color: "#f4efe2" }}>
            CareBridge
          </AppText>
          <AppText className="mt-1 text-sm" style={{ fontFamily: fontFor("en"), color: colors.marigold }}>
            From Discharge to Recovery
          </AppText>
        </Animated.View>
      </View>
      <AppText className="mb-10 text-center text-xs" style={{ fontFamily: fontFor("en"), color: "#9fb0a8" }}>
        Tap to continue
      </AppText>
    </Pressable>
  );
}
