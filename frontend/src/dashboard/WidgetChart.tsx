import { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { Widget } from "../services/api";

export type ChartType = "bar" | "line" | "area" | "donut";

/** Chart types that make sense for a widget's data. */
export function allowedTypes(w: Widget): ChartType[] {
  switch (w.type) {
    case "histogram": return ["bar", "line", "area"];
    case "line": return ["line", "area", "bar"];
    case "donut": return ["donut", "bar"];
    default: return ["bar", "line", "area", "donut"];
  }
}
export const defaultType = (w: Widget): ChartType => (w.type === "histogram" ? "bar" : (w.type as ChartType));

interface Props { widget: Widget; chartType: ChartType; themeKey: string; rtl: boolean; onSelect?: (name: string) => void }

export default function WidgetChart({ widget, chartType, themeKey, rtl, onSelect }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const selectRef = useRef(onSelect);
  selectRef.current = onSelect;  // keeps the latest handler without re-creating the chart
  const interactive = !!onSelect;
  useEffect(() => {
    if (!ref.current) return;
    const css = getComputedStyle(ref.current);
    const rgb = (n: string, a = 1) => `rgb(${css.getPropertyValue(n).trim()} / ${a})`;
    const axis = { axisLabel: { color: rgb("--mute") }, axisLine: { lineStyle: { color: rgb("--line") } }, splitLine: { lineStyle: { color: rgb("--line") } } };
    const d = widget.data;
    const pts: { x: string; y: number }[] =
      widget.type === "histogram"
        ? d.counts.map((c: number, i: number) => ({ x: `${+d.edges[i].toFixed(1)}–${+d.edges[i + 1].toFixed(1)}`, y: c }))
        : d;
    const base = { textStyle: { color: rgb("--mute") }, tooltip: { trigger: chartType === "donut" ? "item" : "axis" } };
    let option: object;
    if (chartType === "donut") {
      const palette = [rgb("--primary"), rgb("--accent"), rgb("--primary", 0.6), rgb("--accent", 0.6), rgb("--mute"), rgb("--primary", 0.35)];
      option = { ...base, color: palette, series: [{ type: "pie", cursor: interactive ? "pointer" : "default", radius: ["55%", "80%"], label: { color: rgb("--mute") },
        itemStyle: { borderColor: rgb("--surface"), borderWidth: 2 }, data: pts.map((p) => ({ name: p.x, value: p.y })) }] };
    } else {
      const series = chartType === "bar"
        ? { type: "bar", cursor: interactive ? "pointer" : "default", data: pts.map((p) => p.y), itemStyle: { color: rgb("--primary"), borderRadius: [6, 6, 0, 0] } }
        : { type: "line", data: pts.map((p) => p.y), smooth: true, showSymbol: pts.length < 40, lineStyle: { color: rgb("--primary"), width: 3 },
            itemStyle: { color: rgb("--primary") }, ...(chartType === "area" ? { areaStyle: { color: rgb("--primary", 0.18) } } : {}) };
      option = { ...base, grid: { left: 8, right: 8, top: 16, bottom: 8, containLabel: true },
        xAxis: { type: "category", data: pts.map((p) => p.x), inverse: rtl, ...axis, splitLine: { show: false } },
        yAxis: { type: "value", position: rtl ? "right" : "left", ...axis }, series: [series] };
    }
    const chart = echarts.init(ref.current);
    chart.setOption(option);
    if (interactive) chart.on("click", (p: { name?: string }) => { if (p.name) selectRef.current?.(p.name); });
    const onResize = () => chart.resize();
    window.addEventListener("resize", onResize);
    return () => { window.removeEventListener("resize", onResize); chart.dispose(); };
  }, [widget, chartType, themeKey, rtl, interactive]);
  return <div ref={ref} style={{ height: 280 }} role="img" aria-label={widget.title} />;
}
