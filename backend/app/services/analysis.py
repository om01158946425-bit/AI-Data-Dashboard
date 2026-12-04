import json

from fastapi import HTTPException

from app.analytics.profile import profile_dataframe
from app.dashboard.generator import generate_column_dashboards, generate_dashboard
from app.ingestion.reader import read_file


def analyze_bytes(filename: str, data: bytes, sheet: str | None = None) -> dict:
    try:
        res = read_file(filename, data, sheet)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception:
        raise HTTPException(422, "the file could not be read")
    out = {"ingest": {"source_rows": res.source_rows, "valid_rows": res.valid_rows, "rejected_rows": res.rejected_rows,
                   "rejected_samples": res.rejected_samples, "encoding": res.encoding, "delimiter": res.delimiter,
                   "sheet": res.sheet, "sheets": res.sheets}}
    out.update(analyze_df(res.df))
    return out


def analyze_df(df) -> dict:
    """Profile + overview + per-column dashboards for a DataFrame, as plain JSON types."""
    prof = profile_dataframe(df)
    out = {"profile": prof, "widgets": generate_dashboard(df, prof), "column_dashboards": generate_column_dashboards(df, prof)}
    return json.loads(json.dumps(out, default=str))  # dates and numpy values become text/numbers
