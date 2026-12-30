import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User

bearer = HTTPBearer(auto_error=False)
# Checked when an email is unknown, so response time does not reveal accounts.
_DUMMY_HASH = bcrypt.hashpw(b"unused", bcrypt.gensalt()).decode()


async def hash_password(password: str) -> str:
    return (await run_in_threadpool(bcrypt.hashpw, password.encode(), bcrypt.gensalt())).decode()


async def verify_password(password: str, password_hash: str | None) -> bool:
    raw = password.encode()
    if len(raw) > 72:
        return False
    matches = await run_in_threadpool(
        bcrypt.checkpw, raw, (password_hash or _DUMMY_HASH).encode()
    )
    return matches and password_hash is not None


def create_access_token(user_id: int) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires, "type": "access"},
        settings.SECRET_KEY,
        settings.ALGORITHM,
    )


def new_refresh_token() -> tuple[str, str]:
    """Return the token for the app and the hash to store."""
    token = secrets.token_urlsafe(48)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "not_authenticated", {"WWW-Authenticate": "Bearer"}
    )
    if credentials is None:
        raise unauthorized
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        if payload.get("type") != "access":
            raise unauthorized
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise unauthorized from exc
    user = await db.get(User, user_id)
    if user is None:
        raise unauthorized
    return user
