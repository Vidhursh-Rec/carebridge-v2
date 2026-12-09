// Screen 2 — Login (V2).
// From the sheet's QR (deep link): code already filled -> phone (+ consent) -> OTP (verifies itself at 6 digits).
// Without a QR: Patient / Family / Doctor tabs. Returning users: phone -> OTP.
// Doctor: ID (remembered on this phone) + password (eye to show it), OTP rarely.
import * as SecureStore from "expo-secure-store";
import { router, useLocalSearchParams } from "expo-router";
import { ArrowLeft, Check, CheckCircle2, MessageSquareText, Pencil } from "lucide-react-native";
import { useEffect, useState } from "react";
import { Image, KeyboardAvoidingView, Platform, Pressable, ScrollView, View } from "react-native";

import { LanguageButton } from "@/components/LanguageButton";
import { AppText, Button, Field, Notice, OtpBoxes, PasswordField, PhoneField, Screen, Segmented } from "@/components/ui";
import { api, ApiError, randomId } from "@/lib/api";
import { LOGO_SYMBOL } from "@/lib/brand";
import { StringKey } from "@/lib/i18n";
import { toSession, useSession, useT } from "@/lib/session";
import { colors } from "@/lib/theme";

type Mode = "patient" | "family" | "doctor";
type Step = "details" | "otp";
const DEVICE_KEY = "carebridge.device";
const DOCTOR_ID_KEY = "carebridge.doctorId";

async function deviceId(): Promise<string> {
  let id = await SecureStore.getItemAsync(DEVICE_KEY);
  if (!id) {
    id = randomId();
    await SecureStore.setItemAsync(DEVICE_KEY, id);
  }
  return id;
}

const ERRORS: Record<string, StringKey> = {
  BAD_OTP: "wrongOtp", LOCKED: "locked", TOO_MANY_CODES: "locked", BAD_CODE: "badSheetCode",
  BAD_INVITE: "badInvite", PHONE_TAKEN: "phoneTaken", CONSENT_REQUIRED: "consentNeeded",
};

