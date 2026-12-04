import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import Logo from "./Logo";
import LangToggle from "./LangToggle";
import { useAuth } from "../contexts/AuthContext";

export default function Header() {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  return (
    <header className="no-print flex flex-wrap items-center gap-4 border-b border-line bg-surface px-6 py-3">
      <Link to="/" className="flex items-center gap-2 text-lg font-bold"><Logo size={28} />{t("app")}</Link>
      <nav className="flex flex-1 gap-4 text-mute">
        {user && <Link to="/dashboard">{t("nav.dashboard")}</Link>}
        <Link to="/app">{t("nav.try")}</Link>
        <Link to="/pricing">{t("nav.pricing")}</Link>
      </nav>
      {user ? (
        <>
          <span className="text-sm text-mute">{user.email}</span>
          <button onClick={logout} className="rounded border border-line px-3 py-1 text-sm">{t("auth.logout")}</button>
        </>
      ) : (
        <Link to="/login" className="text-sm">{t("nav.login")}</Link>
      )}
      <LangToggle className="rounded bg-primary px-3 py-1 text-white" />
    </header>
  );
}
