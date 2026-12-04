"""Self-contained HTML report (English or Arabic/RTL). Every user-controlled string is escaped."""
from __future__ import annotations

from datetime import datetime, timezone
from html import escape as esc

T = {
    "en": {"title": "Data report", "file": "File", "generated": "Generated", "summary": "Summary", "rows": "Rows used", "cols": "Columns",
           "rejected": "Rows rejected", "dups": "Duplicate rows", "missing": "Missing cells", "findings": "Key findings",
           "quality_ok": "No duplicate rows and no missing cells were found.", "dups_f": "{n} duplicate rows were found.",
           "missing_f": "{n} cells have no value.", "col_missing": "Column “{c}” is missing {p}% of its values.",
           "num_f": "“{c}”: total {s}, average {m}, from {lo} to {hi}.", "outl_f": "“{c}” has {n} unusually high or low values.",
           "cat_f": "In “{c}”, the most common value is “{v}” ({p}% of rows).", "date_f": "“{c}” covers {a} to {b}.",
           "corr_f": "“{a}” and “{b}” move together (correlation {r}).", "columns": "Columns", "name": "Column", "type": "Type",
           "missing_pct": "Missing %", "unique": "Distinct", "numbers": "Number columns", "sum": "Total", "mean": "Average",
           "median": "Median", "min": "Lowest", "max": "Highest", "std": "Std. dev.", "top": "Most common values in", "trend": "Trend",
           "cleaning": "Data cleaning", "cleaning_note": "The report describes the cleaned data. The original file is unchanged.",
           "before": "Rows before", "after": "Rows after", "ops": {"trim": "Trimmed spaces", "remove_duplicates": "Removed duplicate rows",
           "fill_missing": "Filled missing values", "drop_missing_rows": "Removed rows with missing values",
           "remove_outliers": "Removed outliers", "text_case": "Changed text case"},
           "types": {"numeric": "Numbers", "categorical": "Categories", "date": "Date", "datetime": "Date and time", "boolean": "Yes / No",
                     "text": "Text", "identifier": "Identifier", "empty": "Empty"}},
    "ar": {"title": "تقرير البيانات", "file": "الملف", "generated": "تاريخ الإنشاء", "summary": "ملخص", "rows": "الصفوف المستخدمة", "cols": "الأعمدة",
           "rejected": "الصفوف المرفوضة", "dups": "صفوف مكررة", "missing": "خلايا فاضية", "findings": "أهم النتائج",
           "quality_ok": "مفيش صفوف مكررة ولا خلايا فاضية.", "dups_f": "لقينا {n} صف مكرر.", "missing_f": "{n} خلية مفيهاش قيمة.",
           "col_missing": "العمود «{c}» ناقص {p}% من قيمه.", "num_f": "«{c}»: المجموع {s}، المتوسط {m}، من {lo} إلى {hi}.",
           "outl_f": "«{c}» فيه {n} قيمة عالية أو واطية بشكل غير عادي.", "cat_f": "في «{c}»، أكتر قيمة تكرارًا هي «{v}» ({p}% من الصفوف).",
           "date_f": "«{c}» بيغطي من {a} إلى {b}.", "corr_f": "«{a}» و«{b}» بيتحركوا مع بعض (معامل الارتباط {r}).",
           "columns": "الأعمدة", "name": "العمود", "type": "النوع", "missing_pct": "الفاضي %", "unique": "قيم مختلفة", "numbers": "الأعمدة الرقمية",
           "sum": "المجموع", "mean": "المتوسط", "median": "الوسيط", "min": "الأقل", "max": "الأكبر", "std": "الانحراف", "top": "أكثر القيم تكرارًا في",
           "trend": "الاتجاه", "cleaning": "تنظيف البيانات", "cleaning_note": "التقرير بيوصف البيانات بعد التنظيف. الملف الأصلي ما اتغيّرش.",
           "before": "الصفوف قبل", "after": "الصفوف بعد", "ops": {"trim": "إزالة المسافات الزايدة", "remove_duplicates": "حذف الصفوف المكررة",
           "fill_missing": "ملء القيم الفاضية", "drop_missing_rows": "حذف الصفوف الناقصة", "remove_outliers": "حذف القيم الشاذة",
           "text_case": "تغيير حالة الحروف"},
           "types": {"numeric": "أرقام", "categorical": "فئات", "date": "تاريخ", "datetime": "تاريخ ووقت", "boolean": "نعم / لا",
                     "text": "نص", "identifier": "معرّف", "empty": "فاضي"}},
}


