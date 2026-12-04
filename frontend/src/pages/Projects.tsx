import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { createProject, deleteProject, listProjects, myPlan } from "../services/api";
import { errorKey } from "../services/errors";

export default function Projects() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const q = useQuery({ queryKey: ["projects"], queryFn: listProjects });
  const plan = useQuery({ queryKey: ["my-plan"], queryFn: myPlan });
  const create = useMutation({ mutationFn: createProject, onSuccess: () => { setName(""); qc.invalidateQueries({ queryKey: ["projects"] }); qc.invalidateQueries({ queryKey: ["my-plan"] }); qc.invalidateQueries({ queryKey: ["all-datasets"] }); } });
  const remove = useMutation({ mutationFn: deleteProject, onSuccess: () => { qc.invalidateQueries({ queryKey: ["projects"] }); qc.invalidateQueries({ queryKey: ["my-plan"] }); } });
  const submit = (e: FormEvent) => { e.preventDefault(); if (name.trim()) create.mutate(name.trim()); };
  const err = q.error || create.error || remove.error;

  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <h1 className="text-3xl font-bold">{t("projects.title")}</h1>
      {plan.data && (
        <p className="mt-2 text-sm text-mute">
          {t("pricing.yourPlan", { plan: t(`pricing.plan.${plan.data.plan.id}`) })} · {t("pricing.usage", { used: plan.data.usage.projects, max: plan.data.plan.max_projects ?? t("pricing.unlimited") })}{" "}
          <Link to="/pricing" className="text-primary">{t("nav.pricing")}</Link>
        </p>
      )}
      <form onSubmit={submit} className="mt-6 flex gap-2">
        <input value={name} onChange={(e) => setName(e.target.value)} maxLength={200} placeholder={t("projects.name")} aria-label={t("projects.name")}
          className="flex-1 rounded border border-line bg-surface px-3 py-2" />
        <button disabled={create.isPending} className="rounded bg-primary px-4 py-2 text-white">{t("projects.create")}</button>
      </form>
      {err && <p role="alert" className="mt-3 text-accent">{t(errorKey(err))}</p>}
      {q.isLoading && <p className="mt-6 text-mute">{t("projects.loading")}</p>}
      {q.data?.length === 0 && <p className="mt-6 text-mute">{t("projects.empty")}</p>}
      <ul className="mt-6 space-y-2">
        {q.data?.map((p) => (
          <li key={p.id} className="flex items-center justify-between rounded-xl border border-line bg-surface p-4">
            <Link to={`/projects/${p.id}`} className="font-medium text-primary">{p.name}</Link>
            <button onClick={() => window.confirm(t("projects.confirm", { name: p.name })) && remove.mutate(p.id)}
              className="text-sm text-mute hover:text-accent">{t("projects.delete")}</button>
          </li>
        ))}
      </ul>
    </main>
  );
}
