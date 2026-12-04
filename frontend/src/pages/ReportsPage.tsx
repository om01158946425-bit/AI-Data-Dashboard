import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { downloadExcel, downloadReport, listAllDatasets } from "../services/api";
import { errorKey } from "../services/errors";

export default function ReportsPage() {
  const { t, i18n } = useTranslation();
  const q = useQuery({ queryKey: ["all-datasets"], queryFn: listAllDatasets });
  const [error, setError] = useState("");
  const loc = i18n.language === "ar" ? "ar-EG" : "en-US";
  const run = (p: Promise<void>) => p.then(() => setError(""), (e) => setError(t(e?.status === 410 ? "export.gone" : errorKey(e))));
  const btn = "rounded-lg border border-line px-3 py-1 text-sm";

  return (
    <main className="mx-auto max-w-4xl px-6 py-10">
      <h1 className="text-3xl font-bold">{t("nav.reports")}</h1>
      <p className="mt-1 text-mute">{t("reportsPage.sub")}</p>
      {error && <p role="alert" className="mt-3 text-accent">{error}</p>}
      {q.error && <p role="alert" className="mt-3 text-accent">{t(errorKey(q.error))}</p>}
      {q.data?.length === 0 && <p className="mt-6 text-mute">{t("home.empty")}</p>}
      <ul className="mt-6 space-y-2">
        {q.data?.map((d) => (
          <li key={d.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-line bg-surface px-5 py-3">
            <div>
              <Link to={`/datasets/${d.id}`} className="font-medium text-primary">{d.filename}</Link>
              <div className="text-sm text-mute">{d.project_name} · {new Date(d.created_at).toLocaleDateString(loc)}</div>
            </div>
            <div className="flex gap-2">
              <button className={btn} onClick={() => run(downloadReport(d.id, i18n.language, d.filename))}>{t("export.report")}</button>
              <button className={btn} onClick={() => run(downloadExcel(d.id, d.filename))}>{t("export.excel")}</button>
            </div>
          </li>
        ))}
      </ul>
    </main>
  );
}
