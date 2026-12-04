import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { listDatasets, uploadDataset } from "../services/api";
import { errorKey } from "../services/errors";

export default function ProjectPage() {
  const { id = "" } = useParams();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const q = useQuery({ queryKey: ["datasets", id], queryFn: () => listDatasets(id) });

  async function onFile(f: File | undefined) {
    if (!f) return;
    setBusy(true); setError("");
    try { const ds = await uploadDataset(id, f); navigate(`/datasets/${ds.id}`); }
    catch (e) { setError(t(errorKey(e, "upload"))); setBusy(false); }
  }
  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <Link to="/projects" className="text-sm text-mute">← {t("projects.back")}</Link>
      <label className="mt-4 flex cursor-pointer flex-col items-center rounded-2xl border-2 border-dashed border-line bg-surface p-10">
        <span className="font-medium text-primary">{busy ? t("upload.loading") : t("upload.cta")}</span>
        <span className="mt-1 text-sm text-mute">{t("upload.hint")}</span>
        <input type="file" accept=".xlsx,.csv" className="sr-only" disabled={busy} onChange={(e) => { onFile(e.target.files?.[0]); e.target.value = ""; }} />
      </label>
      {error && <p role="alert" className="mt-3 text-accent">{error}</p>}
      {q.error && <p role="alert" className="mt-3 text-accent">{t(errorKey(q.error))}</p>}
      <h2 className="mt-8 text-xl font-bold">{t("projects.files")}</h2>
      {q.data?.length === 0 && <p className="mt-2 text-mute">{t("projects.noFiles")}</p>}
      <ul className="mt-3 space-y-2">
        {q.data?.map((d) => (
          <li key={d.id} className="rounded-xl border border-line bg-surface p-4">
            <Link to={`/datasets/${d.id}`} className="font-medium text-primary">{d.filename}</Link>
            <div className="text-sm text-mute">{t("projects.rows", { n: d.rows.toLocaleString(i18n.language === "ar" ? "ar-EG" : "en-US") })} · {new Date(d.created_at).toLocaleDateString(i18n.language === "ar" ? "ar-EG" : "en-US")}</div>
          </li>
        ))}
      </ul>
    </main>
  );
}
