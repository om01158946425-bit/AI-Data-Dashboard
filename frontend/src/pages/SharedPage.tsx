import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { listAllShares, revokeShare } from "../services/api";
import { errorKey } from "../services/errors";

export default function SharedPage() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["all-shares"], queryFn: listAllShares });
  const revoke = useMutation({ mutationFn: revokeShare, onSuccess: () => qc.invalidateQueries({ queryKey: ["all-shares"] }) });
  const loc = i18n.language === "ar" ? "ar-EG" : "en-US";
  const err = q.error || revoke.error;

  return (
    <main className="mx-auto max-w-4xl px-6 py-10">
      <h1 className="text-3xl font-bold">{t("nav.shared")}</h1>
      <p className="mt-1 text-mute">{t("shared.sub")}</p>
      {err && <p role="alert" className="mt-3 text-accent">{t(errorKey(err))}</p>}
      {q.data?.length === 0 && <p className="mt-6 text-mute">{t("shared.empty")}</p>}
      <ul className="mt-6 space-y-2">
        {q.data?.map((s) => (
          <li key={s.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-line bg-surface px-5 py-3">
            <div>
              <Link to={`/datasets/${s.dataset_id}`} className="font-medium text-primary">{s.filename}</Link>
              <div className="text-sm text-mute">
                {new Date(s.created_at).toLocaleDateString(loc)} · {s.expires_at ? t("share.until", { d: new Date(s.expires_at).toLocaleDateString(loc) }) : t("share.noExpiry")}
                {s.expired ? ` · ${t("shared.expired")}` : ""}
              </div>
            </div>
            <button onClick={() => revoke.mutate(s.id)} className="rounded-lg border border-line px-3 py-1 text-sm text-accent">{t("share.revoke")}</button>
          </li>
        ))}
      </ul>
    </main>
  );
}
