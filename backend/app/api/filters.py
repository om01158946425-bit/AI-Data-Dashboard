from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.analytics.filters import apply_filters
from app.analytics.rows import query_rows
from app.analytics.profile import profile_dataframe
from app.api.limits import FILTER
from app.auth.deps import current_user, get_dataset
from app.dashboard.generator import generate_column_dashboards, generate_dashboard
from app.db.database import get_db
from app.db.models import User
from app.services.dataset_io import load_active

import json

router = APIRouter(prefix="/api", tags=["filters"])


class FilterIn(BaseModel):
    column: str = Field(max_length=300)
    values: list[str] | None = Field(default=None, max_length=500)
    min: float | None = None
    max: float | None = None
    date_from: str | None = Field(default=None, max_length=40)
    date_to: str | None = Field(default=None, max_length=40)


class FiltersIn(BaseModel):
    filters: list[FilterIn] = Field(default_factory=list, max_length=20)


@router.post("/datasets/{dataset_id}/dashboard", dependencies=[Depends(FILTER)])
def filtered_dashboard(dataset_id: str, body: FiltersIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    df, active = load_active(d, db)
    types = {c["name"]: c["type"] for c in active["columns"]}
    if any(f.column not in types for f in body.filters):
        raise HTTPException(422, "unknown column")
    try:
        sub = apply_filters(df, types, [f.model_dump() for f in body.filters])
    except (ValueError, TypeError):
        raise HTTPException(422, "invalid filter value")
    out = {"total_rows": int(len(df)), "filtered_rows": int(len(sub)), "widgets": [], "column_dashboards": [],
           "profile": {"rows": int(len(sub)), "duplicates": 0, "missing_cells": 0}}
    if len(sub):
        prof = profile_dataframe(sub, types)
        out.update(profile=prof, widgets=generate_dashboard(sub, prof), column_dashboards=generate_column_dashboards(sub, prof))
    return json.loads(json.dumps(out, default=str))


class RowsIn(BaseModel):
    filters: list[FilterIn] = Field(default_factory=list, max_length=20)
    search: str | None = Field(default=None, max_length=200)
    sort_by: str | None = Field(default=None, max_length=300)
    desc: bool = False
    page: int = Field(default=1, ge=1, le=100000)
    page_size: int = Field(default=25, ge=1, le=100)


@router.post("/datasets/{dataset_id}/rows", dependencies=[Depends(FILTER)])
def rows(dataset_id: str, body: RowsIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    df, active = load_active(d, db)
    types = {c["name"]: c["type"] for c in active["columns"]}
    if any(f.column not in types for f in body.filters) or (body.sort_by and body.sort_by not in types):
        raise HTTPException(422, "unknown column")
    try:
        out = query_rows(df, types, [f.model_dump() for f in body.filters], body.search, body.sort_by, body.desc, body.page, body.page_size)
    except (ValueError, TypeError):
        raise HTTPException(422, "invalid filter value")
    return json.loads(json.dumps(out, default=str))
