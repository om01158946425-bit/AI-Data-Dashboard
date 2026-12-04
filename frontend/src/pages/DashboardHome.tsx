import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { useAuth } from "../contexts/AuthContext";
import { listAllDatasets, myPlan } from "../services/api";
import { errorKey } from "../services/errors";

export default function DashboardHome() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const ds = useQuery({ queryKey: ["all-datasets"], queryFn: listAllDatasets });
  const plan = useQuery({ queryKey: ["my-plan"], queryFn: myPlan });
  const loc = i18n.language === "ar" ? "ar-EG" : "en-US";
  const card = "rounded-2xl border border-line bg-surface p-5";
  const max = plan.data?.plan.max_projects;

  return (
    <main className="mx-auto max-w-6xl px-6 py-8">
      <h1 className="text-3xl font-bold">{t("home.hello", { name: user?.email.split("@")[0] })}</h1>
      <p className="mt-1 text-mute">{t("home.sub")}</p>
      <div className="mt-6 flex flex-wrap gap-3">
        <Link to="/upload" className="rounded-xl bg-primary px-5 py-2.5 font-medium text-white">{t("nav.upload")}</Link>
        <Link to="/projects" className="rounded-xl border border-line px-5 py-2.5">{t("nav.projects")}</Link>
      </div>

      <div className="mt-8 grid gap-4 sm:grid-cols-3">
        <div className={card}><div className="text-sm text-mute">{t("home.projects")}</div>
          <div className="mt-1 text-3xl font-bold text-primary">{plan.data ? plan.data.usage.projects.toLocaleString(loc) : "—"}<span className="text-base font-normal text-mute"> / {plan.data ? (max ?? t("pricing.unlimited")) : "—"}</span></div></div>
        <div className={card}><div className="text-sm text-mute">{t("home.files")}</div>
          <div className="mt-1 text-3xl font-bold text-primary">{ds.data ? ds.data.length.toLocaleString(loc) : "—"}</div></div>
        <div className={card}><div className="text-sm text-mute">{t("home.plan")}</div>
          <div className="mt-1 text-3xl font-bold text-primary">{plan.data ? t(`pricing.plan.${plan.data.plan.id}`) : "—"}</div></div>
      </div>

      <h2 className="mt-10 text-xl font-bold">{t("home.recent")}</h2>
      {ds.error && <p role="alert" className="mt-3 text-accent">{t(errorKey(ds.error))}</p>}
      {ds.data?.length === 0 && <p className="mt-3 text-mute">{t("home.empty")}</p>}
      <ul className="mt-3 space-y-2">
        {ds.data?.slice(0, 6).map((d) => (
          <li key={d.id} className={`${card} flex flex-wrap items-center justify-between gap-2 !py-3`}>
            <div>
              <Link to={`/datasets/${d.id}`} className="font-medium text-primary">{d.filename}</Link>
              <div className="text-sm text-mute">{d.project_name} · {t("projects.rows", { n: d.rows.toLocaleString(loc) })} · {new Date(d.created_at).toLocaleDateString(loc)}{d.cleaned ? ` · ${t("clean.active")}` : ""}</div>
            </div>
            <Link to={`/datasets/${d.id}`} className="rounded-lg border border-line px-3 py-1 text-sm">{t("home.open")}</Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
