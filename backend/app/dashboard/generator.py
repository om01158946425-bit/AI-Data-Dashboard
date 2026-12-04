"""Builds widget lists from the dataset structure. Every widget states its source and is computed from all rows."""
from __future__ import annotations

import pandas as pd

from app.analytics.profile import _f, coerce


def _period(typed: pd.DataFrame, col: str, span_days: int):
    freq = "D" if span_days <= 62 else "Y" if span_days > 5 * 365 else "M"
    return typed[col].dt.to_period(freq), freq


def _kpi(wid, column, agg, value=None, text=None, scope="column", **extra):
    return {"id": wid, "type": "kpi", "title": column or "", "scope": scope, "source": {"column": column, "agg": agg},
            "value": value, "text": text, **extra}


def _trend(typed, date_col, span, value_col, wid):
    per, freq = _period(typed, date_col, span)
    ok = typed[date_col].notna()
    if value_col:
        s = typed.loc[ok, value_col].groupby(per[ok]).sum()
        src = {"date": date_col, "column": value_col, "agg": "sum", "freq": freq}
    else:
        s = typed.loc[ok, date_col].groupby(per[ok]).count()
        src = {"date": date_col, "agg": "count", "freq": freq}
    return {"id": wid, "type": "line", "title": "", "source": src, "excluded_rows": int((~ok).sum()),
            "data": [{"x": str(k), "y": _f(v)} for k, v in s.sort_index().items()]}


def _bar(typed, cat, value_col, wid):
    ok = typed[cat].notna()
    if value_col:
        g = typed.loc[ok].groupby(cat)[value_col].sum()
        src = {"category": cat, "column": value_col, "agg": "sum"}
    else:
        g = typed.loc[ok].groupby(cat).size()
        src = {"category": cat, "agg": "count"}
    top = g.sort_values(ascending=False).head(10)
    return {"id": wid, "type": "bar", "title": "", "source": src, "groups": int(len(g)), "excluded_rows": int((~ok).sum()),
            "data": [{"x": str(k), "y": _f(v)} for k, v in top.items()]}


def _donut(typed, cat, wid):
    vc = typed[cat].dropna().astype(str).value_counts()
    return {"id": wid, "type": "donut", "title": "", "source": {"category": cat, "agg": "count"},
            "data": [{"x": str(k), "y": int(v)} for k, v in vc.items()]}


def _hist(col, wid):
    return {"id": wid, "type": "histogram", "title": "", "source": {"column": col["name"]}, "data": col["histogram"]}


def generate_dashboard(df: pd.DataFrame, profile: dict) -> list[dict]:
    """Overview dashboard for the whole file."""
    cols = profile["columns"]
    typed = coerce(df, {c["name"]: c["type"] for c in cols})
    numeric = [c for c in cols if c["type"] == "numeric"]
    cats = [c for c in cols if c["type"] == "categorical"]
    dates = [c for c in cols if c["type"] in ("date", "datetime")]
    w: list[dict] = [{"id": "kpi-rows", "type": "kpi", "title": "rows", "scope": "overview", "source": {"agg": "count"},
                      "value": profile["rows"]}]
    for c in numeric[:3]:
        w.append(_kpi(f"kpi-{c['name']}", c["name"], "sum", c["sum"], scope="overview",
                      secondary={"label": "mean", "value": c["mean"]}))
    if dates:
        w.append(_trend(typed, dates[0]["name"], dates[0]["span_days"], numeric[0]["name"] if numeric else None, "trend"))
    if cats:
        w.append(_bar(typed, cats[0]["name"], numeric[0]["name"] if numeric else None, "bar"))
    if len(cats) > 1 and cats[1]["unique"] <= 8:
        w.append(_donut(typed, cats[1]["name"], "donut"))
    if numeric:
        w.append(_hist(numeric[0], "hist"))
    notes = [{"kind": "duplicates", "n": profile["duplicates"]}, {"kind": "missing", "n": profile["missing_cells"]}]
    if profile["correlations"]:
        t = profile["correlations"][0]
        notes.append({"kind": "correlation", "a": t["a"], "b": t["b"], "r": t["r"]})
    w.append({"id": "insights", "type": "insight", "title": "", "source": {"agg": "profile"}, "data": notes})
    brief = ("name", "type", "count", "missing", "missing_pct", "unique", "mean", "min", "max")
    w.append({"id": "columns", "type": "columns", "title": "", "data": [{k: c.get(k) for k in brief} for c in cols]})
    head = list(df.columns)  # every column, so nothing in the file is left out of the preview
    sample = df.head(10)[head]
    w.append({"id": "table", "type": "table", "title": "", "display_only": True, "total_rows": profile["rows"],
              "data": {"columns": head, "rows": sample.astype(object).where(sample.notna(), None).values.tolist()}})
    return w


def generate_column_dashboards(df: pd.DataFrame, profile: dict) -> list[dict]:
    """One dashboard per column, shaped by that column's detected type."""
    cols = profile["columns"]
    typed = coerce(df, {c["name"]: c["type"] for c in cols})
    num0 = next((c for c in cols if c["type"] == "numeric"), None)
    cat0 = next((c for c in cols if c["type"] == "categorical"), None)
    date0 = next((c for c in cols if c["type"] in ("date", "datetime")), None)
    out = []
    for c in cols:
        n, t, i = c["name"], c["type"], f"{c['name']}"
        k = [_kpi(f"{i}-missing", n, "missing", c["missing"]), _kpi(f"{i}-unique", n, "unique", c["unique"])]
        w: list[dict] = []
        if t == "numeric":
            k = [_kpi(f"{i}-{a}", n, a, c[a]) for a in ("sum", "mean", "median", "min", "max", "std")]
            k += [_kpi(f"{i}-outliers", n, "outliers", c["outliers"]), _kpi(f"{i}-missing", n, "missing", c["missing"])]
            w.append(_hist(c, f"{i}-hist"))
            if date0:
                w.append(_trend(typed, date0["name"], date0["span_days"], n, f"{i}-trend"))
            if cat0:
                w.append(_bar(typed, cat0["name"], n, f"{i}-bar"))
        elif t == "categorical":
            w.append(_bar(typed, n, None, f"{i}-bar"))
            if c["unique"] <= 8:
                w.append(_donut(typed, n, f"{i}-donut"))
            if num0:
                w.append(_bar(typed, n, num0["name"], f"{i}-bar-sum"))
        elif t in ("date", "datetime"):
            k = [_kpi(f"{i}-earliest", n, "earliest", text=c["min"][:10]), _kpi(f"{i}-latest", n, "latest", text=c["max"][:10]),
                 _kpi(f"{i}-span", n, "span", c["span_days"]), _kpi(f"{i}-missing", n, "missing", c["missing"])]
            w.append(_trend(typed, n, c["span_days"], None, f"{i}-trend"))
            if num0:
                w.append(_trend(typed, n, c["span_days"], num0["name"], f"{i}-trend-sum"))
        elif t == "boolean":
            w.append(_donut(typed, n, f"{i}-donut"))
        elif t == "text" and c.get("top") and c["top"][0]["count"] > 1:
            w.append(_bar(typed, n, None, f"{i}-bar"))
        out.append({"column": n, "type": t, "widgets": k + w})
    return out
