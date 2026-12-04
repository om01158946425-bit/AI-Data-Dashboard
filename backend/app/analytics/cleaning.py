"""Optional, non-destructive data cleaning. The original file is never modified: a recipe is applied on the fly."""
from __future__ import annotations

import pandas as pd

from app.analytics.profile import clean, to_numeric

OPS = {"trim", "remove_duplicates", "fill_missing", "drop_missing_rows", "remove_outliers", "text_case"}
STRATEGIES = {"mean", "median", "zero", "mode", "value"}
CASES = {"lower", "upper", "title"}


class CleaningError(ValueError):
    pass


def _need(df: pd.DataFrame, col) -> str:
    if not isinstance(col, str) or col not in df.columns:
        raise CleaningError(f"unknown column: {col}")
    return col


def _map_text(series: pd.Series, fn) -> tuple[pd.Series, int]:
    new = series.map(lambda v: fn(v) if isinstance(v, str) else v)
    changed = sum(1 for a, b in zip(series, new) if isinstance(a, str) and a != b)
    return new, changed


def clean_dataframe(df: pd.DataFrame, recipe: list[dict]) -> tuple[pd.DataFrame, list[dict]]:
    df = df.copy()
    log: list[dict] = []
    for step in recipe:
        op = step.get("op")
        if op not in OPS:
            raise CleaningError(f"unknown operation: {op}")
        entry = {"op": op, "column": step.get("column")}

        if op == "trim":
            cols = [_need(df, step["column"])] if step.get("column") else list(df.columns)
            cells = 0
            for c in cols:
                df[c], n = _map_text(df[c].astype(object), str.strip)
                cells += n
            entry["cells"] = cells

        elif op == "remove_duplicates":
            dup = df.duplicated()
            entry["rows"] = int(dup.sum())
            df = df[~dup]

        elif op == "fill_missing":
            c = _need(df, step.get("column"))
            strategy = step.get("strategy")
            if strategy not in STRATEGIES:
                raise CleaningError("invalid strategy")
            col = clean(df[c])
            mask = col.isna()
            entry.update(strategy=strategy, cells=int(mask.sum()))
            if mask.any():
                if strategy in ("mean", "median", "zero"):
                    nums = to_numeric(col)
                    if strategy != "zero" and nums.notna().sum() == 0:
                        raise CleaningError(f"{c} has no numbers to calculate a {strategy} from")
                    fill = {"mean": nums.mean, "median": nums.median, "zero": lambda: 0.0}[strategy]()
                    fill = round(float(fill), 6)
                elif strategy == "mode":
                    nn = col.dropna()
                    if nn.empty:
                        raise CleaningError(f"{c} has no values")
                    fill = nn.astype(str).mode().iloc[0]
                else:
                    fill = step.get("value")
                    if not isinstance(fill, str) or not fill.strip():
                        raise CleaningError("a replacement value is required")
                df[c] = df[c].astype(object)
                df.loc[mask, c] = fill

        elif op == "drop_missing_rows":
            cols = [_need(df, c) for c in step.get("columns") or []]
            if not cols:
                raise CleaningError("choose at least one column")
            mask = pd.concat([clean(df[c]).isna() for c in cols], axis=1).any(axis=1)
            entry.update(columns=cols, rows=int(mask.sum()))
            df = df[~mask]

        elif op == "remove_outliers":
            c = _need(df, step.get("column"))
            nums = to_numeric(clean(df[c]))
            if nums.notna().sum() == 0:
                raise CleaningError(f"{c} has no numbers")
            q1, q3 = nums.quantile(0.25), nums.quantile(0.75)
            iqr = q3 - q1
            bad = (nums < q1 - 1.5 * iqr) | (nums > q3 + 1.5 * iqr)  # missing values are not outliers
            entry["rows"] = int(bad.sum())
            df = df[~bad]

        elif op == "text_case":
            c = _need(df, step.get("column"))
            case = step.get("case")
            if case not in CASES:
                raise CleaningError("invalid case")
            df[c], entry["cells"] = _map_text(df[c].astype(object), getattr(str, case))
            entry["case"] = case
        log.append(entry)
    return df.reset_index(drop=True), log
