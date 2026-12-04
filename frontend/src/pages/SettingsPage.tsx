import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import LangToggle from "../components/LangToggle";
import { useAuth } from "../contexts/AuthContext";
import { myPlan } from "../services/api";

export default function SettingsPage() {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const plan = useQuery({ queryKey: ["my-plan"], queryFn: myPlan });
  const row = "flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-surface px-5 py-4";
  return (
    <main className="mx-auto max-w-2xl px-6 py-10">
      <h1 className="text-3xl font-bold">{t("nav.settings")}</h1>
      <div className="mt-6 space-y-3">
        <div className={row}><span className="text-mute">{t("auth.email")}</span><span>{user?.email}</span></div>
        <div className={row}>
          <span className="text-mute">{t("home.plan")}</span>
          <span>{plan.data ? t(`pricing.plan.${plan.data.plan.id}`) : "—"} · <Link to="/pricing" className="text-primary">{t("nav.pricing")}</Link></span>
        </div>
        <div className={row}><span className="text-mute">{t("language")}</span><LangToggle className="rounded-lg border border-line px-3 py-1" /></div>
        <div className={row}><span className="text-mute">{t("settings.session")}</span><button onClick={logout} className="rounded-lg border border-line px-3 py-1 text-accent">{t("auth.logout")}</button></div>
      </div>
    </main>
  );
}
