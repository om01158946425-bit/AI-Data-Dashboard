import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { FileSpreadsheet, Sparkles, LayoutDashboard, ShieldCheck, CheckCircle2, UploadCloud } from "lucide-react";
import Logo from "../components/Logo";
import LangToggle from "../components/LangToggle";

const FEATURES = [
  { k: "f1", Icon: FileSpreadsheet }, { k: "f2", Icon: Sparkles },
  { k: "f3", Icon: LayoutDashboard }, { k: "f4", Icon: ShieldCheck },
] as const;

function HeroArt() {
  const bars = [30, 48, 40, 66, 58, 84, 74, 96];
  return (
    <div className="relative mx-auto w-full max-w-md" aria-hidden="true">
      <div className="rounded-2xl border border-white/15 bg-white/10 p-5 shadow-2xl backdrop-blur">
        <div className="flex items-center justify-between">
          <UploadCloud className="h-10 w-10 text-brand-cyan" />
          <svg width="64" height="64" viewBox="0 0 36 36">
            <circle cx="18" cy="18" r="13" fill="none" stroke="#6D3BF2" strokeWidth="6" />
            <circle cx="18" cy="18" r="13" fill="none" stroke="#1FB6FF" strokeWidth="6" strokeDasharray="52 82" transform="rotate(-90 18 18)" />
          </svg>
        </div>
        <div className="mt-6 flex h-32 items-end gap-2">
          {bars.map((h, i) => <i key={i} className="flex-1 rounded-t bg-gradient-to-t from-brand-blue to-brand-purple" style={{ height: `${h}%` }} />)}
        </div>
      </div>
    </div>
  );
}

export default function Landing() {
  const { t } = useTranslation();
  return (
    <div className="bg-white text-brand-navy">
      <section className="bg-gradient-to-br from-brand-navy via-[#0A2A8F] to-[#1B2FD0] text-white">
        <nav className="mx-auto flex max-w-6xl flex-wrap items-center gap-6 px-6 py-5">
          <Link to="/" className="flex items-center gap-2 text-xl font-bold"><Logo size={32} />{t("app")}</Link>
          <div className="flex flex-1 gap-5 text-sm text-white/80">
            <a href="#top" className="text-white">{t("landing.home")}</a>
            <a href="#features" className="hover:text-white">{t("landing.features")}</a>
            <a href="#how" className="hover:text-white">{t("landing.how")}</a>
            <Link to="/pricing" className="hover:text-white">{t("nav.pricing")}</Link>
          </div>
          <LangToggle className="rounded-full border border-white/30 px-3 py-1 text-sm" />
          <Link to="/login" className="text-sm text-white/90">{t("landing.login")}</Link>
          <Link to="/register" className="rounded-full bg-brand-blue px-5 py-2 text-sm font-medium">{t("landing.start")}</Link>
        </nav>
        <div id="top" className="mx-auto grid max-w-6xl items-center gap-10 px-6 pb-16 pt-10 lg:grid-cols-2">
          <div>
            <h1 className="text-4xl font-bold leading-tight sm:text-5xl">{t("landing.title1")}<br /><span className="text-brand-cyan">{t("landing.title2")}</span></h1>
            <p className="mt-4 max-w-md text-white/80">{t("landing.sub")}</p>
            <p className="mt-2 text-sm text-brand-lav">{t("landing.tagline")}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/app" className="rounded-full bg-brand-blue px-6 py-3 font-medium">{t("landing.startFree")}</Link>
              <a href="#features" className="rounded-full border border-white/40 px-6 py-3">{t("landing.learn")}</a>
            </div>
          </div>
          <div className="relative">
            <HeroArt />
            <div className="absolute -bottom-4 end-2 flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-brand-navy shadow-lg sm:end-8">
              <CheckCircle2 className="h-6 w-6 text-brand-teal" />
              <div><b>100%</b><div className="text-xs text-slate-500">{t("landing.accuracy")}</div></div>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-6xl px-6 py-16">
        <h2 className="text-center text-3xl font-bold">{t("landing.featuresTitle")}</h2>
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map(({ k, Icon }) => (
            <div key={k} className="rounded-2xl border border-slate-200 p-6">
              <Icon className="h-8 w-8 text-brand-blue" />
              <h3 className="mt-4 font-semibold">{t(`landing.${k}t`)}</h3>
              <p className="mt-1 text-sm text-slate-600">{t(`landing.${k}d`)}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="bg-slate-50 px-6 py-16">
        <div className="mx-auto max-w-6xl">
          <h2 className="text-center text-3xl font-bold">{t("landing.howTitle")}</h2>
          <ol className="mt-10 grid gap-5 md:grid-cols-3">
            {(["s1", "s2", "s3"] as const).map((s, i) => (
              <li key={s} className="rounded-2xl bg-white p-6 shadow-sm">
                <span className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-purple font-bold text-white">{i + 1}</span>
                <h3 className="mt-4 font-semibold">{t(`landing.${s}`)}</h3>
                <p className="mt-1 text-sm text-slate-600">{t(`landing.${s}d`)}</p>
              </li>
            ))}
          </ol>
          <div className="mt-10 text-center"><Link to="/app" className="rounded-full bg-brand-blue px-8 py-3 font-medium text-white">{t("landing.startFree")}</Link></div>
        </div>
      </section>
    </div>
  );
}
