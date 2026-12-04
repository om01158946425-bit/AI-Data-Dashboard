from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import current_user
from app.core.config import ADMIN_EMAILS
from app.core.plans import PLANS, public_view
from app.db.database import get_db
from app.db.models import Subscription, User
from app.services.entitlements import plan_of, usage

router = APIRouter(prefix="/api", tags=["plans"])


class PlanIn(BaseModel):
    email: str
    plan: str


@router.get("/plans")
def plans() -> list[dict]:
    return [public_view(p) for p in PLANS.values()]


@router.get("/me/plan")
def my_plan(db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    return {"plan": public_view(plan_of(db, user)), "usage": usage(db, user)}


@router.put("/admin/plan")
def set_plan(body: PlanIn, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    if user.email.lower() not in ADMIN_EMAILS:
        raise HTTPException(404, "not found")  # do not reveal that the endpoint exists
    if body.plan not in PLANS:
        raise HTTPException(422, "unknown plan")
    target = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if target is None:
        raise HTTPException(404, "user not found")
    sub = db.get(Subscription, target.id)
    if sub:
        sub.plan, sub.updated_by = body.plan, user.email
    else:
        db.add(Subscription(user_id=target.id, plan=body.plan, updated_by=user.email))
    db.commit()
    return {"email": target.email, "plan": body.plan}
