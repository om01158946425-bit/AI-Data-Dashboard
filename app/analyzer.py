import math
import re
import warnings

import pandas as pd

from .templates_def import TEMPLATES

warnings.filterwarnings("ignore", message="Could not infer format")

# columns whose names look like money/main measures are preferred as the default metric
_MAIN_HINTS = ("مبيعات", "ايراد", "إيراد", "سعر", "اجمالي", "إجمالي", "ربح", "مبلغ", "قيمة",
               "sales", "revenue", "amount", "total", "price", "profit", "income", "cost")

_AR = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")
_UNITS = re.compile(r"(egp|usd|sar|eur|جنيه|ج\.م|ر\.س|ريال|دولار)", re.I)
_NUMERIC = re.compile(r"^-?\d+(\.\d+)?$")


def _clean_numbers(df: pd.DataFrame) -> pd.DataFrame:
    """Turn text columns like '1,200 ج.م' or '٣٥٠' into real numbers (only if almost all values look numeric)."""
    for c in df.columns:
        s = df[c]
        if (pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s)
                or pd.api.types.is_bool_dtype(s)):
            continue
        non_null = s.dropna()
        if non_null.empty:
            continue
        txt = (
            non_null.astype(str).str.strip().str.translate(_AR)
            .str.replace(_UNITS, "", regex=True)
            .str.replace(r"[\s$€£%٪,]", "", regex=True)
        )
        ok = txt.str.match(_NUMERIC)
        if ok.mean() >= 0.9:
            cleaned = pd.Series(pd.NA, index=s.index, dtype="object")
            cleaned.loc[non_null.index] = txt
            df[c] = pd.to_numeric(cleaned, errors="coerce")
    return df


def read_table(path: str) -> pd.DataFrame:
    df = pd.read_csv(path) if path.lower().endswith(".csv") else pd.read_excel(path)
    df.columns = [str(c).strip() for c in df.columns]
    return _clean_numbers(df)


def column_kind(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "category"
    if pd.api.types.is_numeric_dtype(s):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "date"
    try:
        parsed = pd.to_datetime(s.dropna().head(50), errors="raise")
        if len(parsed):
            return "date"
    except (ValueError, TypeError, OverflowError):
        pass
    return "category"


def profile(df: pd.DataFrame) -> list[dict]:
    return [{"name": str(c), "kind": column_kind(df[c])} for c in df.columns]


def _f(x) -> float:
    x = float(x)
    return x if math.isfinite(x) else 0.0


def build_widgets(df: pd.DataFrame, cols: list[dict], template: str, options: dict | None = None) -> list[dict]:
    if template not in TEMPLATES:
        raise ValueError("unknown template")
    kinds = {c["name"]: c["kind"] for c in cols}
    options = options or {}

    def pick(key: str, kind: str):
        name = options.get(key)
        if not name:
            return None
        if kinds.get(name) != kind:
            raise ValueError(f"'{name}' is not a valid {key} column")
        return name

    metric = pick("metric", "number")
    category = pick("category", "category")
    date = pick("date", "date")

    nums = [metric] if metric else [n for n, k in kinds.items() if k == "number"]
    nums.sort(key=lambda c: 0 if any(h in c.lower() for h in _MAIN_HINTS) else 1)  # stable
    cats_all = [n for n, k in kinds.items() if k == "category"]
    dates = [date] if date else [n for n, k in kinds.items() if k == "date"]
    if category:
        cat = category
    else:
        good = [c for c in cats_all if 2 <= df[c].nunique(dropna=True) <= 30]
        cat = (good or cats_all or [None])[0]

    widgets: list[dict] = []
    if not nums:
        return widgets

    if template == "minimal":
        widgets.append({"type": "kpi", "title": f"إجمالي {nums[0]}", "value": _f(df[nums[0]].sum())})
    elif metric:
        widgets.append({"type": "kpi", "title": f"إجمالي {metric}", "value": _f(df[metric].sum())})
        widgets.append({"type": "kpi", "title": f"متوسط {metric}", "value": _f(df[metric].mean())})
        widgets.append({"type": "kpi", "title": f"أعلى قيمة في {metric}", "value": _f(df[metric].max())})
        widgets.append({"type": "kpi", "title": "عدد الصفوف", "value": float(len(df))})
    else:
        for n in nums[:4]:
            widgets.append({"type": "kpi", "title": f"إجمالي {n}", "value": _f(df[n].sum())})

    n = nums[0]
    if dates and template != "minimal":
        d = dates[0]
        tmp = pd.DataFrame({"d": pd.to_datetime(df[d], errors="coerce"), "v": df[n]}).dropna()
        if len(tmp):
            series = tmp.groupby(tmp["d"].dt.to_period("M"))["v"].sum()
            widgets.append({
                "type": "line", "title": f"{n} حسب الشهر",
                "labels": [str(p) for p in series.index],
                "values": [_f(v) for v in series.values],
            })

    if cat:
        top = df.groupby(cat)[n].sum().sort_values(ascending=False).head(10)
        if len(top):
            widgets.append({
                "type": "bar", "title": f"{n} حسب {cat}",
                "labels": [str(i) for i in top.index],
                "values": [_f(v) for v in top.values],
            })
            if template in ("executive", "sales") and 2 <= len(top) <= 8 and (top > 0).all():
                widgets.append({
                    "type": "pie", "title": f"توزيع {cat}",
                    "labels": [str(i) for i in top.index],
                    "values": [_f(v) for v in top.values],
                })
    return widgets
