"""Checks Google ID tokens against Google's public keys."""
import logging
from dataclasses import dataclass

import jwt
from fastapi import HTTPException, status
from fastapi.concurrency import run_in_threadpool

from app.config import settings

logger = logging.getLogger(__name__)
ISSUERS = ["https://accounts.google.com", "accounts.google.com"]
_keys = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs", timeout=10)


@dataclass(frozen=True)
class GoogleIdentity:
    sub: str
    email: str
    name: str


def _decode(token: str) -> dict:
    key = _keys.get_signing_key_from_jwt(token).key
    return jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        audience=settings.GOOGLE_CLIENT_ID,
        issuer=ISSUERS,
        leeway=10,
        options={"require": ["exp", "iat", "aud", "iss", "sub"]},
    )


async def verify_google_token(token: str) -> GoogleIdentity:
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "google_unavailable")
    invalid = HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_google_token")
    try:
        claims = await run_in_threadpool(_decode, token)
    except jwt.PyJWKClientConnectionError as exc:
        logger.warning("Could not load Google's public keys")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "google_unavailable") from exc
    except jwt.PyJWTError as exc:
        raise invalid from exc
    email = claims.get("email")
    if not email or claims.get("email_verified") is not True:
        raise invalid
    name = (claims.get("name") or email.split("@")[0])[:100]
    return GoogleIdentity(sub=claims["sub"], email=email.lower(), name=name)
