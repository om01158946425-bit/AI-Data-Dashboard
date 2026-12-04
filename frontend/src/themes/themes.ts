export const THEMES = [
  { id: "ocean", bg: "#0A1238", primary: "#2F6BFF", accent: "#22D3EE" },
  { id: "lagoon", bg: "#E8EEF0", primary: "#0B7C86", accent: "#D6336C" },
  { id: "midnight", bg: "#0F172A", primary: "#2563EB", accent: "#38BDF8" },
  { id: "business", bg: "#FFFFFF", primary: "#16A34A", accent: "#22C55E" },
  { id: "purple", bg: "#F5F3FF", primary: "#6D28D9", accent: "#A78BFA" },
  { id: "emerald", bg: "#071C18", primary: "#059669", accent: "#34D399" },
  { id: "sunset", bg: "#FFF7ED", primary: "#EA580C", accent: "#F59E0B" },
] as const;
export type ThemeId = (typeof THEMES)[number]["id"];
export function savedTheme(): ThemeId {
  const t = localStorage.getItem("dv-dash-theme");
  return THEMES.some((x) => x.id === t) ? (t as ThemeId) : "ocean";
}
export function saveTheme(id: ThemeId) { localStorage.setItem("dv-dash-theme", id); }
