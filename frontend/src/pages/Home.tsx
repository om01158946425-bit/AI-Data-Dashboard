import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import Dashboard from "../dashboard/Dashboard";
import { analyze, AnalyzeResult, ApiError, createProject, uploadDataset } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { errorKey } from "../services/errors";

export default function Home() {
  const { t } = useTranslation();
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const { user } = useAuth();
  const navigate = useNavigate();

  async function saveToAccount() {
    if (!file) return;
    setSaving(true); setError("");
    try {
      const p = await createProject(file.name.replace(/\.[^.]+$/, "") || "Project");
      const ds = await uploadDataset(p.id, file, result?.ingest.sheet ?? undefined);
      navigate(`/datasets/${ds.id}`);
    } catch (e) { setError(t(errorKey(e, "upload"))); setSaving(false); }
  }

  async function run(f: File, sheet?: string) {
    setLoading(true); setError("");
    try { setResult(await analyze(f, sheet)); setFile(f); }
    catch (e) {
      const s = e instanceof ApiError ? e.status : -1;
      setError(t(s === 0 ? "upload.offline" : s === 413 ? "upload.tooLarge" : s === 400 ? "upload.unsupported" : "upload.error"));
    } finally { setLoading(false); }
  }

  if (result && file) {
    return (
      <main className="mx-auto max-w-7xl px-6 py-6">
        <div className="no-print mb-4 flex flex-wrap items-center gap-3">
          <button onClick={() => { setResult(null); setFile(null); }} className="rounded border border-line bg-surface px-3 py-1">{t("dash.newFile")}</button>
          {result.ingest.sheets.length > 1 && (
            <label className="flex items-center gap-2 text-sm text-mute">{t("dash.sheet")}
              <select value={result.ingest.sheet ?? ""} disabled={loading} onChange={(e) => run(file, e.target.value)}
                className="rounded border border-line bg-surface px-2 py-1 text-ink">
                {result.ingest.sheets.map((s) => <option key={s}>{s}</option>)}
              </select>
            </label>
          )}
          {loading && <span className="text-sm text-mute">{t("upload.loading")}</span>}
          <span className="ms-auto flex flex-wrap items-center gap-2">
            <button onClick={() => window.print()} className="rounded border border-line bg-surface px-3 py-1 text-sm">{t("export.pdf")}</button>
            {user
              ? <button onClick={saveToAccount} disabled={saving} className="rounded bg-primary px-3 py-1 text-sm text-white disabled:opacity-60">{saving ? t("upload.loading") : t("save.toAccount")}</button>
              : <Link to="/register" className="rounded bg-primary px-3 py-1 text-sm text-white">{t("save.needAccount")}</Link>}
          </span>
        </div>
        {error && <p role="alert" className="mb-3 text-accent">{error}</p>}
        {result.ingest.valid_rows ? <Dashboard result={result} fileName={file.name} /> : <p className="text-mute">{t("upload.empty")}</p>}
      </main>
    );
  }
  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <h1 className="text-4xl font-bold">{t("hero.title")}</h1>
      <p className="mt-3 text-mute">{t("hero.sub")}</p>
      <label className="mt-8 flex cursor-pointer flex-col items-center rounded-2xl border-2 border-dashed border-line bg-surface p-12">
        <span className="font-medium text-primary">{loading ? t("upload.loading") : t("upload.cta")}</span>
        <span className="mt-1 text-sm text-mute">{t("upload.hint")}</span>
        <input type="file" accept=".xlsx,.csv" className="sr-only" disabled={loading}
          onChange={(e) => { const f = e.target.files?.[0]; if (f) run(f); e.target.value = ""; }} />
      </label>
      {error && <p role="alert" className="mt-4 text-accent">{error}</p>}
    </main>
  );
}
