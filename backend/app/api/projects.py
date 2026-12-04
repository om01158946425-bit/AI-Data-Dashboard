import os
import re

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.limits import UPLOAD
from app.auth.deps import current_user, get_dataset, get_project
from app.core.config import MAX_UPLOAD_MB
from app.core.plans import ALL_THEMES
from app.db.database import get_db
from app.db.models import CleanedResult, DashboardConfig, Dataset, Project, User, WorkspaceMember
from app.services.analysis import analyze_bytes
from app.services.entitlements import check_project_quota, check_upload, plan_of, require_feature
from app.storage.local import delete_original, save_original

router = APIRouter(prefix="/api", tags=["projects"])
THEMES = ALL_THEMES
CHART_TYPES = {"bar", "line", "area", "donut"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
EMPTY_CONFIG = {"hidden": [], "chartTypes": {}, "colors": {}}


class ProjectIn(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = v.strip()
        if not 1 <= len(v) <= 200:
            raise ValueError("name must be 1 to 200 characters")
        return v


class ThemeIn(BaseModel):
    theme: str

    @field_validator("theme")
    @classmethod
    def _theme(cls, v: str) -> str:
        if v not in THEMES:
            raise ValueError("unknown theme")
        return v


class ColorsIn(BaseModel):
    primary: str | None = None
    accent: str | None = None

    @field_validator("primary", "accent")
    @classmethod
    def _hex(cls, v: str | None) -> str | None:
        if v is not None and not _HEX.match(v):
            raise ValueError("colour must look like #1F5BFF")
        return v


class ConfigIn(BaseModel):
    hidden: list[str] = Field(default_factory=list, max_length=500)
    chartTypes: dict[str, str] = Field(default_factory=dict, max_length=500)
    colors: ColorsIn = Field(default_factory=ColorsIn)

    @field_validator("hidden")
    @classmethod
    def _hidden(cls, v: list[str]) -> list[str]:
        if any(len(x) > 300 for x in v):
            raise ValueError("id too long")
        return v

    @field_validator("chartTypes")
    @classmethod
    def _types(cls, v: dict[str, str]) -> dict[str, str]:
        if any(len(k) > 300 or t not in CHART_TYPES for k, t in v.items()):
            raise ValueError("invalid chart type")
        return v


def _safe_name(name: str) -> str:
    base = os.path.basename((name or "").replace("\\", "/"))
    return re.sub(r"[\x00-\x1f]", "", base)[:255] or "file"


def _dataset_out(d: Dataset, db: Session) -> dict:
    cfg = db.get(DashboardConfig, d.id)
    cl = db.get(CleanedResult, d.id)
    src = cl or d  # the cleaned analysis replaces the original one only while a recipe is active
    return {"config": cfg.config if cfg else EMPTY_CONFIG, "id": d.id, "filename": d.filename, "theme": d.theme,
            "ingest": d.ingest, "profile": src.profile, "raw_profile": d.profile, "widgets": src.widgets,
            "column_dashboards": src.column_dashboards,
            "cleaning": {"recipe": cl.recipe, "log": cl.log, "rows_before": cl.rows_before, "rows_after": cl.rows_after} if cl else None}


@router.get("/projects")
def list_projects(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    mine = select(WorkspaceMember.workspace_id).where(WorkspaceMember.user_id == user.id)
    rows = db.scalars(select(Project).where(Project.workspace_id.in_(mine)).order_by(Project.created_at.desc())).all()
    return [{"id": p.id, "name": p.name, "created_at": p.created_at.isoformat()} for p in rows]


@router.post("/projects", status_code=201)
def create_project(body: ProjectIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    check_project_quota(db, user)
    ws_id = db.scalar(select(WorkspaceMember.workspace_id).where(WorkspaceMember.user_id == user.id))
    if ws_id is None:
        raise HTTPException(400, "no workspace")
    p = Project(workspace_id=ws_id, name=body.name)
    db.add(p)
    db.commit()
    return {"id": p.id, "name": p.name}


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> None:
    p = get_project(db, user, project_id)
    for d in db.scalars(select(Dataset).where(Dataset.project_id == p.id)).all():
        delete_original(d.stored_path)
        db.delete(d)
    db.delete(p)
    db.commit()


@router.post("/projects/{project_id}/datasets", status_code=201, dependencies=[Depends(UPLOAD)])
def upload_dataset(project_id: str, file: UploadFile = File(...), sheet: str | None = Form(None),
                   db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    project = get_project(db, user, project_id)
    limit = MAX_UPLOAD_MB * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"file is larger than {MAX_UPLOAD_MB} MB")
    check_upload(db, user, len(data))
    name = _safe_name(file.filename or "")
    result = analyze_bytes(name, data, sheet)
    path = save_original(project.workspace_id, data, name.lower().rsplit(".", 1)[-1])
    ds = Dataset(project_id=project.id, filename=name, stored_path=path, **result)
    db.add(ds)
    db.commit()
    return _dataset_out(ds, db)


@router.get("/projects/{project_id}/datasets")
def list_datasets(project_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    p = get_project(db, user, project_id)
    rows = db.scalars(select(Dataset).where(Dataset.project_id == p.id).order_by(Dataset.created_at.desc())).all()
    return [{"id": d.id, "filename": d.filename, "theme": d.theme, "rows": d.ingest["valid_rows"],
             "created_at": d.created_at.isoformat()} for d in rows]


@router.get("/datasets")
def list_all_datasets(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    """Every dataset the user can see, newest first, with its project name (for the dashboard home and reports pages)."""
    mine = select(WorkspaceMember.workspace_id).where(WorkspaceMember.user_id == user.id)
    rows = db.execute(select(Dataset, Project.name).join(Project, Dataset.project_id == Project.id)
                      .where(Project.workspace_id.in_(mine)).order_by(Dataset.created_at.desc())).all()
    cleaned = set(db.scalars(select(CleanedResult.dataset_id).where(CleanedResult.dataset_id.in_([d.id for d, _ in rows])))) if rows else set()
    return [{"id": d.id, "filename": d.filename, "project_id": d.project_id, "project_name": name, "rows": d.ingest["valid_rows"],
             "theme": d.theme, "cleaned": d.id in cleaned, "created_at": d.created_at.isoformat()} for d, name in rows]


@router.get("/datasets/{dataset_id}")
def read_dataset(dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    return _dataset_out(get_dataset(db, user, dataset_id), db)


@router.put("/datasets/{dataset_id}/theme")
def set_theme(dataset_id: str, body: ThemeIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    if body.theme not in plan_of(db, user).themes:
        raise HTTPException(402, "plan:all_themes")
    d.theme = body.theme
    db.commit()
    return {"id": d.id, "theme": d.theme}


@router.put("/datasets/{dataset_id}/config")
def set_config(dataset_id: str, body: ConfigIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    if any(body.colors.model_dump().values()):
        require_feature(db, user, "custom_colors")
    data = body.model_dump()
    cfg = db.get(DashboardConfig, d.id)
    if cfg:
        cfg.config = data
    else:
        db.add(DashboardConfig(dataset_id=d.id, config=data))
    db.commit()
    return data
