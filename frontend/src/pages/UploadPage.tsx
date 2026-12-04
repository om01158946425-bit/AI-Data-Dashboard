import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { createProject, listProjects, uploadDataset } from "../services/api";
import { errorKey } from "../services/errors";

const NEW = "__new__";

export default function UploadPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const projects = useQuery({ queryKey: ["projects"], queryFn: listProjects });
  const [choice, setChoice] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const list = projects.data ?? [];
  const selected = choice || (list[0]?.id ?? NEW);
  const input = "rounded-lg border border-line bg-surface px-3 py-2";

  async function onFile(f: File | undefined) {
    if (!f) return;
    setBusy(true); setError("");
    try {
      const pid = selected === NEW ? (await createProject(name.trim() || f.name.replace(/\.[^.]+$/, "") || "Project")).id : selected;
      const ds = await uploadDataset(pid, f);
      navigate(`/datasets/${ds.id}`);
    } catch (e) { setError(t(errorKey(e, "upload"))); setBusy(false); }
  }
  return (
    <main className="mx-auto max-w-2xl px-6 py-10">
      <h1 className="text-3xl font-bold">{t("nav.upload")}</h1>
      <p className="mt-1 text-mute">{t("uploadPage.sub")}</p>
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <label className="text-sm text-mute" htmlFor="proj">{t("uploadPage.project")}</label>
        <select id="proj" value={selected} onChange={(e) => setChoice(e.target.value)} className={input}>
          {list.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          <option value={NEW}>{t("uploadPage.newProject")}</option>
        </select>
        {selected === NEW && <input value={name} onChange={(e) => setName(e.target.value)} maxLength={200} placeholder={t("projects.name")} aria-label={t("projects.name")} className={input} />}
      </div>
      <label className="mt-6 flex cursor-pointer flex-col items-center rounded-2xl border-2 border-dashed border-line bg-surface p-12">
        <span className="font-medium text-primary">{busy ? t("upload.loading") : t("upload.cta")}</span>
        <span className="mt-1 text-sm text-mute">{t("upload.hint")}</span>
        <input type="file" accept=".xlsx,.csv" className="sr-only" disabled={busy || projects.isLoading} onChange={(e) => { onFile(e.target.files?.[0]); e.target.value = ""; }} />
      </label>
      {error && <p role="alert" className="mt-3 text-accent">{error}</p>}
    </main>
  );
}
