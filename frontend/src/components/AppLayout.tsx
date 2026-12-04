import { Link, NavLink, Navigate, Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Crown, FileText, FolderOpen, LayoutDashboard, LogOut, Settings, Share2, Upload } from "lucide-react";
import Logo from "./Logo";
import LangToggle from "./LangToggle";
import { useAuth } from "../contexts/AuthContext";
import { myPlan } from "../services/api";

const ITEMS = [
  { to: "/dashboard", key: "dashboard", Icon: LayoutDashboard },
  { to: "/projects", key: "projects", Icon: FolderOpen },
  { to: "/upload", key: "upload", Icon: Upload },
  { to: "/reports", key: "reports", Icon: FileText },
  { to: "/shared", key: "shared", Icon: Share2 },
  { to: "/settings", key: "settings", Icon: Settings },
] as const;

/** Signed-in layout: dark navy side bar (on the right in Arabic) around every page. */
export default function AppLayout() {
  const { t } = useTranslation();
  const { user, ready, logout } = useAuth();
  const plan = useQuery({ queryKey: ["my-plan"], queryFn: myPlan, enabled: !!user });
  if (!ready) return null;
  if (!user) return <Navigate to="/login" replace />;

  return (
    <div className="app-shell min-h-screen bg-bg text-ink md:flex">
      <aside className="no-print flex shrink-0 flex-col gap-4 border-b border-line bg-surface p-4 md:sticky md:top-0 md:h-screen md:w-64 md:border-b-0 md:border-e">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold"><Logo size={30} />{t("app")}</Link>
        <nav aria-label={t("app")} className="flex gap-1 overflow-x-auto md:flex-1 md:flex-col md:overflow-visible">
          {ITEMS.map(({ to, key, Icon }) => (
            <NavLink key={to} to={to}
              className={({ isActive }) => `flex shrink-0 items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium ${isActive ? "bg-primary text-white" : "text-mute hover:bg-bg hover:text-ink"}`}>
              <Icon className="h-5 w-5" aria-hidden="true" />{t(`nav.${key}`)}
            </NavLink>
          ))}
        </nav>
        {plan.data?.plan.id === "free" && (
          <div className="hidden rounded-xl border border-line bg-bg p-4 md:block">
            <Crown className="h-6 w-6 text-accent" aria-hidden="true" />
            <div className="mt-2 font-semibold">{t("upgrade.title")}</div>
            <p className="mt-1 text-xs text-mute">{t("upgrade.text")}</p>
            <Link to="/pricing" className="mt-3 block rounded-lg bg-primary px-3 py-2 text-center text-sm font-medium text-white">{t("upgrade.cta")}</Link>
          </div>
        )}
      </aside>
      <div className="min-w-0 flex-1">
        <div className="no-print flex items-center justify-end gap-3 border-b border-line px-6 py-3 text-sm">
          <span className="text-mute">{user.email}</span>
          <LangToggle className="rounded-lg border border-line px-3 py-1" />
          <button onClick={logout} className="flex items-center gap-1 rounded-lg border border-line px-3 py-1" aria-label={t("auth.logout")}><LogOut className="h-4 w-4" aria-hidden="true" />{t("auth.logout")}</button>
        </div>
        <Outlet />
      </div>
    </div>
  );
}
