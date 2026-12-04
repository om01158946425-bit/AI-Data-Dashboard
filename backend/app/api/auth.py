import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.limits import LOGIN, REGISTER
from app.auth.deps import current_user
from app.core.security import create_token, hash_password, verify_password
from app.db.database import get_db
from app.db.models import User, Workspace, WorkspaceMember

router = APIRouter(prefix="/api/auth", tags=["auth"])
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_DUMMY_HASH = hash_password("dummy-password")  # makes unknown-email logins take as long as real ones


class Credentials(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if len(v) > 320 or not _EMAIL.match(v):
            raise ValueError("invalid email")
        return v


class RegisterIn(Credentials):
    @field_validator("password")
    @classmethod
    def _pw(cls, v: str) -> str:
        if not 8 <= len(v) <= 128:
            raise ValueError("password must be 8 to 128 characters")
        return v


@router.post("/register", status_code=201, dependencies=[Depends(REGISTER)])
def register(body: RegisterIn, db: Session = Depends(get_db)) -> dict:
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(409, "email already registered")
    user = User(email=body.email, password_hash=hash_password(body.password))
    try:
        db.add(user)
        db.flush()
        ws = Workspace(name="Personal", owner_id=user.id)
        db.add(ws)
        db.flush()
        db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "email already registered")
    return {"token": create_token(user.id), "user": {"id": user.id, "email": user.email}}


@router.post("/login", dependencies=[Depends(LOGIN)])
def login(body: Credentials, db: Session = Depends(get_db)) -> dict:
    user = db.scalar(select(User).where(User.email == body.email))
    ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok:
        raise HTTPException(401, "invalid email or password")
    return {"token": create_token(user.id), "user": {"id": user.id, "email": user.email}}


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    return {"id": user.id, "email": user.email}
