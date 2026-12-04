import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./locales/en.json";
import ar from "./locales/ar.json";

export const LANGS = { en: "ltr", ar: "rtl" } as const;
export type Lang = keyof typeof LANGS;

export function applyLang(lng: Lang) {
  document.documentElement.lang = lng;
  document.documentElement.dir = LANGS[lng];
  localStorage.setItem("dv-lang", lng);
}
const saved = (localStorage.getItem("dv-lang") as Lang) || "en";
i18n.use(initReactI18next).init({ resources: { en: { translation: en }, ar: { translation: ar } }, lng: saved, fallbackLng: "en", interpolation: { escapeValue: false } });
applyLang(saved);
export default i18n;
