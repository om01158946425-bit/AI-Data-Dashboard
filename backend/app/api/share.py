import hashlib
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.projects import _dataset_out
from app.api.limits import SHARE
from app.auth.deps import _my_workspaces, current_user, get_dataset
from app.db.database import get_db
from app.db.models import Dataset, Project, SharedLink, User
from app.services.dataset_io import load_active
from app.services.entitlements import require_feature
from app.services.export import build_excel
from app.services.report import build_report

router = APIRouter(prefix="/api", tags=["share"])
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ShareIn(BaseModel):
    expires_days: int | None = Field(default=None, ge=1, le=365)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _aware(dt: datetime | None) -> datetime | None:
    return dt.replace(tzinfo=timezone.utc) if dt is not None and dt.tzinfo is None else dt  # SQLite drops tzinfo


def _item(s: SharedLink) -> dict:
    exp = _aware(s.expires_at)
    return {"id": s.id, "created_at": _aware(s.created_at).isoformat(), "expires_at": exp.isoformat() if exp else None,
            "revoked": s.revoked_at is not None}


@router.post("/datasets/{dataset_id}/share", status_code=201, dependencies=[Depends(SHARE)])
def create_share(dataset_id: str, body: ShareIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    d = get_dataset(db, user, dataset_id)
    require_feature(db, user, "share")
    token = secrets.token_urlsafe(32)
    exp = datetime.now(timezone.utc) + timedelta(days=body.expires_days) if body.expires_days else None
    s = SharedLink(dataset_id=d.id, token_hash=_hash(token), created_by=user.id, expires_at=exp)
    db.add(s)
    db.commit()
    return {**_item(s), "token": token}  # the raw token is returned once and never stored


@router.get("/datasets/{dataset_id}/shares")
def list_shares(dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    d = get_dataset(db, user, dataset_id)
    rows = db.scalars(select(SharedLink).where(SharedLink.dataset_id == d.id).order_by(SharedLink.created_at.desc())).all()
    return [_item(s) for s in rows]


@router.get("/shares")
def all_shares(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[dict]:
    rows = db.execute(select(SharedLink, Dataset.filename).join(Dataset, SharedLink.dataset_id == Dataset.id)
                      .join(Project, Dataset.project_id == Project.id)
                      .where(Project.workspace_id.in_(_my_workspaces(user)), SharedLink.revoked_at.is_(None))
                      .order_by(SharedLink.created_at.desc())).all()
    now = datetime.now(timezone.utc)
    return [{**_item(s), "dataset_id": s.dataset_id, "filename": name,
             "expired": bool(s.expires_at and _aware(s.expires_at) < now)} for s, name in rows]


@router.delete("/shares/{share_id}", status_code=204)
def revoke_share(share_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> None:
    s = db.scalar(select(SharedLink).join(Dataset, SharedLink.dataset_id == Dataset.id).join(Project, Dataset.project_id == Project.id)
                  .where(SharedLink.id == share_id, Project.workspace_id.in_(_my_workspaces(user))))
    if s is None:
        raise HTTPException(404, "not found")
    s.revoked_at = datetime.now(timezone.utc)
    db.commit()


@router.get("/public/{token}")
def public_dashboard(token: str, db: Session = Depends(get_db)) -> dict:
    """No login. Same 404 for unknown, revoked and expired links. Never exposes the original file."""
    s = db.scalar(select(SharedLink).where(SharedLink.token_hash == _hash(token)))
    exp = _aware(s.expires_at) if s else None
    if s is None or s.revoked_at is not None or (exp is not None and exp < datetime.now(timezone.utc)):
        raise HTTPException(404, "not found")
    d = db.get(Dataset, s.dataset_id)
    out = _dataset_out(d, db)
    out.pop("id", None)
    return out


@router.get("/datasets/{dataset_id}/export.xlsx")
def export_xlsx(dataset_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> Response:
    d = get_dataset(db, user, dataset_id)
    require_feature(db, user, "export")
    df, active = load_active(d, db)
    name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.splitext(d.filename)[0]) or "dashboard"
    return Response(build_excel(df, d.ingest, active), media_type=XLSX,
                    headers={"Content-Disposition": f'attachment; filename="{name}-export.xlsx"'})


@router.get("/datasets/{dataset_id}/report")
def report(dataset_id: str, lang: str = "en", db: Session = Depends(get_db), user: User = Depends(current_user)) -> Response:
    d = get_dataset(db, user, dataset_id)
    require_feature(db, user, "export")
    out = _dataset_out(d, db)
    html = build_report(d.filename, d.ingest, out["profile"], out["widgets"], "ar" if lang == "ar" else "en", out["cleaning"])
    name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.splitext(d.filename)[0]) or "dashboard"
    # attachment + restrictive CSP: even if opened inline, no script can run
    return Response(html, media_type="text/html; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}-report.html"',
                             "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
