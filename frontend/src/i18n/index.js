import { createContext, useCallback, useContext, useMemo, useState } from "react";
import en from "@/i18n/locales/en.json";

// Add a locale: create locales/<code>.json with the same keys as en.json and register it here.
export const LOCALES = { en: { label: "English", messages: en } };

export function translate(messages, key, vars) {
  const template = key.split(".").reduce((node, part) => (node ? node[part] : undefined), messages);
  if (typeof template !== "string") return key;
  return template.replace(/\{(\w+)\}/g, (_, name) => (vars && vars[name] !== undefined ? String(vars[name]) : `{${name}}`));
}

const I18nContext = createContext({ locale: "en", setLocale: () => {}, t: (key, vars) => translate(en, key, vars) });

export function I18nProvider({ children }) {
  const [locale, setLocaleState] = useState(() => {
    const saved = window.localStorage.getItem("wb-locale");
    return saved && LOCALES[saved] ? saved : "en";
  });
  const setLocale = useCallback((next) => {
    if (!LOCALES[next]) return;
    window.localStorage.setItem("wb-locale", next);
    setLocaleState(next);
  }, []);
  const value = useMemo(() => {
    const messages = LOCALES[locale].messages;
    return { locale, setLocale, t: (key, vars) => (translate(messages, key, vars) === key ? translate(en, key, vars) : translate(messages, key, vars)) };
  }, [locale, setLocale]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export const useI18n = () => useContext(I18nContext);
export const useT = () => useContext(I18nContext).t;
