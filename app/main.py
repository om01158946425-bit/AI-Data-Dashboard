import os
import uuid

import time
from collections import defaultdict

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import analyzer, models
from .auth import create_access_token, get_current_user, hash_password, verify_password
from .config import settings
from .database import Base, engine, get_db
from .templates_def import TEMPLATES

Base.metadata.create_all(bind=engine)
os.makedirs(settings.upload_dir, exist_ok=True)

app = FastAPI(title="Dashboard Builder API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

ALLOWED = {".csv", ".xlsx", ".xls"}
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


class Credentials(BaseModel):
    email: EmailStr
    # bcrypt only uses the first 72 bytes, so cap the length
    password: str = Field(min_length=8, max_length=72)


class DashboardIn(BaseModel):
    dataset_id: str
    template: str
    options: dict[str, str] | None = None


def token_response(user: models.User) -> dict:
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email},
    }


@app.get("/health")
def health():
    return {"ok": True}


# ---------- auth ----------
@app.post("/auth/register", status_code=201)
def register(body: Credentials, db: Session = Depends(get_db)):
    email = body.email.lower()
    user = models.User(email=email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return token_response(user)


# Simple in-memory brute-force protection: 5 wrong passwords per email+IP in 5 minutes.
_FAILS: dict[str, list[float]] = defaultdict(list)
_WINDOW, _MAX_FAILS = 300, 5


@app.post("/auth/login")
def login(body: Credentials, request: Request, db: Session = Depends(get_db)):
    key = f"{request.client.host if request.client else '?'}|{body.email.lower()}"
    now = time.time()
    _FAILS[key] = [t for t in _FAILS[key] if now - t < _WINDOW]
    if len(_FAILS[key]) >= _MAX_FAILS:
        raise HTTPException(429, "Too many attempts, try again later")
    user = db.scalar(select(models.User).where(models.User.email == body.email.lower()))
    if not verify_password(body.password, user.password_hash if user else None) or user is None:
        _FAILS[key].append(now)
        raise HTTPException(401, "Wrong email or password")
    _FAILS.pop(key, None)
    return token_response(user)


@app.get("/auth/me")
def me(user: models.User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email}


# ---------- public ----------
@app.get("/templates")
def list_templates():
    return [{"id": k, **v} for k, v in TEMPLATES.items()]


# ---------- datasets (per user) ----------
@app.post("/datasets")
async def upload_dataset(
    file: UploadFile = File(...),
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED:
        raise HTTPException(400, "Only CSV or Excel files are allowed")
    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "File too large")
    path = os.path.join(settings.upload_dir, f"{uuid.uuid4().hex}{ext}")
    with open(path, "wb") as f:
        f.write(data)
    try:
        df = analyzer.read_table(path)
    except Exception:
        os.remove(path)
        raise HTTPException(400, "Could not read the file")
    ds = models.Dataset(
        user_id=user.id, filename=file.filename, stored_path=path,
        row_count=len(df), columns=analyzer.profile(df),
    )
    db.add(ds)
    db.commit()
    return {"id": ds.id, "filename": ds.filename, "rows": ds.row_count, "columns": ds.columns}


@app.get("/datasets")
def list_datasets(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(models.Dataset).where(models.Dataset.user_id == user.id).order_by(models.Dataset.created_at.desc())
    )
    return [{"id": d.id, "filename": d.filename, "rows": d.row_count, "created_at": d.created_at} for d in rows]


# ---------- dashboards (per user) ----------
@app.post("/dashboards")
def create_dashboard(
    body: DashboardIn,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = db.get(models.Dataset, body.dataset_id)
    if not ds or ds.user_id != user.id:
        raise HTTPException(404, "Dataset not found")
    try:
        df = analyzer.read_table(ds.stored_path)
        widgets = analyzer.build_widgets(df, ds.columns, body.template, body.options)
    except ValueError as e:
        raise HTTPException(400, str(e))
    dash = models.Dashboard(user_id=user.id, dataset_id=ds.id, template=body.template, config={"widgets": widgets, "options": body.options or {}})
    db.add(dash)
    db.commit()
    return {"id": dash.id, "template": dash.template, **dash.config}


@app.get("/dashboards")
def list_dashboards(user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(models.Dashboard).where(models.Dashboard.user_id == user.id).order_by(models.Dashboard.created_at.desc())
    )
    return [{"id": d.id, "template": d.template, "dataset_id": d.dataset_id, "created_at": d.created_at} for d in rows]


@app.get("/dashboards/{dashboard_id}")
def get_dashboard(
    dashboard_id: str,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dash = db.get(models.Dashboard, dashboard_id)
    if not dash or dash.user_id != user.id:
        raise HTTPException(404, "Dashboard not found")
    return {"id": dash.id, "template": dash.template, **dash.config}


@app.delete("/dashboards/{dashboard_id}", status_code=204)
def delete_dashboard(
    dashboard_id: str,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dash = db.get(models.Dashboard, dashboard_id)
    if not dash or dash.user_id != user.id:
        raise HTTPException(404, "Dashboard not found")
    db.delete(dash)
    db.commit()
    return Response(status_code=204)
