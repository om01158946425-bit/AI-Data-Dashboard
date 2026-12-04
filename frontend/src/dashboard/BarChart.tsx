import { useEffect, useRef } from "react";
import * as echarts from "echarts";

interface Props { labels: string[]; values: number[]; theme: string; rtl: boolean }
export default function BarChart({ labels, values, theme, rtl }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const css = getComputedStyle(ref.current);
    const c = (n: string) => `rgb(${css.getPropertyValue(n).trim().split(" ").join(",")})`;
    const chart = echarts.init(ref.current);
    chart.setOption({
      textStyle: { color: c("--mute") },
      grid: { left: 8, right: 8, top: 16, bottom: 8, containLabel: true },
      tooltip: { trigger: "axis" },
      xAxis: { type: "category", data: labels, inverse: rtl, axisLabel: { color: c("--mute") }, axisLine: { lineStyle: { color: c("--line") } } },
      yAxis: { type: "value", position: rtl ? "right" : "left", axisLabel: { color: c("--mute") }, splitLine: { lineStyle: { color: c("--line") } } },
      series: [{ type: "bar", data: values, itemStyle: { color: c("--primary"), borderRadius: [6, 6, 0, 0] } }],
    });
    const onResize = () => chart.resize();
    window.addEventListener("resize", onResize);
    return () => { window.removeEventListener("resize", onResize); chart.dispose(); };
  }, [labels, values, theme, rtl]);
  return <div ref={ref} style={{ height: 300 }} />;
}
