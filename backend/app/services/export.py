"""Excel export of the processed data, the quality report and the column profile."""
from __future__ import annotations

import io
import re

import pandas as pd
from openpyxl import Workbook

_NUMERIC_LIKE = re.compile(r"^[+-]?[\d.,]+$")


def _cell(v):
    if v is None:
        return None
    if isinstance(v, str):
        if v and (v[0] in "=@" or (v[0] in "+-" and not _NUMERIC_LIKE.match(v))):
            return "'" + v  # never let uploaded text become a formula
        return v
    if pd.isna(v):
        return None
    if getattr(v, "tzinfo", None) is not None:
        v = v.replace(tzinfo=None)
    if hasattr(v, "item") and not isinstance(v, (pd.Timestamp, bytes)):
        return v.item()
    return v


def build_excel(df: pd.DataFrame, ingest: dict, profile: dict) -> bytes:
    wb = Workbook(write_only=True)

    ws = wb.create_sheet("Data")
    ws.append([_cell(str(c)) for c in df.columns])
    for row in df.itertuples(index=False, name=None):  # every valid row, no cap
        ws.append([_cell(v) for v in row])

    q = wb.create_sheet("Quality")
    q.append(["Metric", "Value"])
    for label, value in (("Rows in file", ingest["source_rows"]), ("Rows used", ingest["valid_rows"]),
                         ("Rows rejected", ingest["rejected_rows"]), ("Duplicate rows", profile["duplicates"]),
                         ("Missing cells", profile["missing_cells"]), ("Encoding", ingest.get("encoding")),
                         ("Delimiter", ingest.get("delimiter")), ("Sheet", ingest.get("sheet"))):
        q.append([label, value])
    q.append([])
    q.append(["Rejected line", "Reason"])
    for s in ingest.get("rejected_samples", []):
        q.append([s["line"], s["reason"]])

    c = wb.create_sheet("Columns")
    keys = ["type", "count", "missing", "missing_pct", "unique", "sum", "mean", "median", "min", "max", "std"]
    c.append(["column"] + keys)
    for col in profile["columns"]:
        c.append([_cell(col["name"])] + [col.get(k) for k in keys])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
