import AsyncStorage from "@react-native-async-storage/async-storage";
import * as SecureStore from "expo-secure-store";
import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";

import { api, setAuth } from "./api";
import { cancelDoseReminders } from "./notifications";
import { Lang, StringKey, translate } from "./i18n";

export type Role = "patient" | "family" | "doctor";

export type Session = {
  token: string;
  refreshToken: string;
  role: Role;
  id: string;
  name: string;
  patientId?: string;
};

type Ctx = {
  ready: boolean;
  language: Lang | null; // null until chosen on the splash screen
  setLanguage: (lang: Lang) => Promise<void>;
  session: Session | null;
  signIn: (s: Session) => Promise<void>;
  signOut: () => Promise<void>;
};

const SessionContext = createContext<Ctx | null>(null);
const SESSION_KEY = "carebridge.session";
const LANGUAGE_KEY = "carebridge.language";

export function SessionProvider({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [language, setLang] = useState<Lang | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const signingOut = useRef(false);
  const current = useRef<Session | null>(null);
  current.current = session;

  const signOut = useCallback(async () => {
    if (signingOut.current) return;
    signingOut.current = true;
    // Stop this phone getting alerts for a patient it's no longer logged into.
    // Only family phones register for missed-dose push.
    if (current.current?.role === "family") {
      await api("/auth/push-token", { method: "PATCH", body: { token: null } }).catch(() => {});
    }
    await api("/auth/logout", { method: "POST" }).catch(() => {}); // ends the session on the server
    signingOut.current = false;
    await cancelDoseReminders().catch(() => {});
    setAuth(null);
    setSession(null);
    await SecureStore.deleteItemAsync(SESSION_KEY);
  }, []);

  // Keep tokens in secure storage; the API module refreshes the access token by itself.
  const attach = useCallback(
    (s: Session) => {
      setAuth({ token: s.token, refreshToken: s.refreshToken }, {
        unauthorized: () => { signOut(); },
        refreshed: (tk) => {
          const next = { ...s, token: tk.token, refreshToken: tk.refreshToken };
          SecureStore.setItemAsync(SESSION_KEY, JSON.stringify(next)).catch(() => {});
          s = next;
        },
      });
    },
    [signOut],
  );

  const signIn = useCallback(
    async (s: Session) => {
      attach(s);
      setSession(s);
      await SecureStore.setItemAsync(SESSION_KEY, JSON.stringify(s));
    },
    [attach],
  );

  const setLanguage = useCallback(async (lang: Lang) => {
    setLang(lang);
    await AsyncStorage.setItem(LANGUAGE_KEY, lang);
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [savedLang, savedSession] = await Promise.all([
          AsyncStorage.getItem(LANGUAGE_KEY),
          SecureStore.getItemAsync(SESSION_KEY),
        ]);
        if (savedLang) setLang(savedLang as Lang);
        if (savedSession) {
          const s: Session = JSON.parse(savedSession);
          if (s.refreshToken && (s.role === "patient" || s.role === "family" || s.role === "doctor")) {
            attach(s);
            setSession(s);
          } else {
            await SecureStore.deleteItemAsync(SESSION_KEY); // V1 session: log in again
          }
        }
      } finally {
        setReady(true);
      }
    })();
  }, [attach]);

  const value = useMemo(
    () => ({ ready, language, setLanguage, session, signIn, signOut }),
    [ready, language, setLanguage, session, signIn, signOut],
  );
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): Ctx {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error("useSession must be used inside SessionProvider");
  return ctx;
}

/** Language for the current screen. Doctor screens are always English. */
export function useLang(): Lang {
  const { language, session } = useSession();
  if (session?.role === "doctor") return "en";
  return language ?? "en";
}

export function useT() {
  const lang = useLang();
  return useCallback((key: StringKey, vars?: Record<string, string>) => translate(lang, key, vars), [lang]);
}

/** Login response from the API -> session. */
export function toSession(r: any): Session {
  return { token: r.token, refreshToken: r.refresh_token, role: r.role, id: r.id, name: r.name, patientId: r.patient_id };
}
