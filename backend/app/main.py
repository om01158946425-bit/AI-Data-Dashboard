from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile

from app.api import auth, billing, cleaning, filters, projects, share
from app.api.limits import ANALYZE
from app.core.config import MAX_UPLOAD_MB
from app.db.database import engine
from app.db.models import Base
from app.services.analysis import analyze_bytes


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # development convenience; Alembic migrations replace this before production
    yield


app = FastAPI(title="DataVision API", version="0.3.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(share.router)
app.include_router(filters.router)
app.include_router(cleaning.router)
app.include_router(billing.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/analyze", dependencies=[Depends(ANALYZE)])
def analyze(file: UploadFile = File(...), sheet: str | None = Form(None)) -> dict:
    """Try-it analysis without an account. Nothing is stored. Rate limiting is still to be added."""
    limit = MAX_UPLOAD_MB * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"file is larger than {MAX_UPLOAD_MB} MB")
    return analyze_bytes(file.filename or "", data, sheet)
