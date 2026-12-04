"""Server-side data explorer: filter, search, sort and paginate the full active dataset."""
from __future__ import annotations

import pandas as pd

from app.analytics.filters import apply_filters
from app.analytics.profile import coerce


def query_rows(df: pd.DataFrame, types: dict[str, str], filters: list[dict], search: str | None = None,
               sort_by: str | None = None, desc: bool = False, page: int = 1, page_size: int = 25) -> dict:
    sub = apply_filters(df, types, filters)
    needle = (search or "").strip().lower()
    if needle:
        text = sub.astype(object).where(sub.notna(), "").astype(str)  # missing cells never match a search
        sub = sub[text.apply(lambda c: c.str.lower().str.contains(needle, regex=False)).any(axis=1)]
    if sort_by:
        if sort_by not in sub.columns:
            raise ValueError("unknown sort column")
        key = coerce(sub[[sort_by]], types)[sort_by]  # numbers sort as numbers, dates as dates
        sub = sub.loc[key.sort_values(ascending=not desc, na_position="last", kind="stable").index]
    total = len(sub)
    start = (page - 1) * page_size
    chunk = sub.iloc[start:start + page_size]
    rows = chunk.astype(object).where(chunk.notna(), None).values.tolist()
    return {"total": int(total), "page": page, "page_size": page_size, "columns": [str(c) for c in sub.columns], "rows": rows}
