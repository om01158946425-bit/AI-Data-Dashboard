"""Row filters applied to the full dataset before profiling. Rows with no value in a filtered column are excluded."""
from __future__ import annotations

import pandas as pd

from app.analytics.profile import coerce

DAY = pd.Timedelta(days=1) - pd.Timedelta(1, "ns")


def apply_filters(df: pd.DataFrame, types: dict[str, str], filters: list[dict]) -> pd.DataFrame:
    if not filters:
        return df
    typed = coerce(df, types)
    mask = pd.Series(True, index=df.index)
    for f in filters:
        col, t = f["column"], types.get(f["column"])
        if t == "numeric":
            if f.get("min") is not None:
                mask &= typed[col] >= f["min"]
            if f.get("max") is not None:
                mask &= typed[col] <= f["max"]
        elif t in ("date", "datetime"):
            if f.get("date_from"):
                mask &= typed[col] >= pd.to_datetime(f["date_from"])
            if f.get("date_to"):
                mask &= typed[col] <= pd.to_datetime(f["date_to"]) + DAY
        elif f.get("values") is not None:
            mask &= typed[col].astype("object").map(lambda v: None if v is None or pd.isna(v) else str(v)).isin(set(f["values"]))
    return df[mask].reset_index(drop=True)
