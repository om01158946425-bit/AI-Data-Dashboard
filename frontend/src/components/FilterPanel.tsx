import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { FilterSpec, ProfileColumn } from "../services/api";

const FILTERABLE = ["categorical", "boolean", "numeric", "date", "datetime"];

interface Props { columns: ProfileColumn[]; applied: FilterSpec[]; onApply: (f: FilterSpec[]) => void; shown?: number; total?: number; busy?: boolean }

export default function FilterPanel({ columns, applied, onApply, shown, total, busy }: Props) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState<FilterSpec[]>(applied);
  const usable = columns.filter((c) => FILTERABLE.includes(c.type));
  const colOf = (name: string) => columns.find((c) => c.name === name)!;
  const patch = (i: number, p: Partial<FilterSpec>) => setDraft(draft.map((f, j) => (j === i ? { ...f, ...p } : f)));
  const num = (v: string) => (v === "" ? undefined : Number(v));
  const input = "rounded border border-line bg-surface px-2 py-1 text-sm";
  const clean = draft.filter((f) => f.values !== undefined ? true : f.min !== undefined || f.max !== undefined || f.date_from || f.date_to);

  if (!usable.length) return null;
  return (
    <section className="no-print mb-4 rounded-xl border border-line bg-surface p-4" aria-label={t("filters.title")}>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="font-semibold">{t("filters.title")}</h2>
        <select aria-label={t("filters.add")} value="" onChange={(e) => {
          const c = colOf(e.target.value);
          if (c) setDraft([...draft, ["categorical", "boolean"].includes(c.type) ? { column: c.name, values: [] } : { column: c.name }]);
        }} className={input}>
          <option value="">{t("filters.add")}</option>
          {usable.filter((c) => !draft.some((f) => f.column === c.name)).map((c) => <option key={c.name} value={c.name}>{c.name}</option>)}
        </select>
        {total !== undefined && shown !== undefined && applied.length > 0 && <span className="text-sm text-mute">{t("filters.showing", { shown, total })}</span>}
      </div>

      {draft.length > 0 && (
        <div className="mt-3 space-y-3">
          {draft.map((f, i) => {
            const c = colOf(f.column);
            return (
              <div key={f.column} className="rounded-lg border border-line p-3">
                <div className="flex items-center justify-between gap-2">
                  <strong className="text-sm">{f.column}</strong>
                  <button onClick={() => setDraft(draft.filter((_, j) => j !== i))} className="text-sm text-mute hover:text-accent">{t("filters.remove")}</button>
                </div>
                {f.values !== undefined && (
                  <div className="mt-2 flex max-h-32 flex-wrap gap-x-4 gap-y-1 overflow-y-auto text-sm">
                    {(c.values ?? []).map((v) => (
                      <label key={v} className="flex items-center gap-1">
                        <input type="checkbox" checked={f.values!.includes(v)} onChange={(e) => patch(i, { values: e.target.checked ? [...f.values!, v] : f.values!.filter((x) => x !== v) })} />{v}
                      </label>
                    ))}
                  </div>
                )}
                {c.type === "numeric" && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    <input type="number" aria-label={t("filters.min")} placeholder={`${t("filters.min")} ${c.min ?? ""}`} value={f.min ?? ""} onChange={(e) => patch(i, { min: num(e.target.value) })} className={input} />
                    <input type="number" aria-label={t("filters.max")} placeholder={`${t("filters.max")} ${c.max ?? ""}`} value={f.max ?? ""} onChange={(e) => patch(i, { max: num(e.target.value) })} className={input} />
                  </div>
                )}
                {(c.type === "date" || c.type === "datetime") && (
                  <div className="mt-2 flex flex-wrap items-center gap-2 text-sm">
                    <label>{t("filters.from")} <input type="date" value={f.date_from ?? ""} min={String(c.min ?? "").slice(0, 10)} max={String(c.max ?? "").slice(0, 10)} onChange={(e) => patch(i, { date_from: e.target.value || undefined })} className={input} /></label>
                    <label>{t("filters.to")} <input type="date" value={f.date_to ?? ""} min={String(c.min ?? "").slice(0, 10)} max={String(c.max ?? "").slice(0, 10)} onChange={(e) => patch(i, { date_to: e.target.value || undefined })} className={input} /></label>
                  </div>
                )}
              </div>
            );
          })}
          <div className="flex gap-2">
            <button disabled={busy} onClick={() => onApply(clean.filter((f) => f.values === undefined || f.values.length > 0))} className="rounded bg-primary px-3 py-1 text-sm text-white disabled:opacity-60">{busy ? t("upload.loading") : t("filters.apply")}</button>
            <button onClick={() => { setDraft([]); onApply([]); }} className="rounded border border-line px-3 py-1 text-sm">{t("filters.clear")}</button>
          </div>
          <p className="text-xs text-mute">{t("filters.note")}</p>
        </div>
      )}
    </section>
  );
}
