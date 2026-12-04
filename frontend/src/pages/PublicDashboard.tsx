import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import Dashboard from "../dashboard/Dashboard";
import { getPublic } from "../services/api";
import { THEMES, ThemeId } from "../themes/themes";

export default function PublicDashboard() {
  const { token = "" } = useParams();
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["public", token], queryFn: () => getPublic(token) });
  const ds = q.data;
  const theme = THEMES.find((x) => x.id === ds?.theme)?.id as ThemeId | undefined;
  return (
    <main className="mx-auto max-w-7xl px-6 py-6">
      {q.isLoading && <p className="text-mute">{t("projects.loading")}</p>}
      {q.error && <p role="alert" className="text-accent">{t("share.invalid")}</p>}
      {ds && (
        <>
          <p className="no-print mb-3 text-sm text-mute">{t("share.readOnly")}</p>
          <Dashboard result={ds} fileName={ds.filename} initialTheme={theme} initialConfig={ds.config} />
        </>
      )}
    </main>
  );
}
