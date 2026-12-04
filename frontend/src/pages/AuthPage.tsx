import { FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useAuth } from "../contexts/AuthContext";
import { errorKey } from "../services/errors";

export default function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { t } = useTranslation();
  const { user, login, register } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try { await (mode === "login" ? login : register)(email, password); navigate("/dashboard"); }
    catch (err) { setError(t(errorKey(err, "auth"))); }
    finally { setBusy(false); }
  }
  const input = "mt-1 w-full rounded border border-line bg-surface px-3 py-2";
  return (
    <main className="mx-auto max-w-sm px-6 py-16">
      <h1 className="text-3xl font-bold">{t(`auth.${mode}`)}</h1>
      <form onSubmit={submit} className="mt-6 space-y-4">
        <label className="block text-sm">{t("auth.email")}
          <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={input} /></label>
        <label className="block text-sm">{t("auth.password")}
          <input type="password" required minLength={mode === "register" ? 8 : undefined} autoComplete={mode === "login" ? "current-password" : "new-password"}
            value={password} onChange={(e) => setPassword(e.target.value)} className={input} /></label>
        {mode === "register" && <p className="text-xs text-mute">{t("auth.passwordHint")}</p>}
        {error && <p role="alert" className="text-sm text-accent">{error}</p>}
        <button disabled={busy} className="w-full rounded bg-primary px-4 py-2 font-medium text-white disabled:opacity-60">{t(`auth.${mode}`)}</button>
      </form>
      <p className="mt-4 text-sm text-mute">
        {mode === "login" ? t("auth.noAccount") : t("auth.haveAccount")}{" "}
        <Link className="text-primary" to={mode === "login" ? "/register" : "/login"}>{t(mode === "login" ? "auth.register" : "auth.login")}</Link>
      </p>
    </main>
  );
}