def _n(v) -> str:
    if v is None:
        return "—"
    return f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}" if isinstance(v, int) else str(v)


def _bars(data: list[dict]) -> str:
    if not data:
        return ""
    top = max(d["y"] or 0 for d in data) or 1
    rows = "".join(
        f'<tr><td class="l">{esc(str(d["x"]))}</td><td class="b"><svg width="100%" height="14" aria-hidden="true"><rect width="{(d["y"] or 0) / top * 100:.1f}%" height="14" rx="3" fill="#1F5BFF"/></svg></td><td class="v">{_n(d["y"])}</td></tr>'
        for d in data)
    return f'<table class="bars">{rows}</table>'


def _line(data: list[dict]) -> str:
    pts = [d["y"] for d in data if d["y"] is not None]
    if len(pts) < 2:
        return ""
    lo, hi = min(pts), max(pts)
    span = (hi - lo) or 1
    xy = " ".join(f"{i / (len(pts) - 1) * 600:.1f},{110 - (v - lo) / span * 100:.1f}" for i, v in enumerate(pts))
    return f'<svg viewBox="0 0 600 120" width="100%" role="img"><polyline points="{xy}" fill="none" stroke="#1F5BFF" stroke-width="2.5"/></svg><p class="m">{esc(str(data[0]["x"]))} → {esc(str(data[-1]["x"]))}</p>'


