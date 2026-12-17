import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import demo, schemas
from ..config import settings
from ..db import get_db
from ..models import User, UserSettings
from ..security import current_user, hash_password, make_token, verify_password

router = APIRouter(prefix="/api", tags=["auth & profile"])
FAILED: dict = {}  # per-process failed-login memory
MAX_FAILURES, WINDOW = 10, 300
FIELDS = ("language", "teaching_mode", "ai_style", "theme")


def settings_for(db: Session, user: User) -> UserSettings:
    row = db.scalar(select(UserSettings).where(UserSettings.user_id == user.id))
    if not row:
        row = UserSettings(user_id=user.id)
        db.add(row)
        db.commit()
    return row


def profile(db, user):
    s = settings_for(db, user)
    return {"id": user.id, "name": user.name, "email": user.email, "is_demo": user.is_demo, **{f: getattr(s, f) for f in FIELDS}}


@router.post("/auth/register", status_code=201)
def register(body: schemas.Register, db: Session = Depends(get_db)):
    user = User(name=body.name, email=body.email.lower(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists.")
    return {"token": make_token(user), "user": profile(db, user)}


@router.post("/auth/demo", status_code=201)
def start_demo(db: Session = Depends(get_db)):
    if not settings.demo_mode:
        raise HTTPException(404, "Demo mode is turned off.")
    demo.purge_old(db)
    if demo.is_demo_count(db) >= 50:
        raise HTTPException(429, "Too many demo accounts are open. Try again later.")
    user = demo.create(db)
    return {"token": make_token(user), "user": profile(db, user)}


@router.post("/auth/login")
def login(body: schemas.Login, request: Request, db: Session = Depends(get_db)):
    key = (request.client.host if request.client else "", body.email.lower())
    now_s = time.monotonic()
    recent = [t for t in FAILED.get(key, []) if now_s - t < WINDOW]
    if len(recent) >= MAX_FAILURES:
        raise HTTPException(429, "Too many failed attempts. Try again in a few minutes.")
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash):
        if len(FAILED) > 10_000:
            FAILED.clear()
        FAILED[key] = recent + [now_s]
        raise HTTPException(401, "Incorrect email or password.")
    FAILED.pop(key, None)
    return {"token": make_token(user), "user": profile(db, user)}


@router.post("/auth/logout", status_code=204)
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Invalidates every token issued to this user. A demo account is deleted."""
    if user.is_demo:
        db.delete(user)
    else:
        user.token_version += 1
    db.commit()


@router.get("/profile")
def get_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return profile(db, user)


@router.patch("/profile")
def update_profile(body: schemas.ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = body.model_dump(exclude_none=True)
    s = settings_for(db, user)
    if "name" in data:
        user.name = data["name"]
    if "email" in data and user.is_demo and data["email"].lower() != user.email:
        raise HTTPException(400, "The demo account's email can't be changed.")
    if "email" in data:
        user.email = data["email"].lower()
    for f in FIELDS:
        if f in data:
            setattr(s, f, data[f])
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That email is already in use.")
    return profile(db, user)
