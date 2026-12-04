from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.database import get_db
from app.db.models import Dataset, Project, User, WorkspaceMember

_bearer = HTTPBearer(auto_error=False)


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)) -> User:
    uid = decode_token(cred.credentials) if cred else None
    user = db.get(User, uid) if uid else None
    if user is None:
        raise HTTPException(401, "not authenticated")
    return user


def _my_workspaces(user: User):
    return select(WorkspaceMember.workspace_id).where(WorkspaceMember.user_id == user.id)


def get_project(db: Session, user: User, project_id: str) -> Project:
    """Returns 404 (not 403) for other people's projects so their existence is not revealed."""
    p = db.scalar(select(Project).where(Project.id == project_id, Project.workspace_id.in_(_my_workspaces(user))))
    if p is None:
        raise HTTPException(404, "not found")
    return p


def get_dataset(db: Session, user: User, dataset_id: str) -> Dataset:
    d = db.scalar(select(Dataset).join(Project, Dataset.project_id == Project.id)
                  .where(Dataset.id == dataset_id, Project.workspace_id.in_(_my_workspaces(user))))
    if d is None:
        raise HTTPException(404, "not found")
    return d
