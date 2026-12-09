// One-tap emergency: 112 (all emergencies) or 108 (ambulance). Used in the header of every
// patient / family screen and beside every warning sign.
import { Alert, Linking } from "react-native";

import { StringKey } from "./i18n";

export function openSOS(t: (k: StringKey, v?: Record<string, string>) => string) {
  Alert.alert(t("sosTitle"), t("sosBody"), [
    { text: t("sos112"), style: "destructive", onPress: () => Linking.openURL("tel:112") },
    { text: t("sos108"), onPress: () => Linking.openURL("tel:108") },
    { text: t("back"), style: "cancel" },
  ]);
}
