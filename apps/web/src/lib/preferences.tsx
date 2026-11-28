"use client";

import { setErrorLocale } from "@zorvak/api-client";
import { createContext, useCallback, useContext, useEffect, useSyncExternalStore, type ReactNode } from "react";

export type Locale = "en" | "ar";
export type Theme = "system" | "light" | "dark";
const eventName = "falay-preferences";
function subscribe(listener: () => void) {
  window.addEventListener("storage", listener);
  window.addEventListener(eventName, listener);
  return () => { window.removeEventListener("storage", listener); window.removeEventListener(eventName, listener); };
}
function stored(key: string, fallback: string) {
  try { return localStorage.getItem(key) ?? fallback; } catch { return fallback; }
}
// Memory fallback keeps controls usable when browser storage is blocked.
const memory: Record<string, string> = {};
function read(key: string, fallback: string) { return memory[key] ?? stored(key, fallback); }
function save(key: string, value: string) {
  try { localStorage.setItem(key, value); delete memory[key]; }
  catch { memory[key] = value; }
  window.dispatchEvent(new Event(eventName));
}
type Preferences = { locale: Locale; theme: Theme; setLocale: (v: Locale) => void; setTheme: (v: Theme) => void };
const Context = createContext<Preferences>({ locale: "en", theme: "system", setLocale: () => {}, setTheme: () => {} });
export function PreferencesProvider({ children }: { children: ReactNode }) {
  const language = useSyncExternalStore(subscribe, () => read("falay-locale", "en"), () => "en");
  const appearance = useSyncExternalStore(subscribe, () => read("falay-theme", "system"), () => "system");
  const locale = language === "ar" ? "ar" : "en";
  const theme = appearance === "light" || appearance === "dark" ? appearance : "system";
  // Idempotent module setting so server error messages follow the chosen language.
  setErrorLocale(locale);
  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = locale === "ar" ? "rtl" : "ltr";
    document.documentElement.dataset.theme = theme;
  }, [locale, theme]);
  return <Context.Provider value={{ locale, theme, setLocale: (v) => save("falay-locale", v), setTheme: (v) => save("falay-theme", v) }}>{children}</Context.Provider>;
}
export function usePreferences() { return useContext(Context); }
/** Inline bilingual copy: `t("Save", "حفظ")`. Keeps each string next to its use. */
export function useT() {
  const { locale } = useContext(Context);
  return useCallback((en: string, ar: string) => (locale === "ar" ? ar : en), [locale]);
}

export function PreferenceControls() {
  const { locale, theme, setLocale, setTheme } = usePreferences();
  return <div className="preference-controls">
    <label><span>{locale === "ar" ? "اللغة" : "Language"}</span><select value={locale} onChange={(e) => setLocale(e.target.value as Locale)}>
      <option value="en">English</option><option value="ar">العربية</option>
    </select></label>
    <label><span>{locale === "ar" ? "المظهر" : "Appearance"}</span><select value={theme} onChange={(e) => setTheme(e.target.value as Theme)}>
      <option value="system">{locale === "ar" ? "حسب الجهاز" : "System"}</option>
      <option value="light">{locale === "ar" ? "فاتح" : "Light"}</option>
      <option value="dark">{locale === "ar" ? "داكن" : "Dark"}</option>
    </select></label>
  </div>;
}
