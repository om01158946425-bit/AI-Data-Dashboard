from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.analytics.cleaning import CleaningError, clean_dataframe
from app.analytics.profile import profile_dataframe
from app.api.limits import FILTER
from app.api.projects import _dataset_out
from app.auth.deps import current_user, get_dataset
from app.db.database import get_db
from app.db.models import CleanedResult, User
from app.services.analysis import analyze_df
from app.services.dataset_io import load_dataframe

router = APIRouter(prefix="/api", tags=["cleaning"], dependencies=[Depends(FILTER)])


class Step(BaseModel):
    op: Literal["trim", "remove_duplicates", "fill_missing", "drop_missing_rows", "remove_outliers", "text_case"]
    column: str | None = Field(default=None, max_length=300)
    columns: list[str] | None = Field(default=None, max_length=200)
    strategy: Literal["mean", "median", "zero", "mode", "value"] | None = None
    value: str | None = Field(default=None, max_length=200)
    case: Literal["lower", "upper", "title"] | None = None


class RecipeIn(BaseModel):
    recipe: list[Step] = Field(default_factory=list, max_length=60)


def _run(d, body: RecipeIn):
    steps = [s.model_dump(exclude_none=True) for s in body.recipe]
    raw = load_dataframe(d)
    try:
        df, log = clean_dataframe(raw, steps)
    except CleaningError as e:
        raise HTTPException(422, str(e))
    if df.empty:
        raise HTTPException(422, "cleaning would remove every row")
    return raw, df, steps, log


@router.post("/datasets/{dataset_id}/clean/preview")
def preview(dataset_id: str, body: RecipeIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    raw, df, _, log = _run(d, body)
    p = profile_dataframe(df)
    return {"rows_before": int(len(raw)), "rows_after": int(len(df)), "log": log,
            "duplicates": p["duplicates"], "missing_cells": p["missing_cells"]}


@router.put("/datasets/{dataset_id}/clean")
def apply(dataset_id: str, body: RecipeIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    if not body.recipe:  # an empty recipe means "no cleaning"
        return revert(dataset_id, db, user)
    raw, df, steps, log = _run(d, body)
    result = analyze_df(df)
    row = db.get(CleanedResult, d.id)
    fields = dict(recipe=steps, log=log, rows_before=int(len(raw)), rows_after=int(len(df)), **result)
    if row:
        for k, v in fields.items():
            setattr(row, k, v)
    else:
        db.add(CleanedResult(dataset_id=d.id, **fields))
    db.commit()
    return _dataset_out(d, db)


@router.delete("/datasets/{dataset_id}/clean")
def revert(dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    row = db.get(CleanedResult, d.id)
    if row:
        db.delete(row)
        db.commit()
    return _dataset_out(d, db)
