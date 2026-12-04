"""Reads CSV / Excel bytes into a DataFrame without silently dropping rows.

Invariant: valid_rows + rejected_rows == source_rows (every data record after the header is accounted for).
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field

import pandas as pd

ENCODINGS = ("utf-8-sig", "utf-8", "cp1256", "cp1252")
DELIMITERS = (",", ";", "\t", "|")
MAX_SAMPLES = 100  # reasons are stored for the first N rejected rows only; counts are always exact


@dataclass
class IngestResult:
    df: pd.DataFrame
    source_rows: int
    valid_rows: int
    rejected_rows: int
    rejected_samples: list[dict] = field(default_factory=list)
    encoding: str | None = None
    delimiter: str | None = None
    sheet: str | None = None
    sheets: list[str] = field(default_factory=list)


def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "")


def _blank_row(rec) -> bool:
    return all(_blank(v) for v in rec)


def _clean_headers(raw) -> tuple[list[str], set[str]]:
    names, auto, seen = [], set(), {}
    for i, h in enumerate(raw):
        name = "" if h is None else str(h).strip()
        if not name:
            name = f"column_{i + 1}"
            auto.add(name)
        if name in seen:
            seen[name] += 1
            name = f"{name}_{seen[name]}"
        else:
            seen[name] = 1
        names.append(name)
    return names, auto


def _ingest_records(records) -> tuple[pd.DataFrame, int, int, list[dict]]:
    header, auto, rows, rejected, samples, source = None, set(), [], 0, [], 0

    def reject(line, reason):
        nonlocal rejected
        rejected += 1
        if len(samples) < MAX_SAMPLES:
            samples.append({"line": line, "reason": reason})

    for line, rec in records:
        rec = list(rec)
        if header is None:
            if _blank_row(rec):
                continue
            header, auto = _clean_headers(rec)
            continue
        source += 1
        if _blank_row(rec):
            reject(line, "empty_row")
            continue
        if len(rec) > len(header):
            if not _blank_row(rec[len(header):]):
                reject(line, "too_many_fields")
                continue
            rec = rec[: len(header)]
        elif len(rec) < len(header):
            rec += [None] * (len(header) - len(rec))
        rows.append(rec)

    if header is None:
        return pd.DataFrame(), 0, 0, []
    df = pd.DataFrame(rows, columns=header)
    # drop auto-named columns that hold no data at all (trailing empty columns)
    empty_auto = [c for c in auto if df[c].map(_blank).all()]
    df = df.drop(columns=empty_auto)
    return df, source, rejected, samples


def _decode(data: bytes) -> tuple[str, str]:
    for enc in ENCODINGS:
        try:
            return data.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1"), "latin-1"


def read_csv_bytes(data: bytes) -> IngestResult:
    text, enc = _decode(data)
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    delim = max(DELIMITERS, key=first.count) if first else ","
    if first.count(delim) == 0:
        delim = ","
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delim)
    records = ((reader.line_num, rec) for rec in reader)
    df, source, rejected, samples = _ingest_records(records)
    return IngestResult(df, source, source - rejected, rejected, samples, encoding=enc, delimiter=delim)


def read_excel_bytes(data: bytes, sheet: str | None = None) -> IngestResult:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        names = list(wb.sheetnames)
        name = sheet if sheet is not None else names[0]
        if name not in names:
            raise ValueError(f"sheet not found: {name}")
        ws = wb[name]
        records = ((i, row) for i, row in enumerate(ws.iter_rows(values_only=True), start=1))
        df, source, rejected, samples = _ingest_records(records)
    finally:
        wb.close()
    return IngestResult(df, source, source - rejected, rejected, samples, sheet=name, sheets=names)


def read_file(filename: str, data: bytes, sheet: str | None = None) -> IngestResult:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "csv":
        return read_csv_bytes(data)
    if ext == "xlsx":
        return read_excel_bytes(data, sheet)
    raise ValueError("unsupported file type: only .csv and .xlsx are supported")
