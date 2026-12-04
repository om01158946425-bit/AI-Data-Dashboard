import { useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import Dashboard from "../dashboard/Dashboard";
import { DashConfig, FilterSpec, downloadExcel, downloadReport, getDataset, runFilters, setDatasetConfig, setDatasetTheme } from "../services/api";
import FilterPanel from "../components/FilterPanel";
import CleanPanel from "../components/CleanPanel";
import DataExplorer from "../components/DataExplorer";
import SharePanel from "../components/SharePanel";
import { THEMES, ThemeId } from "../themes/themes";
import { errorKey } from "../services/errors";

export default function DatasetPage() {
  const { id = "" } = useParams();
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["dataset", id], queryFn: () => getDataset(id) });
  const ds = q.data;
  const [showShare, setShowShare] = useState(false);
  const [exportError, setExportError] = useState("");
  const [applied, setApplied] = useState<FilterSpec[]>([]);
  const fq = useQuery({ queryKey: ["filtered", id, JSON.stringify(applied)], queryFn: () => runFilters(id, applied), enabled: applied.length > 0 });
  const crossFilter = (column: string, value: string) => {
    const same = applied.find((f) => f.column === column);
    const toggledOff = same?.values?.length === 1 && same.values[0] === value;  // clicking the selected bar again clears it
    setApplied([...applied.filter((f) => f.column !== column), ...(toggledOff ? [] : [{ column, values: [value] }])]);
  };
  const chip = (f: FilterSpec) =>
    f.values ? `${f.column}: ${f.values.join(", ")}`
    : f.date_from || f.date_to ? `${f.column}: ${f.date_from ?? ""} → ${f.date_to ?? ""}`
    : `${f.column}: ${f.min ?? ""} – ${f.max ?? ""}`;
  const filtered = applied.length > 0 && fq.data && fq.data.filtered_rows > 0 ? fq.data : null;
  const view = ds && filtered ? { ...ds, widgets: filtered.widgets, column_dashboards: filtered.column_dashboards, profile: { ...ds.profile, ...filtered.profile } } : ds;
  const timer = useRef<number>();
  const saveConfig = (c: DashConfig) => {
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => { if (ds) setDatasetConfig(ds.id, c).then(() => setExportError(""), (e) => setExportError(t(errorKey(e)))); }, 600);
  };
  const theme = THEMES.find((x) => x.id === ds?.theme)?.id as ThemeId | undefined;
  return (
    <main className="mx-auto max-w-7xl px-6 py-6">
      <div className="no-print flex flex-wrap items-center gap-3">
        <Link to="/projects" className="text-sm text-mute">← {t("projects.back")}</Link>
        {ds && (
          <div className="ms-auto flex flex-wrap gap-2">
            <button onClick={() => downloadExcel(ds.id, ds.filename).then(() => setExportError(""), (e) => setExportError(t(e?.status === 410 ? "export.gone" : errorKey(e))))}
              className="rounded border border-line bg-surface px-3 py-1 text-sm">{t("export.excel")}</button>
            <button onClick={() => downloadReport(ds.id, i18n.language, ds.filename).then(() => setExportError(""), (e) => setExportError(t(errorKey(e))))}
              className="rounded border border-line bg-surface px-3 py-1 text-sm">{t("export.report")}</button>
            <button onClick={() => window.print()} className="rounded border border-line bg-surface px-3 py-1 text-sm">{t("export.pdf")}</button>
            <button onClick={() => setShowShare((v) => !v)} aria-expanded={showShare} className="rounded bg-primary px-3 py-1 text-sm text-white">{t("share.title")}</button>
          </div>
        )}
      </div>
      {exportError && <p role="alert" className="no-print mt-2 text-accent">{exportError}</p>}
      {ds && showShare && <div className="mt-3"><SharePanel datasetId={ds.id} /></div>}
      {q.isLoading && <p className="mt-4 text-mute">{t("projects.loading")}</p>}
      {q.error && <p role="alert" className="mt-4 text-accent">{t(errorKey(q.error))}</p>}
      {ds && (ds.raw_profile?.columns ?? ds.profile.columns) && (
        <div className="mt-4">
          <CleanPanel key={`${ds.id}-${ds.cleaning ? "c" : "o"}`} datasetId={ds.id} columns={ds.raw_profile?.columns ?? ds.profile.columns!}
            duplicates={(ds.raw_profile ?? ds.profile).duplicates} current={ds.cleaning}
            onResult={(d) => { qc.setQueryData(["dataset", id], d); setApplied([]); }} />
        </div>
      )}
      {ds && ds.profile.columns && (
        <div className="mt-4">
          <FilterPanel key={`${ds.id}-${JSON.stringify(applied)}`} columns={ds.profile.columns} applied={applied} onApply={setApplied}
            shown={fq.data?.filtered_rows} total={fq.data?.total_rows ?? ds.ingest.valid_rows} busy={fq.isFetching} />
          {applied.length > 0 && (
            <ul className="no-print mb-3 flex flex-wrap items-center gap-2" aria-label={t("filters.title")}>
              {applied.map((f) => (
                <li key={f.column} className="flex items-center gap-1 rounded-full border border-primary px-3 py-1 text-sm">
                  {chip(f)}
                  <button onClick={() => setApplied(applied.filter((x) => x.column !== f.column))} aria-label={`${t("filters.remove")}: ${f.column}`} className="text-mute hover:text-accent">×</button>
                </li>
              ))}
              <li><button onClick={() => setApplied([])} className="text-sm text-primary">{t("filters.clear")}</button></li>
            </ul>
          )}
          {fq.error && <p role="alert" className="mb-3 text-accent">{t(errorKey(fq.error))}</p>}
          {applied.length > 0 && fq.data && fq.data.filtered_rows === 0 && <p className="mb-3 text-accent">{t("filters.none")}</p>}
        </div>
      )}
      {view && (
        <div className="mt-4">
          <Dashboard key={ds!.id} result={view} fileName={ds!.filename} initialTheme={theme} initialConfig={ds!.config} onConfigChange={saveConfig} onCrossFilter={crossFilter} onThemeChange={(x) => { setDatasetTheme(ds!.id, x).then(() => setExportError(""), (e) => setExportError(t(errorKey(e)))); }} />
          <DataExplorer datasetId={ds!.id} filters={applied} />
        </div>
      )}
    </main>
  );
}
