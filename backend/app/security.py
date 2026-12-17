from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User

bearer = HTTPBearer(auto_error=False)


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def verify_password(pw: str, hashed: str) -> bool:
    raw = pw.encode()
    return len(raw) <= 72 and bcrypt.checkpw(raw, hashed.encode())


def make_token(user: User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_hours)
    return jwt.encode({"sub": str(user.id), "v": user.token_version, "exp": exp},
                      settings.jwt_secret, algorithm="HS256")


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(get_db)) -> User:
    err = HTTPException(401, "Please sign in again.")
    if not cred:
        raise err
    try:
        claims = jwt.decode(cred.credentials, settings.jwt_secret, algorithms=["HS256"],
                            options={"require": ["exp", "sub"]})
        user = db.get(User, int(claims["sub"]))
    except (jwt.PyJWTError, ValueError):
        raise err
    if not user or claims.get("v") != user.token_version:
        raise err
    return user
