import * as XLSX from "xlsx";

export type Row = Record<string, unknown>;
export interface Table { columns: string[]; rows: Row[] }

export async function loadWorkbook(file: File): Promise<XLSX.WorkBook> {
  if (file.name.toLowerCase().endsWith(".csv")) {
    const text = new TextDecoder("utf-8").decode(await file.arrayBuffer()).replace(/^\uFEFF/, "");
    return XLSX.read(text, { type: "string" });
  }
  return XLSX.read(await file.arrayBuffer(), { type: "array" });
}

export function sheetToTable(wb: XLSX.WorkBook, name: string): Table {
  const rows = XLSX.utils.sheet_to_json<Row>(wb.Sheets[name], { defval: "" });
  const columns = rows.length ? Object.keys(rows[0]) : [];
  return { columns, rows };
}

const isEmpty = (v: unknown) => v === "" || v === null || v === undefined;
const toNum = (v: unknown): number | null => {
  if (typeof v === "number") return v;
  if (typeof v === "string" && v.trim() !== "" && !isNaN(Number(v.replace(/,/g, "")))) return Number(v.replace(/,/g, ""));
  return null;
};

export interface ColInfo { name: string; numeric: boolean; missing: number; distinct: number; sum: number }
export function analyze(t: Table) {
  const cols: ColInfo[] = t.columns.map((name) => {
    let missing = 0, sum = 0, nums = 0, filled = 0;
    const set = new Set<string>();
    for (const r of t.rows) {
      const v = r[name];
      if (isEmpty(v)) { missing++; continue; }
      filled++; set.add(String(v));
      const n = toNum(v); if (n !== null) { nums++; sum += n; }
    }
    return { name, numeric: filled > 0 && nums === filled, missing, distinct: set.size, sum };
  });
  const totalMissing = cols.reduce((a, c) => a + c.missing, 0);
  return { cols, totalMissing };
}

/** Sum of a numeric column (or row count) grouped by a category column; top N by value. */
export function groupBy(t: Table, cat: string, num: string | null, top = 10) {
  const m = new Map<string, number>();
  for (const r of t.rows) {
    const k = isEmpty(r[cat]) ? "—" : String(r[cat]);
    m.set(k, (m.get(k) ?? 0) + (num ? toNum(r[num]) ?? 0 : 1));
  }
  const sorted = [...m.entries()].sort((a, b) => b[1] - a[1]).slice(0, top);
  return { labels: sorted.map((x) => x[0]), values: sorted.map((x) => x[1]), groups: m.size };
}
