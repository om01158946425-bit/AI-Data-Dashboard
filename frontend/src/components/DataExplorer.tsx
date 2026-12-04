import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { FilterSpec, fetchRows } from "../services/api";
import { errorKey } from "../services/errors";

const SIZE = 25;

/** Browse every row of the (cleaned and filtered) data: search, sort by any column, page through. Computed on the server. */
export default function DataExplorer({ datasetId, filters }: { datasetId: string; filters: FilterSpec[] }) {
  const { t, i18n } = useTranslation();
  const [text, setText] = useState("");
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<string | undefined>();
  const [desc, setDesc] = useState(false);
  const [page, setPage] = useState(1);
  const fkey = JSON.stringify(filters);

  useEffect(() => { const id = window.setTimeout(() => { setSearch(text); setPage(1); }, 350); return () => window.clearTimeout(id); }, [text]);
  useEffect(() => setPage(1), [fkey]);

  const q = useQuery({
    queryKey: ["rows", datasetId, fkey, search, sort, desc, page],
    queryFn: () => fetchRows(datasetId, { filters, search: search || undefined, sort_by: sort, desc, page, page_size: SIZE }),
    placeholderData: (prev) => prev,
  });
  const loc = i18n.language === "ar" ? "ar-EG" : "en-US";
  const total = q.data?.total ?? 0;
  const from = total ? (page - 1) * SIZE + 1 : 0;
  const to = Math.min(page * SIZE, total);
  const pages = Math.max(1, Math.ceil(total / SIZE));
  const header = (c: string) => {
    if (sort === c) { desc ? setSort(undefined) : setDesc(true); } else { setSort(c); setDesc(false); }
    setPage(1);
  };
  const btn = "rounded-lg border border-line px-3 py-1 text-sm disabled:opacity-40";

  return (
    <section className="no-print mt-6 rounded-2xl border border-line bg-surface p-5" aria-label={t("explorer.title")}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-bold">{t("explorer.title")}</h2>
        <input type="search" value={text} onChange={(e) => setText(e.target.value)} placeholder={t("explorer.search")} aria-label={t("explorer.search")}
          className="w-full rounded-lg border border-line bg-bg px-3 py-1.5 text-sm sm:w-64" />
      </div>
      {q.error && <p role="alert" className="mt-3 text-accent">{t(errorKey(q.error))}</p>}
      {q.data && (
        <>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr>{q.data.columns.map((c) => (
                <th key={c} aria-sort={sort === c ? (desc ? "descending" : "ascending") : "none"} className="border-b border-line p-0 text-start">
                  <button onClick={() => header(c)} className="w-full whitespace-nowrap p-2 text-start font-medium text-mute hover:text-ink">{c}{sort === c ? (desc ? " ↓" : " ↑") : ""}</button>
                </th>))}</tr></thead>
              <tbody>{q.data.rows.map((r, i) => <tr key={i}>{r.map((v, j) => <td key={j} className="whitespace-nowrap border-b border-line p-2">{v == null ? "" : String(v)}</td>)}</tr>)}</tbody>
            </table>
            {total === 0 && <p className="p-4 text-center text-mute">{t("explorer.none")}</p>}
          </div>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm">
            <span className="text-mute">{t("explorer.range", { from: from.toLocaleString(loc), to: to.toLocaleString(loc), total: total.toLocaleString(loc) })}</span>
            <span className="flex items-center gap-2">
              <button className={btn} disabled={page <= 1} onClick={() => setPage(page - 1)}>{t("explorer.prev")}</button>
              <span>{page.toLocaleString(loc)} / {pages.toLocaleString(loc)}</span>
              <button className={btn} disabled={page >= pages} onClick={() => setPage(page + 1)}>{t("explorer.next")}</button>
            </span>
          </div>
        </>
      )}
    </section>
  );
}
