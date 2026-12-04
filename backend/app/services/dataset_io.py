import pandas as pd
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.analytics.cleaning import clean_dataframe
from app.db.models import CleanedResult, Dataset
from app.ingestion.reader import read_file


def load_dataframe(d: Dataset) -> pd.DataFrame:
    """Re-reads the preserved original file (same sheet as the saved analysis)."""
    try:
        with open(d.stored_path, "rb") as f:
            data = f.read()
    except OSError:
        raise HTTPException(410, "the original file is no longer available")
    return read_file("x." + d.stored_path.rsplit(".", 1)[-1], data, d.ingest.get("sheet")).df


def load_active(d: Dataset, db: Session) -> tuple[pd.DataFrame, dict]:
    """The data the dashboard currently describes: cleaned if a cleaning recipe is active, otherwise the original."""
    df = load_dataframe(d)
    c = db.get(CleanedResult, d.id)
    if c:
        return clean_dataframe(df, c.recipe)[0], c.profile
    return df, d.profile
