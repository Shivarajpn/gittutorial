from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.google import verify_google_token
from app.auth.rate_limit import limit_auth
from app.auth.security import (
    create_access_token,
    get_current_user,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)
from app.config import settings
from app.database import get_db
from app.models import RefreshToken, User
from app.schemas.user import (
    DeleteAccountRequest,
    GoogleLoginRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
    UserUpdate,
)

router = APIRouter(prefix="/auth", tags=["auth"])


async def _issue_tokens(db: AsyncSession, user_id: int) -> TokenResponse:
    token, token_hash = new_refresh_token()
    expires = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    db.add(RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires))
    await db.commit()
    return TokenResponse(access_token=create_access_token(user_id), refresh_token=token)


@router.post("/register", status_code=201, dependencies=[Depends(limit_auth)])
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    user = User(
        email=body.email,
        password_hash=await hash_password(body.password),
        name=body.name,
        native_language=body.native_language,
        adult_confirmed_at=datetime.now(UTC),
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "email_taken") from exc
    return await _issue_tokens(db, user.id)


@router.post("/login", dependencies=[Depends(limit_auth)])
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    user = await db.scalar(select(User).where(User.email == body.email))
    if not await verify_password(body.password, user.password_hash if user else None):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_credentials")
    return await _issue_tokens(db, user.id)


@router.post("/google", dependencies=[Depends(limit_auth)])
async def google_login(
    body: GoogleLoginRequest, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    identity = await verify_google_token(body.id_token)
    user = await db.scalar(select(User).where(User.google_sub == identity.sub))
    if user is None:
        # Emails are not verified at registration, so linking by email could give
        # whoever registered the address first access to the Google user's account.
        if await db.scalar(select(User.id).where(User.email == identity.email)):
            raise HTTPException(status.HTTP_409_CONFLICT, "use_password")
        if not body.is_adult:
            raise HTTPException(status.HTTP_409_CONFLICT, "signup_required")
        user = User(
            email=identity.email,
            google_sub=identity.sub,
            name=identity.name,
            native_language=body.native_language,
            adult_confirmed_at=datetime.now(UTC),
        )
        db.add(user)
        try:
            await db.flush()
        except IntegrityError as exc:
            raise HTTPException(status.HTTP_409_CONFLICT, "email_taken") from exc
    return await _issue_tokens(db, user.id)


@router.post("/refresh")
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    # Each refresh token works once. Deleting it atomically prevents reuse.
    row = (
        await db.execute(
            delete(RefreshToken)
            .where(RefreshToken.token_hash == hash_token(body.refresh_token))
            .returning(RefreshToken.user_id, RefreshToken.expires_at)
        )
    ).first()
    if row is None or row.expires_at <= datetime.now(UTC):
        await db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_refresh_token")
    return await _issue_tokens(db, row.user_id)


@router.post("/logout", status_code=204)
async def logout(body: RefreshRequest, db: AsyncSession = Depends(get_db)) -> None:
    await db.execute(
        delete(RefreshToken).where(RefreshToken.token_hash == hash_token(body.refresh_token))
    )
    await db.commit()


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)) -> User:
    return user


@router.put("/me", response_model=UserResponse)
async def update_me(
    body: UserUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    await db.commit()
    return user


@router.post("/me/delete", status_code=204, dependencies=[Depends(limit_auth)])
async def delete_me(
    body: DeleteAccountRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    if user.has_password:
        if not await verify_password(body.password, user.password_hash):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "invalid_credentials")
    elif (await verify_google_token(body.id_token)).sub != user.google_sub:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "wrong_google_account")
    await db.execute(delete(User).where(User.id == user.id))
    await db.commit()