export default function Login() {
  const t = useT();
  const { language, signIn } = useSession();
  // QR / invite link (carebridge://claim?k=… or carebridge://join?i=…) lands here with the code filled in.
  const params = useLocalSearchParams<{ mode?: Mode; code?: string }>();
  const fromLink = !!params.code;
  const [mode, setMode] = useState<Mode>(params.mode ?? "patient");
  const [firstTime, setFirstTime] = useState(fromLink);
  const [step, setStep] = useState<Step>("details");
  const [code, setCode] = useState(params.code ?? "");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [consent, setConsent] = useState(false);
  const [phoneHint, setPhoneHint] = useState("");
  const [staffId, setStaffId] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const lang = language ?? "en";
  const needsConsent = firstTime && mode !== "doctor";

  useEffect(() => {
    SecureStore.getItemAsync(DOCTOR_ID_KEY).then((id) => { if (id) setStaffId(id); }).catch(() => {});
  }, []);

  function reset(m: Mode) {
    setMode(m); setStep("details"); setOtp(""); setError(null);
  }

  function fail(e: unknown) {
    if (e instanceof ApiError && e.status === 0) return setError(t("networkError"));
    const key = e instanceof ApiError && e.code ? ERRORS[e.code] : undefined;
    setError(key ? t(key) : t("loginFailed"));
  }

  async function done(r: any) {
    if (r.role === "doctor") await SecureStore.setItemAsync(DOCTOR_ID_KEY, staffId.trim()).catch(() => {});
    await signIn(toSession(r));
    router.replace(r.role === "doctor" ? "/doctor" : "/patient");
  }

  async function sendDetails() {
    setError(null);
    const missing = mode === "doctor" ? !staffId.trim() || !password
      : !phone.trim() || (firstTime && !code.trim()) || (firstTime && mode === "family" && !name.trim());
    if (missing) return setError(t("fillAll"));
    if (needsConsent && !consent) return setError(t("consentNeeded"));
    setBusy(true);
    try {
      let r: any;
      if (mode === "doctor") {
        r = await api("/auth/staff/login", { body: { role: "doctor", id: staffId.trim(), password, device_id: await deviceId() } });
        if (r.token) return await done(r);
      } else if (!firstTime) {
        r = await api("/auth/otp/request", { body: { role: mode, phone: phone.trim(), language: lang } });
      } else if (mode === "patient") {
        r = await api("/auth/patient/claim", { body: { code: code.trim(), phone: phone.trim(), language: lang } });
      } else {
        r = await api("/auth/family/join", { body: { code: code.trim(), name: name.trim(), phone: phone.trim(), language: lang } });
      }
      setPhoneHint(r.phone_hint ?? "");
      setStep("otp");
      setWait(30);
    } catch (e) {
      fail(e);
    } finally {
      setBusy(false);
    }
  }

  async function verify(value = otp) {
    setError(null);
    const o = value.trim();
    if (o.length < 6) return setError(t("fillAll"));
    setBusy(true);
    try {
      const r = mode === "doctor"
        ? await api("/auth/staff/verify", { body: { role: "doctor", id: staffId.trim(), device_id: await deviceId(), otp: o } })
        : !firstTime
          ? await api("/auth/otp/verify", { body: { role: mode, phone: phone.trim(), otp: o, language: lang } })
          : mode === "patient"
            ? await api("/auth/patient/claim/verify", { body: { code: code.trim(), phone: phone.trim(), otp: o, consent, language: lang } })
            : await api("/auth/family/join/verify", { body: { code: code.trim(), name: name.trim(), phone: phone.trim(), otp: o, consent, language: lang } });
      await done(r);
    } catch (e) {
      fail(e);
      setOtp("");
    } finally {
      setBusy(false);
    }
  }

  // Verifies by itself once all 6 digits are in.
  function onOtp(digits: string) {
    setOtp(digits);
    if (digits.length === 6 && !busy) verify(digits);
  }

  // Resend after 30 s (the server also limits codes per phone).
  const [wait, setWait] = useState(0);
  useEffect(() => {
    if (wait <= 0) return;
    const id = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(id);
  }, [wait]);

  async function resend() {
    setOtp("");
    await sendDetails();
  }

  // Consent: one compact line with a tick (full notice under it), like "By continuing, I accept…".
  const consentBox = needsConsent ? (
    <Pressable onPress={() => setConsent(!consent)} className="mt-1 flex-row gap-3 py-2"
      accessibilityRole="checkbox" accessibilityState={{ checked: consent }}>
      <View className={`mt-0.5 h-5 w-5 items-center justify-center rounded border ${consent ? "border-brand bg-brand" : "border-line bg-white"}`}>
        {consent ? <Check size={14} color="#ffffff" /> : null}
      </View>
      <View className="flex-1">
        <AppText weight="semibold" className="text-sm text-ink">{t("consentAgree")}</AppText>
        <AppText className="mt-0.5 text-xs leading-5 text-muted">{t("consentText")}</AppText>
      </View>
    </Pressable>
  ) : null;

  const editNumber = () => { setStep("details"); setOtp(""); setError(null); };

  return (
    <Screen>
      <KeyboardAvoidingView className="flex-1" behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <ScrollView contentContainerClassName="flex-grow px-6 pb-8 pt-2" keyboardShouldPersistTaps="handled">
          <View className="flex-row items-center justify-between">
            {step === "otp" ? (
              <Pressable onPress={editNumber} hitSlop={10} accessibilityRole="button" accessibilityLabel={t("back")} className="py-2 pr-4">
                <ArrowLeft size={22} color={colors.ink} />
              </Pressable>
            ) : <View />}
            <LanguageButton />
          </View>

          {step === "details" ? (
            <>
              <Image source={LOGO_SYMBOL} accessibilityLabel="CareBridge" resizeMode="contain"
                style={{ width: 72, height: 72, alignSelf: "center", marginTop: 12 }} />
              <AppText weight="bold" className="mt-8 text-2xl text-ink">{t("loginTitle")}</AppText>
              <AppText className="mt-1 text-sm text-muted">{t("loginSubtitle")}</AppText>

              <View className="mt-6">
                {fromLink ? (
                  // Came from the QR / invite link: code already in, no switches.
                  <View className="flex-row items-center gap-2 rounded-xl bg-mint px-3 py-3">
                    <CheckCircle2 size={20} color={colors.brand} />
                    <View className="flex-1">
                      <AppText weight="semibold" className="text-sm text-brand-dark">
                        {t(mode === "family" ? "codeFromInvite" : "codeFromSheet")}
                      </AppText>
                      <AppText className="text-xs text-muted">{code}</AppText>
                    </View>
                  </View>
                ) : (
                  <Segmented value={mode} onChange={reset} options={[
                    { value: "patient", label: t("patient") },
                    { value: "family", label: t("family") },
                    { value: "doctor", label: t("doctor") },
                  ]} />
                )}
              </View>

              <View className="mt-6">
                {mode === "doctor" ? (
                  <>
                    <Field label={t("staffId")} value={staffId} onChangeText={setStaffId} autoCapitalize="characters"
                      autoComplete="username" textContentType="username" />
                    <PasswordField label={t("password")} value={password} onChangeText={setPassword}
                      onSubmitEditing={sendDetails} returnKeyType="go" />
                  </>
                ) : (
                  <>
                    {firstTime && !fromLink ? (
                      <>
                        <Field
                          label={t(mode === "patient" ? "sheetCode" : "inviteCode")}
                          value={code}
                          onChangeText={setCode}
                          autoCapitalize="characters"
                          autoCorrect={false}
                          placeholder="XXXX-XXXX-XXXX"
                        />
                        <AppText className="-mt-1 mb-3 text-xs text-muted">
                          {t(mode === "patient" ? "sheetCodeHint" : "inviteCodeHint")}
                        </AppText>
                      </>
                    ) : null}
                    {firstTime && mode === "family" ? (
                      <Field label={t("yourName")} value={name} onChangeText={setName} autoCapitalize="words" maxLength={60} />
                    ) : null}
                    <PhoneField label={t("mobileNumber")} value={phone} onChangeText={setPhone} autoFocus={fromLink} />
                    {!fromLink ? (
                      <Pressable onPress={() => { setFirstTime(!firstTime); setError(null); }} className="-mt-1 self-end py-1">
                        <AppText weight="semibold" className="text-xs text-brand">
                          {t(firstTime ? "haveAccountLink" : mode === "patient" ? "haveSheetLink" : "haveInviteLink")}
                        </AppText>
                      </Pressable>
                    ) : null}
                    {consentBox}
                  </>
                )}

                {error ? <View className="mt-3"><Notice tone="red">{error}</Notice></View> : null}
                <Button title={mode === "doctor" ? t("login") : t("requestOtp")} onPress={sendDetails} loading={busy} className="mt-5" />
              </View>
            </>
          ) : (
            <View className="items-center">
              <View className="mt-10 h-28 w-28 items-center justify-center rounded-full bg-mint">
                <MessageSquareText size={44} color={colors.brand} strokeWidth={1.75} />
              </View>
              <AppText weight="bold" className="mt-8 text-center text-2xl text-ink">{t("verifyNumber")}</AppText>
              <AppText className="mt-2 text-center text-sm text-muted">{t("otpSentTo")}</AppText>
              <Pressable onPress={editNumber} className="mt-1 flex-row items-center gap-1.5 py-1" accessibilityRole="button">
                <AppText weight="semibold" className="text-base text-ink">{phoneHint}</AppText>
                <Pencil size={14} color={colors.muted} />
              </Pressable>

              <View className="mt-6 w-full">
                <OtpBoxes value={otp} onChange={onOtp} />
              </View>

              <View className="mt-3 flex-row items-center gap-1">
                <AppText className="text-sm text-muted">{t("noCode")}</AppText>
                <Pressable onPress={resend} disabled={wait > 0 || busy} className="py-1">
                  <AppText weight="semibold" className={`text-sm ${wait > 0 ? "text-muted" : "text-brand"}`}>
                    {wait > 0 ? t("resendIn", { s: String(wait) }) : t("resendCode")}
                  </AppText>
                </Pressable>
              </View>

              {error ? <View className="mt-3 w-full"><Notice tone="red">{error}</Notice></View> : null}
              <Button title={t("verify")} onPress={() => verify()} loading={busy} disabled={otp.length < 6} className="mt-6 w-full" />
            </View>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
