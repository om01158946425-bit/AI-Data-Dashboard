import { useState } from "react";
import { useTranslation } from "react-i18next";
import { applyClean, CleanPreview, CleanStep, previewClean, ProfileColumn, revertClean, SavedDataset } from "../services/api";
import { errorKey } from "../services/errors";

interface Props {
  datasetId: string; columns: ProfileColumn[]; duplicates: number;
  current?: SavedDataset["cleaning"]; onResult: (d: SavedDataset) => void;
}

/** Builds a cleaning recipe from simple choices. The original file is never changed; "Restore original" undoes everything. */
export default function CleanPanel({ datasetId, columns, duplicates, current, onResult }: Props) {
  const { t } = useTranslation();
  const initial = current?.recipe ?? [];
  const [trim, setTrim] = useState(initial.some((s) => s.op === "trim"));
  const [dups, setDups] = useState(initial.some((s) => s.op === "remove_duplicates"));
  const [fills, setFills] = useState<Record<string, string>>(() => {
    const m: Record<string, string> = {};
    for (const s of initial) {
      if (s.op === "fill_missing" && s.column) m[s.column] = s.strategy === "value" ? "unknown" : s.strategy ?? "";
      if (s.op === "drop_missing_rows") s.columns?.forEach((c) => (m[c] = "drop"));
    }
    return m;
  });
  const [outliers, setOutliers] = useState<Record<string, boolean>>(() => Object.fromEntries(initial.filter((s) => s.op === "remove_outliers" && s.column).map((s) => [s.column!, true])));
  const [preview, setPreview] = useState<CleanPreview | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const withMissing = columns.filter((c) => (c.missing ?? 0) > 0);
  const withOutliers = columns.filter((c) => c.type === "numeric" && (c.outliers ?? 0) > 0);

  function recipe(): CleanStep[] {
    const r: CleanStep[] = [];
    if (trim) r.push({ op: "trim" });
    if (dups) r.push({ op: "remove_duplicates" });
    for (const [column, f] of Object.entries(fills)) {
      if (["mean", "median", "zero", "mode"].includes(f)) r.push({ op: "fill_missing", column, strategy: f });
      if (f === "unknown") r.push({ op: "fill_missing", column, strategy: "value", value: t("clean.unknown") });
    }
    const drop = Object.entries(fills).filter(([, f]) => f === "drop").map(([c]) => c);
    if (drop.length) r.push({ op: "drop_missing_rows", columns: drop });
    for (const [column, on] of Object.entries(outliers)) if (on) r.push({ op: "remove_outliers", column });
    return r;
  }
  async function run<T>(fn: () => Promise<T>, done: (x: T) => void) {
    setBusy(true); setError("");
    try { done(await fn()); } catch (e) { setError(e instanceof Error && (e as { status?: number }).status === 422 && e.message ? e.message : t(errorKey(e))); }
    finally { setBusy(false); }
  }
  const input = "rounded border border-line bg-surface px-2 py-1 text-sm";
  const opLabel = (e: { op: string; column?: string | null }) => `${t(`clean.op.${e.op}`)}${e.column ? ` – ${e.column}` : ""}`;

  return (
    <details className="no-print mb-4 rounded-xl border border-line bg-surface p-4" open={!!current}>
      <summary className="cursor-pointer font-semibold">{t("clean.title")}{current ? ` · ${t("clean.active")}` : ""}</summary>
      <p className="mt-2 text-sm text-mute">{t("clean.note")}</p>
      {current && <p className="mt-2 text-sm">{t("clean.rows", { before: current.rows_before, after: current.rows_after })}</p>}

      <div className="mt-3 space-y-3 text-sm">
        <label className="flex items-center gap-2"><input type="checkbox" checked={trim} onChange={(e) => setTrim(e.target.checked)} />{t("clean.trim")}</label>
        <label className="flex items-center gap-2"><input type="checkbox" checked={dups} onChange={(e) => setDups(e.target.checked)} />{t("clean.dups", { n: duplicates })}</label>

        {withMissing.length > 0 && (
          <div>
            <h3 className="mb-1 font-medium">{t("clean.missing")}</h3>
            <ul className="space-y-1">
              {withMissing.map((c) => (
                <li key={c.name} className="flex flex-wrap items-center gap-2">
                  <span className="min-w-32">{c.name} <span className="text-mute">({c.missing})</span></span>
                  <select aria-label={c.name} value={fills[c.name] ?? ""} onChange={(e) => setFills({ ...fills, [c.name]: e.target.value })} className={input}>
                    <option value="">{t("clean.leave")}</option>
                    {c.type === "numeric"
                      ? ["mean", "median", "zero"].map((o) => <option key={o} value={o}>{t(`clean.fill.${o}`)}</option>)
                      : ["mode", "unknown"].map((o) => <option key={o} value={o}>{t(`clean.fill.${o}`)}</option>)}
                    <option value="drop">{t("clean.fill.drop")}</option>
                  </select>
                </li>
              ))}
            </ul>
          </div>
        )}

        {withOutliers.length > 0 && (
          <div>
            <h3 className="mb-1 font-medium">{t("clean.outliers")}</h3>
            {withOutliers.map((c) => (
              <label key={c.name} className="flex items-center gap-2">
                <input type="checkbox" checked={!!outliers[c.name]} onChange={(e) => setOutliers({ ...outliers, [c.name]: e.target.checked })} />
                {c.name} <span className="text-mute">({c.outliers})</span>
              </label>
            ))}
          </div>
        )}
      </div>

      {preview && (
        <div className="mt-3 rounded-lg border border-line p-3 text-sm">
          <strong>{t("clean.preview", { before: preview.rows_before, after: preview.rows_after })}</strong>
          <ul className="mt-1 list-disc ps-5 text-mute">{preview.log.map((e, i) => <li key={i}>{opLabel(e)}: {e.rows ?? e.cells ?? 0}</li>)}</ul>
        </div>
      )}
      {error && <p role="alert" className="mt-2 text-sm text-accent">{error}</p>}
      <div className="mt-3 flex flex-wrap gap-2">
        <button disabled={busy} onClick={() => run(() => previewClean(datasetId, recipe()), setPreview)} className="rounded border border-line px-3 py-1 text-sm">{t("clean.previewBtn")}</button>
        <button disabled={busy} onClick={() => run(() => applyClean(datasetId, recipe()), (d) => { setPreview(null); onResult(d); })} className="rounded bg-primary px-3 py-1 text-sm text-white disabled:opacity-60">{t("clean.apply")}</button>
        {current && <button disabled={busy} onClick={() => run(() => revertClean(datasetId), (d) => { setPreview(null); setTrim(false); setDups(false); setFills({}); setOutliers({}); onResult(d); })} className="rounded border border-line px-3 py-1 text-sm">{t("clean.restore")}</button>}
      </div>
    </details>
  );
}
