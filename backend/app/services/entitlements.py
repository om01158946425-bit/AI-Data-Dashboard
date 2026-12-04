from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.deps import _my_workspaces
from app.core.config import DEFAULT_PLAN
from app.core.plans import Plan, get_plan
from app.db.models import Dataset, Project, Subscription, User


def plan_of(db: Session, user: User) -> Plan:
    sub = db.get(Subscription, user.id)
    return get_plan(sub.plan if sub else DEFAULT_PLAN)


def usage(db: Session, user: User) -> dict:
    mine = _my_workspaces(user)
    projects = db.scalar(select(func.count(Project.id)).where(Project.workspace_id.in_(mine))) or 0
    datasets = db.scalar(select(func.count(Dataset.id)).join(Project, Dataset.project_id == Project.id)
                         .where(Project.workspace_id.in_(mine))) or 0
    return {"projects": projects, "datasets": datasets}


def _deny(what: str):
    raise HTTPException(402, f"plan:{what}")  # 402 = this is not included in the user's plan


def require_feature(db: Session, user: User, feature: str) -> None:
    if feature not in plan_of(db, user).features:
        _deny(feature)


def check_project_quota(db: Session, user: User) -> None:
    p = plan_of(db, user)
    if p.max_projects is not None and usage(db, user)["projects"] >= p.max_projects:
        _deny("projects")


def check_upload(db: Session, user: User, size_bytes: int) -> None:
    p = plan_of(db, user)
    if size_bytes > p.max_upload_mb * 1024 * 1024:
        _deny("upload_size")
    if p.max_datasets is not None and usage(db, user)["datasets"] >= p.max_datasets:
        _deny("datasets")
