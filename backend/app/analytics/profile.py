"""Column type detection and statistics. Every figure is computed from the full dataset."""
from __future__ import annotations

import math
import re

import numpy as np
import pandas as pd

ID_NAME = re.compile(r"(^id$|_id$|^id_|\bid\b|code|uuid|كود|رقم)", re.I)
TRUE_WORDS = {"true", "yes", "y", "نعم"}
FALSE_WORDS = {"false", "no", "n", "لا"}


def _f(v):
    """JSON-safe float (NaN/inf -> None)."""
    if v is None:
        return None
    v = float(v)
    return v if math.isfinite(v) else None


def clean(s: pd.Series) -> pd.Series:
    def fix(v):
        if isinstance(v, str):
            return None if not v.strip() else v
        return None if pd.isna(v) else v

    return s.astype(object).map(fix)


def to_numeric(s: pd.Series) -> pd.Series:
    def conv(v):
        if isinstance(v, (bool, np.bool_)):
            return np.nan
        if isinstance(v, (int, float, np.number)):
            x = float(v)
        elif isinstance(v, str):
            try:
                x = float(v.strip().replace(",", "").replace("٬", ""))
            except ValueError:
                return np.nan
        else:
            return np.nan
        return x if math.isfinite(x) else np.nan

    return s.map(conv).astype(float)


def _is_bool(nn: pd.Series) -> bool:
    def ok(v):
        return isinstance(v, (bool, np.bool_)) or (isinstance(v, str) and v.strip().lower() in TRUE_WORDS | FALSE_WORDS)

    return bool(nn.map(ok).all())


def _parse_dates(nn: pd.Series) -> pd.Series:
    return pd.to_datetime(nn.astype(object), errors="coerce", format="mixed")


def detect_type(name: str, s: pd.Series) -> str:
    nn = clean(s).dropna()
    n = len(nn)
    if n == 0:
        return "empty"
    if _is_bool(nn):
        return "boolean"
    nunique = nn.astype(str).nunique()
    if to_numeric(nn).notna().all():
        return "identifier" if ID_NAME.search(name) and nunique / n > 0.95 else "numeric"
    parsed = _parse_dates(nn)
    if parsed.notna().mean() >= 0.95 and not to_numeric(nn).notna().any():
        p = parsed.dropna()
        return "datetime" if (p != p.dt.normalize()).any() else "date"
    if nunique <= max(20, 0.05 * n) and nunique < n:
        return "categorical"
    if ID_NAME.search(name) and nunique / n > 0.95:
        return "identifier"
    return "text"


def profile_column(name: str, s: pd.Series, ctype: str) -> dict:
    cs = clean(s)
    nn = cs.dropna()
    total = len(cs)
    if ctype in ("numeric", "date", "datetime") and nn.empty:
        ctype = "empty"  # e.g. a filtered subset where the column has no values
    out = {"name": name, "type": ctype, "count": int(len(nn)), "missing": int(total - len(nn)),
           "missing_pct": _f(100 * (total - len(nn)) / total) if total else 0.0, "unique": int(nn.astype(str).nunique())}
    if ctype == "numeric" and len(nn):
        x = to_numeric(nn)
        q1, med, q3 = (float(v) for v in x.quantile([0.25, 0.5, 0.75]))
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        counts, edges = np.histogram(x, bins=min(10, max(1, out["unique"])))
        out.update(sum=_f(x.sum()), mean=_f(x.mean()), median=_f(med), min=_f(x.min()), max=_f(x.max()),
                   std=_f(x.std(ddof=1)) if len(x) > 1 else None, variance=_f(x.var(ddof=1)) if len(x) > 1 else None,
                   q1=_f(q1), q3=_f(q3), outliers=int(((x < lo) | (x > hi)).sum()),
                   histogram={"counts": [int(c) for c in counts], "edges": [float(e) for e in edges]})
    elif ctype in ("date", "datetime") and len(nn):
        p = _parse_dates(nn).dropna()
        out.update(min=p.min().isoformat(), max=p.max().isoformat(), span_days=int((p.max() - p.min()).days))
    elif ctype in ("categorical", "boolean", "text") and len(nn):
        vc = nn.astype(str).value_counts().head(10)
        out["top"] = [{"value": k, "count": int(v), "pct": _f(100 * v / len(nn))} for k, v in vc.items()]
        if ctype != "text" and out["unique"] <= 100:
            out["values"] = sorted(nn.astype(str).unique().tolist())  # lets the UI offer every value as a filter
    return out


def coerce(df: pd.DataFrame, types: dict[str, str]) -> pd.DataFrame:
    """Typed copy used for aggregation (numeric -> float, dates -> datetime64)."""
    out = pd.DataFrame(index=df.index)
    for c in df.columns:
        s = clean(df[c])
        t = types.get(c)
        out[c] = to_numeric(s) if t == "numeric" else _parse_dates(s) if t in ("date", "datetime") else s
    return out


def profile_dataframe(df: pd.DataFrame, types: dict[str, str] | None = None) -> dict:
    """`types` forces the column types (used for filtered subsets so they match the full file)."""
    cols, numeric = [], {}
    for c in df.columns:
        t = (types or {}).get(c) or detect_type(c, df[c])
        cols.append(profile_column(c, df[c], t))
        if t == "numeric":
            numeric[c] = to_numeric(clean(df[c]))
    corr = []
    if len(numeric) >= 2:
        m = pd.DataFrame(numeric).corr()
        names = list(m.columns)
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                r = m.iloc[i, j]
                if pd.notna(r) and abs(r) >= 0.5:
                    corr.append({"a": names[i], "b": names[j], "r": round(float(r), 3)})
        corr.sort(key=lambda d: -abs(d["r"]))
    return {"rows": int(len(df)), "columns": cols, "duplicates": int(df.duplicated().sum()),
            "missing_cells": int(sum(c["missing"] for c in cols)), "correlations": corr[:10]}
