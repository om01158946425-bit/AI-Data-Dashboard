import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { createShare, listShares, revokeShare } from "../services/api";
import { errorKey } from "../services/errors";

export default function SharePanel({ datasetId }: { datasetId: string }) {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [days, setDays] = useState("0");
  const [link, setLink] = useState("");
  const [copied, setCopied] = useState(false);
  const q = useQuery({ queryKey: ["shares", datasetId], queryFn: () => listShares(datasetId) });
  const refresh = () => qc.invalidateQueries({ queryKey: ["shares", datasetId] });
  const create = useMutation({
    mutationFn: () => createShare(datasetId, Number(days) || null),
    onSuccess: (s) => { setLink(`${window.location.origin}/s/${s.token}`); setCopied(false); refresh(); },
  });
  const revoke = useMutation({ mutationFn: revokeShare, onSuccess: refresh });
  const err = q.error || create.error || revoke.error;
  const loc = i18n.language === "ar" ? "ar-EG" : "en-US";
  const active = q.data?.filter((s) => !s.revoked) ?? [];

  async function copy() {
    try { await navigator.clipboard.writeText(link); setCopied(true); } catch { /* user can copy by hand */ }
  }
  return (
    <section className="no-print mb-4 rounded-xl border border-line bg-surface p-4" aria-label={t("share.title")}>
      <h2 className="font-semibold">{t("share.title")}</h2>
      <p className="mt-1 text-sm text-mute">{t("share.note")}</p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <select value={days} onChange={(e) => setDays(e.target.value)} aria-label={t("share.expiry")} className="rounded border border-line bg-surface px-2 py-1">
          <option value="0">{t("share.never")}</option><option value="7">{t("share.days", { n: 7 })}</option><option value="30">{t("share.days", { n: 30 })}</option>
        </select>
        <button onClick={() => create.mutate()} disabled={create.isPending} className="rounded bg-primary px-3 py-1 text-white">{t("share.create")}</button>
      </div>
      {link && (
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <input readOnly value={link} dir="ltr" onFocus={(e) => e.target.select()} className="min-w-0 flex-1 rounded border border-line bg-bg px-2 py-1 text-sm" />
          <button onClick={copy} className="rounded border border-line px-3 py-1 text-sm">{copied ? t("share.copied") : t("share.copy")}</button>
        </div>
      )}
      {err && <p role="alert" className="mt-2 text-sm text-accent">{t(errorKey(err))}</p>}
      {active.length > 0 && (
        <ul className="mt-3 space-y-1 text-sm">
          {active.map((s) => (
            <li key={s.id} className="flex items-center justify-between gap-2">
              <span className="text-mute">{new Date(s.created_at).toLocaleDateString(loc)} · {s.expires_at ? t("share.until", { d: new Date(s.expires_at).toLocaleDateString(loc) }) : t("share.noExpiry")}</span>
              <button onClick={() => revoke.mutate(s.id)} className="text-accent">{t("share.revoke")}</button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
