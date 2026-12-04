const v = (n) => `rgb(var(--${n}) / <alpha-value>)`;
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: { extend: { colors: { bg: v("bg"), surface: v("surface"), ink: v("ink"), mute: v("mute"), line: v("line"), primary: v("primary"), accent: v("accent"), brand: { navy: "#07124A", blue: "#1F5BFF", cyan: "#1FB6FF", purple: "#6D3BF2", lav: "#A58BFF", teal: "#12C2A8" } }, fontFamily: { sans: ["var(--font)", "system-ui", "sans-serif"] } } },
};
