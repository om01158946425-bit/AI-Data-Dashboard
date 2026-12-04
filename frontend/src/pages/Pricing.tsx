import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Check } from "lucide-react";
import { listPlans, myPlan, PlanInfo } from "../services/api";
import { useAuth } from "../contexts/AuthContext";

const FEATURES = ["export", "custom_colors", "share"] as const;

export default function Pricing() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const plans = useQuery({ queryKey: ["plans"], queryFn: listPlans });
  const mine = useQuery({ queryKey: ["my-plan"], queryFn: myPlan, enabled: !!user });
  const limit = (n: number | null) => (n === null ? t("pricing.unlimited") : n.toLocaleString());

  return (
    <main className="mx-auto max-w-6xl px-6 py-12">
      <h1 className="text-center text-4xl font-bold">{t("pricing.title")}</h1>
      <p className="mx-auto mt-3 max-w-xl text-center text-mute">{t("pricing.sub")}</p>
      {plans.error && <p role="alert" className="mt-6 text-center text-accent">{t("errors.generic")}</p>}
      <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {plans.data?.map((p: PlanInfo) => {
          const current = mine.data?.plan.id === p.id;
          return (
            <section key={p.id} className={`flex flex-col rounded-2xl border bg-surface p-6 ${current ? "border-primary" : "border-line"}`}>
              <h2 className="text-xl font-bold">{t(`pricing.plan.${p.id}`)}</h2>
              {current && <span className="mt-1 text-xs font-medium text-primary">{t("pricing.current")}</span>}
              <ul className="mt-4 flex-1 space-y-2 text-sm">
                <li>{t("pricing.projects", { n: limit(p.max_projects) })}</li>
                <li>{t("pricing.files", { n: limit(p.max_datasets) })}</li>
                <li>{t("pricing.upload", { n: p.max_upload_mb })}</li>
                <li>{t("pricing.themes", { n: p.themes })}</li>
                {FEATURES.filter((f) => p.features.includes(f)).map((f) => (
                  <li key={f} className="flex items-start gap-2"><Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />{t(`pricing.feature.${f}`)}</li>
                ))}
              </ul>
              {p.id === "free" && !user && <Link to="/register" className="mt-6 rounded bg-primary px-4 py-2 text-center text-white">{t("landing.start")}</Link>}
              {p.id !== "free" && <p className="mt-6 text-xs text-mute">{t("pricing.manual")}</p>}
            </section>
          );
        })}
      </div>
    </main>
  );
}
