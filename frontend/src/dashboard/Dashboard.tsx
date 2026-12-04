import { CSSProperties, useState } from "react";
import { useTranslation } from "react-i18next";
import { THEMES, ThemeId, savedTheme, saveTheme } from "../themes/themes";
import type { AnalyzeResult, DashConfig, Widget } from "../services/api";
import WidgetChart, { ChartType, allowedTypes, defaultType } from "./WidgetChart";

const OVERVIEW = "\u0000overview";
const card = "rounded-xl border border-line bg-surface p-4";

interface Props {
  result: AnalyzeResult; fileName: string;
  initialTheme?: ThemeId; onThemeChange?: (id: ThemeId) => void;
  initialConfig?: DashConfig; onConfigChange?: (c: DashConfig) => void;
  onCrossFilter?: (column: string, value: string) => void;
}

const rgbTriplet = (hex: string) => { const n = parseInt(hex.slice(1), 16); return `${(n >> 16) & 255} ${(n >> 8) & 255} ${n & 255}`; };

export default function Dashboard({ result, fileName, initialTheme, onThemeChange, initialConfig, onConfigChange, onCrossFilter }: Props) {
  const { t, i18n } = useTranslation();
  const [theme, setTheme] = useState<ThemeId>(initialTheme ?? savedTheme());
  const [view, setView] = useState(OVERVIEW);
  const [config, setConfig] = useState<DashConfig>({
    hidden: initialConfig?.hidden ?? [], chartTypes: initialConfig?.chartTypes ?? {},
    colors: { primary: initialConfig?.colors?.primary || undefined, accent: initialConfig?.colors?.accent || undefined },
  });
  const update = (c: DashConfig) => { setConfig(c); onConfigChange?.(c); };
  const rtl = i18n.language === "ar";
  const fmt = (n: number | null | undefined) =>
    n == null ? "—" : n.toLocaleString(rtl ? "ar-EG" : "en-US", { maximumFractionDigits: 2 });
  const { ingest } = result;
  const rowsN = result.profile.rows;
  const colsN = result.profile.columns?.length ?? result.column_dashboards.length;
  const completeness = rowsN && colsN ? 1 - result.profile.missing_cells / (rowsN * colsN) : 1;
  const uniqueness = rowsN ? 1 - result.profile.duplicates / rowsN : 1;
  const validity = ingest.source_rows ? ingest.valid_rows / ingest.source_rows : 1;
  const score = Math.round((100 * (completeness + uniqueness + validity)) / 3);
  const checks = [
    { ok: result.profile.missing_cells === 0, text: result.profile.missing_cells === 0 ? t("quality.noMissing") : t("quality.someMissing", { n: fmt(result.profile.missing_cells) }) },
    { ok: result.profile.duplicates === 0, text: result.profile.duplicates === 0 ? t("quality.noDups") : t("quality.someDups", { n: fmt(result.profile.duplicates) }) },
    { ok: ingest.rejected_rows === 0, text: ingest.rejected_rows === 0 ? t("quality.allValid") : t("quality.someRejected", { n: fmt(ingest.rejected_rows) }) },
  ];
  const colDash = result.column_dashboards.find((d) => d.column === view);
  const widgets = colDash ? colDash.widgets : result.widgets;
  const key = (w: Widget) => `${view}:${w.id}`;
  const shown = (w: Widget) => !config.hidden.includes(key(w));
  const hide = (w: Widget) => update({ ...config, hidden: [...config.hidden, key(w)] });
  const restore = (w: Widget) => update({ ...config, hidden: config.hidden.filter((k) => k !== key(w)) });
  const typeOf = (w: Widget): ChartType => (config.chartTypes[key(w)] as ChartType) ?? defaultType(w);

  const agg = (w: Widget) => t(`agg.${w.source?.agg ?? "count"}`);
  const title = (w: Widget) => {
    const s = w.source ?? {};
    switch (w.type) {
      case "kpi": return w.scope === "column" ? agg(w) : s.column ?? t("dash.rows");
      case "line": return `${agg(w)} ${s.column ?? ""} ${t("dash.by")} ${s.date}`;
      case "bar": return `${agg(w)} ${s.column ?? ""} ${t("dash.by")} ${s.category}`;
      case "donut": return `${t("dash.share")} ${s.category}`;
      case "histogram": return `${t("dash.distribution")} ${s.column}`;
      case "columns": return t("dash.columnsSummary");
      case "insight": return t("dash.insights");
      default: return t("dash.preview", { shown: w.data.rows.length, total: w.total_rows });
    }
  };
  const kpis = widgets.filter((w) => w.type === "kpi" && shown(w));
  const charts = widgets.filter((w) => ["line", "bar", "donut", "histogram"].includes(w.type) && shown(w));
  const insights = widgets.find((w) => w.type === "insight" && shown(w));
  const table = widgets.find((w) => w.type === "table" && shown(w));
  const colsW = widgets.find((w) => w.type === "columns" && shown(w));
  const hiddenHere = widgets.filter((w) => !shown(w));
  const tab = (id: string, label: string, active: boolean) => (
    <button key={id} role="tab" aria-selected={active} onClick={() => setView(id)}
      className={`shrink-0 rounded-full border px-4 py-1.5 text-sm ${active ? "border-primary bg-primary text-white" : "border-line bg-surface"}`}>{label}</button>
  );
  const HideBtn = ({ w }: { w: Widget }) => (
    <button onClick={() => hide(w)} aria-label={`${t("custom.hide")}: ${title(w)}`} title={t("custom.hide")}
      className="no-print text-mute hover:text-accent">×</button>
  );
  const themeDef = THEMES.find((x) => x.id === theme)!;
  const colorStyle = {
    ...(config.colors.primary ? { "--primary": rgbTriplet(config.colors.primary) } : {}),
    ...(config.colors.accent ? { "--accent": rgbTriplet(config.colors.accent) } : {}),
  } as unknown as CSSProperties;
  const themeKey = `${theme}|${config.colors.primary}|${config.colors.accent}`;
  const setColor = (k: "primary" | "accent", v: string) => update({ ...config, colors: { ...config.colors, [k]: v } });

  return (
    <div className="flex flex-col gap-4 md:flex-row">
      <div className="dash min-w-0 flex-1 rounded-2xl bg-bg p-6 text-ink" data-theme={theme} style={colorStyle}>
        <h2 className="text-xl font-bold">{fileName}</h2>
        <div role="tablist" aria-label={t("dash.dashboards")} className="no-print mt-3 flex gap-2 overflow-x-auto pb-2">
          {tab(OVERVIEW, t("dash.overview"), view === OVERVIEW)}
          {result.column_dashboards.map((d) => tab(d.column, d.column, view === d.column))}
        </div>

        {colDash && <p className="mt-3 text-sm text-mute">{t(`type.${colDash.type}`)}</p>}

        {!colDash && (
          <section className={`${card} mt-4`} aria-label={t("quality.title")}>
            <h3 className="font-semibold">{t("quality.title")}</h3>
            <div className="mt-3 flex flex-wrap items-center gap-6">
              <div className="relative h-24 w-24 shrink-0" role="img" aria-label={`${t("quality.score")}: ${score}%`}>
                <svg viewBox="0 0 36 36" className="h-24 w-24 -rotate-90">
                  <circle cx="18" cy="18" r="15.5" fill="none" stroke="rgb(var(--line))" strokeWidth="4" />
                  <circle cx="18" cy="18" r="15.5" fill="none" stroke="rgb(var(--primary))" strokeWidth="4" strokeLinecap="round" strokeDasharray={`${(score / 100) * 97.4} 97.4`} />
                </svg>
                <span className="absolute inset-0 flex items-center justify-center text-xl font-bold">{score}%</span>
              </div>
              <div>
                <div className="font-medium">{t("quality.score")}</div>
                <ul className="mt-1 space-y-1 text-sm">
                  {checks.map((c, i) => <li key={i} className={c.ok ? "text-primary" : "text-accent"}>{c.ok ? "✓" : "!"} {c.text}</li>)}
                </ul>
                <p className="mt-1 max-w-md text-xs text-mute">{t("quality.formula")}</p>
              </div>
            </div>
            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm sm:grid-cols-5">
              {([["source", ingest.source_rows], ["valid", ingest.valid_rows], ["rejected", ingest.rejected_rows],
                ["duplicates", result.profile.duplicates], ["missing", result.profile.missing_cells]] as const).map(([k, v]) => (
                <div key={k}><dt className="text-mute">{t(`quality.${k}`)}</dt>
                  <dd className={`text-lg font-bold ${k === "rejected" && v > 0 ? "text-accent" : ""}`}>{fmt(v)}</dd></div>
              ))}
            </dl>
            {ingest.rejected_rows > 0 && (
              <ul className="mt-3 list-disc ps-5 text-sm text-mute">
                {ingest.rejected_samples.slice(0, 5).map((s) => <li key={s.line}>{t("quality.line", { n: s.line })}: {t(`quality.reason.${s.reason}`)}</li>)}
                {ingest.rejected_rows > 5 && <li>{t("quality.more", { n: ingest.rejected_rows - 5 })}</li>}
              </ul>
            )}
          </section>
        )}

        <div className="mt-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
          {kpis.map((k) => (
            <div key={k.id} className={card}>
              <div className="flex justify-between gap-2 text-sm text-mute"><span>{title(k)}</span><HideBtn w={k} /></div>
              <div className="mt-1 text-2xl font-bold text-primary">{k.text ?? fmt(k.value)}</div>
              {k.secondary && <div className="text-xs text-mute">{t("agg.mean")}: {fmt(k.secondary.value)}</div>}
            </div>
          ))}
        </div>

        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          {charts.map((w) => {
            const opts = allowedTypes(w);
            return (
              <section key={w.id} className={card}>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-semibold">{title(w)}</h3>
                  <div className="flex shrink-0 items-center gap-2">
                    <select aria-label={t("custom.chartType")} value={typeOf(w)} onChange={(e) => update({ ...config, chartTypes: { ...config.chartTypes, [key(w)]: e.target.value } })}
                      className="no-print rounded border border-line bg-surface px-1 py-0.5 text-xs">
                      {opts.map((o) => <option key={o} value={o}>{t(`custom.type.${o}`)}</option>)}
                    </select>
                    <HideBtn w={w} />
                  </div>
                </div>
                {w.groups && w.groups > 10 && <p className="text-xs text-mute">{t("dash.topOf", { shown: 10, total: w.groups })}</p>}
                {!!w.excluded_rows && <p className="text-xs text-mute">{t("dash.excluded", { n: w.excluded_rows })}</p>}
                {w.source?.category && onCrossFilter && typeOf(w) !== "line" && typeOf(w) !== "area" && <p className="no-print text-xs text-mute">{t("dash.clickHint")}</p>}
                <WidgetChart widget={{ ...w, title: title(w) }} chartType={typeOf(w)} themeKey={themeKey} rtl={rtl}
                  onSelect={w.source?.category && onCrossFilter ? (v) => onCrossFilter(w.source!.category!, v) : undefined} />
              </section>
            );
          })}
        </div>

        {insights && (
          <section className={`${card} mt-4`}>
            <div className="flex justify-between"><h3 className="font-semibold">{title(insights)}</h3><HideBtn w={insights} /></div>
            <ul className="mt-2 list-disc ps-5 text-sm">
              {insights.data.map((n: { kind: string; n?: number }, i: number) => <li key={i}>{t(`insight.${n.kind}${n.n === 0 ? "_none" : ""}`, { ...n })}</li>)}
            </ul>
          </section>
        )}

        {colsW && (
          <section className={`${card} mt-4 overflow-x-auto`}>
            <div className="mb-2 flex justify-between"><h3 className="font-semibold">{title(colsW)}</h3><HideBtn w={colsW} /></div>
            <table className="w-full text-sm">
              <thead><tr>{["name", "type", "count", "missing", "missing_pct", "unique", "mean", "min", "max"].map((k) => <th key={k} className="border-b border-line p-2 text-start text-mute">{t(`cols.${k}`)}</th>)}</tr></thead>
              <tbody>{colsW.data.map((c: Record<string, unknown>) => (
                <tr key={String(c.name)}>
                  <td className="border-b border-line p-2 font-medium">{String(c.name)}</td>
                  <td className="border-b border-line p-2">{t(`type.${c.type}`)}</td>
                  {["count", "missing", "missing_pct", "unique", "mean", "min", "max"].map((k) => <td key={k} className="border-b border-line p-2">{typeof c[k] === "number" ? fmt(c[k] as number) : c[k] == null ? "" : String(c[k]).slice(0, 10)}</td>)}
                </tr>))}</tbody>
            </table>
          </section>
        )}

        {table && (
          <section className={`${card} mt-4 overflow-x-auto`}>
            <div className="mb-2 flex justify-between"><h3 className="font-semibold">{title(table)}</h3><HideBtn w={table} /></div>
            <table className="w-full text-sm">
              <thead><tr>{table.data.columns.map((c: string) => <th key={c} className="border-b border-line p-2 text-start text-mute">{c}</th>)}</tr></thead>
              <tbody>{table.data.rows.map((r: unknown[], i: number) => <tr key={i}>{r.map((v, j) => <td key={j} className="border-b border-line p-2">{v == null ? "" : String(v)}</td>)}</tr>)}</tbody>
            </table>
          </section>
        )}
      </div>

      <aside className="no-print w-full shrink-0 space-y-6 self-start rounded-2xl border border-line bg-surface p-4 md:w-56">
        <div>
          <h2 className="mb-3 font-semibold">{t("dash.themes")}</h2>
          <div className="grid grid-cols-2 gap-2 md:grid-cols-1">
            {THEMES.map((x) => (
              <button key={x.id} onClick={() => { setTheme(x.id); saveTheme(x.id); onThemeChange?.(x.id); }} aria-pressed={theme === x.id}
                className={`flex items-center gap-3 rounded-lg border p-2 text-start ${theme === x.id ? "border-ink" : "border-line"}`}>
                <span className="flex h-8 w-12 overflow-hidden rounded border border-line">
                  <i className="flex-1" style={{ background: x.bg }} /><i className="flex-1" style={{ background: x.primary }} /><i className="flex-1" style={{ background: x.accent }} />
                </span>
                <span className="text-sm">{t(`themes.${x.id}`)}</span>
              </button>
            ))}
          </div>
        </div>

        <div>
          <h2 className="mb-3 font-semibold">{t("custom.colors")}</h2>
          {(["primary", "accent"] as const).map((k) => (
            <label key={k} className="mb-2 flex items-center justify-between gap-2 text-sm">{t(`custom.${k}`)}
              <input type="color" value={config.colors[k] || themeDef[k]} onChange={(e) => setColor(k, e.target.value)} className="h-8 w-12 cursor-pointer rounded border border-line bg-transparent" />
            </label>
          ))}
          {(config.colors.primary || config.colors.accent) && (
            <button onClick={() => update({ ...config, colors: {} })} className="text-sm text-primary">{t("custom.reset")}</button>
          )}
        </div>

        {hiddenHere.length > 0 && (
          <div>
            <h2 className="mb-2 font-semibold">{t("custom.hidden")}</h2>
            <ul className="space-y-1 text-sm">
              {hiddenHere.map((w) => (
                <li key={w.id} className="flex items-center justify-between gap-2">
                  <span className="truncate">{title(w)}</span>
                  <button onClick={() => restore(w)} className="shrink-0 text-primary">{t("custom.show")}</button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </aside>
    </div>
  );
}