def build_report(filename: str, ingest: dict, profile: dict, widgets: list[dict], lang: str = "en", cleaning: dict | None = None) -> str:
    t = T["ar" if lang == "ar" else "en"]
    cols = profile["columns"]
    rows = profile["rows"]
    f = []
    if not profile["duplicates"] and not profile["missing_cells"]:
        f.append(t["quality_ok"])
    if profile["duplicates"]:
        f.append(t["dups_f"].format(n=_n(profile["duplicates"])))
    if profile["missing_cells"]:
        f.append(t["missing_f"].format(n=_n(profile["missing_cells"])))
    for c in cols:
        if c["missing_pct"] and c["missing_pct"] >= 20:
            f.append(t["col_missing"].format(c=esc(c["name"]), p=_n(round(c["missing_pct"], 1))))
    for c in cols:
        if c["type"] == "numeric":
            f.append(t["num_f"].format(c=esc(c["name"]), s=_n(c["sum"]), m=_n(c["mean"]), lo=_n(c["min"]), hi=_n(c["max"])))
            if c["outliers"]:
                f.append(t["outl_f"].format(c=esc(c["name"]), n=_n(c["outliers"])))
        elif c["type"] == "categorical" and c.get("top"):
            f.append(t["cat_f"].format(c=esc(c["name"]), v=esc(c["top"][0]["value"]), p=_n(round(c["top"][0]["pct"], 1))))
        elif c["type"] in ("date", "datetime"):
            f.append(t["date_f"].format(c=esc(c["name"]), a=esc(c["min"][:10]), b=esc(c["max"][:10])))
    for r in profile["correlations"][:3]:
        f.append(t["corr_f"].format(a=esc(r["a"]), b=esc(r["b"]), r=r["r"]))

    def row(c):
        return f'<tr><td>{esc(c["name"])}</td><td>{t["types"].get(c["type"], "")}</td><td>{_n(round(c["missing_pct"] or 0, 1))}</td><td>{_n(c["unique"])}</td></tr>'

    nums = [c for c in cols if c["type"] == "numeric"]
    out = [f'<!doctype html><html lang="{lang}" dir="{"rtl" if lang == "ar" else "ltr"}"><head><meta charset="utf-8">',
           f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{t["title"]} – {esc(filename)}</title>',
           '<style>body{font:15px/1.6 system-ui,"Segoe UI",Tahoma,sans-serif;color:#0F2430;max-width:920px;margin:0 auto;padding:32px}h1{margin:0}h2{margin-top:32px;border-bottom:2px solid #1F5BFF;padding-bottom:4px}'
           'table{border-collapse:collapse;width:100%;margin:8px 0}td,th{padding:6px 8px;border-bottom:1px solid #dde5ea;text-align:start}th{color:#5B717C}.k{display:flex;flex-wrap:wrap;gap:12px}.k div{flex:1;min-width:130px;border:1px solid #dde5ea;border-radius:10px;padding:10px}'
           '.k b{display:block;font-size:22px;color:#1F5BFF}.m{color:#5B717C;font-size:13px}.bars td.l{width:30%}.bars td.v{width:12%;text-align:end}.bars td.b{width:58%}@media print{body{padding:0}}</style></head><body>',
           f'<h1>{t["title"]}</h1><p class="m">{t["file"]}: {esc(filename)} · {t["generated"]}: {datetime.now(timezone.utc).strftime("%Y-%m-%d")}</p>',
           f'<h2>{t["summary"]}</h2><div class="k"><div><b>{_n(rows)}</b>{t["rows"]}</div><div><b>{_n(len(cols))}</b>{t["cols"]}</div>'
           f'<div><b>{_n(ingest["rejected_rows"])}</b>{t["rejected"]}</div><div><b>{_n(profile["duplicates"])}</b>{t["dups"]}</div><div><b>{_n(profile["missing_cells"])}</b>{t["missing"]}</div></div>']
    if cleaning:
        out.append(f'<h2>{t["cleaning"]}</h2><p class="m">{t["cleaning_note"]}</p><p>{t["before"]}: {_n(cleaning["rows_before"])} · {t["after"]}: {_n(cleaning["rows_after"])}</p><ul>')
        for e in cleaning["log"]:
            n = e.get("rows", e.get("cells", 0))
            out.append(f'<li>{t["ops"].get(e["op"], esc(e["op"]))}{" – " + esc(e["column"]) if e.get("column") else ""}: {_n(n)}</li>')
        out.append("</ul>")
    out.append(f'<h2>{t["findings"]}</h2><ul>' + "".join(f"<li>{x}</li>" for x in f) + "</ul>")
    out.append(f'<h2>{t["columns"]}</h2><table><tr><th>{t["name"]}</th><th>{t["type"]}</th><th>{t["missing_pct"]}</th><th>{t["unique"]}</th></tr>{"".join(row(c) for c in cols)}</table>')
    if nums:
        out.append(f'<h2>{t["numbers"]}</h2><table><tr><th>{t["name"]}</th>' + "".join(f"<th>{t[k]}</th>" for k in ("sum", "mean", "median", "min", "max", "std")) + "</tr>"
                   + "".join(f'<tr><td>{esc(c["name"])}</td>' + "".join(f"<td>{_n(c[k])}</td>" for k in ("sum", "mean", "median", "min", "max", "std")) + "</tr>" for c in nums) + "</table>")
    trend = next((w for w in widgets if w["type"] == "line"), None)
    if trend and _line(trend["data"]):
        out.append(f'<h2>{t["trend"]}</h2>{_line(trend["data"])}')
    for c in cols:
        if c["type"] == "categorical" and c.get("top"):
            out.append(f'<h2>{t["top"]} {esc(c["name"])}</h2>' + _bars([{"x": x["value"], "y": x["count"]} for x in c["top"]]))
    out.append("</body></html>")
    return "".join(out)
