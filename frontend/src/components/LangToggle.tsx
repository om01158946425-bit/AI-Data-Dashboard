import { useTranslation } from "react-i18next";
import { applyLang, Lang } from "../i18n";

export default function LangToggle({ className = "" }: { className?: string }) {
  const { i18n } = useTranslation();
  const toggle = () => {
    const n: Lang = i18n.language === "ar" ? "en" : "ar";
    i18n.changeLanguage(n);
    applyLang(n);
  };
  return <button onClick={toggle} className={className}>{i18n.language === "ar" ? "English" : "العربية"}</button>;
}
