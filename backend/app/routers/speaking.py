import shutil
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth.security import get_current_user
from app.config import settings
from app.database import get_db
from app.models import Attempt, Prompt, User
from app.schemas.speaking import AttemptResponse, PromptResponse
from app.services.attempts import process

router = APIRouter(tags=["speaking"])
_LOADED = (selectinload(Attempt.prompt), selectinload(Attempt.feedback))


async def _load(db: AsyncSession, user_id: int, attempt_id: int) -> Attempt:
    attempt = await db.scalar(
        select(Attempt)
        .options(*_LOADED)
        .where(Attempt.id == attempt_id, Attempt.user_id == user_id)
        .execution_options(populate_existing=True)
    )
    if attempt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "attempt_not_found")
    return attempt


async def _expire_stuck(db: AsyncSession, user_id: int) -> None:
    """A server restart can interrupt processing. Fail it so the user can retry."""
    cutoff = datetime.now(UTC) - timedelta(seconds=settings.PROCESSING_TIMEOUT_SECONDS)
    await db.execute(
        update(Attempt)
        .where(
            Attempt.user_id == user_id,
            Attempt.status == "processing",
            Attempt.updated_at < cutoff,
        )
        .values(status="failed", error_code="processing_failed")
    )
    await db.commit()


@router.get("/prompts", response_model=list[PromptResponse])
async def list_prompts(
    level: Literal["beginner", "intermediate", "advanced"] | None = None,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Prompt]:
    query = select(Prompt).order_by(Prompt.id)
    if level:
        query = query.where(Prompt.level == level)
    return list(await db.scalars(query))


@router.post("/attempts", status_code=202, response_model=AttemptResponse)
async def create_attempt(
    background: BackgroundTasks,
    audio: UploadFile,
    prompt_id: int = Form(),
    client_id: uuid.UUID = Form(),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Attempt:
    user_id = user.id
    await _expire_stuck(db, user_id)
    if audio.size is None or audio.size > settings.MAX_AUDIO_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "audio_too_large")
    if await db.get(Prompt, prompt_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "prompt_not_found")

    # Lock the user row so parallel uploads cannot pass the daily limit.
    await db.execute(select(User.id).where(User.id == user_id).with_for_update())
    attempt = await db.scalar(
        select(Attempt).where(Attempt.user_id == user_id, Attempt.client_id == client_id)
    )
    if attempt is not None and attempt.status != "failed":
        return await _load(db, user_id, attempt.id)

    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    used = await db.scalar(
        select(func.count()).where(
            Attempt.user_id == user_id,
            Attempt.created_at >= today,
            Attempt.status != "failed",
        )
    )
    if used >= settings.DAILY_ATTEMPT_LIMIT:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "daily_limit_reached")

    if attempt is None:
        attempt = Attempt(
            user_id=user_id, prompt_id=prompt_id, client_id=client_id, status="processing"
        )
        db.add(attempt)
    else:
        attempt.status, attempt.error_code = "processing", None

    folder = Path(tempfile.mkdtemp(prefix="attempt-"))
    source = folder / "upload"
    try:
        with source.open("wb") as target:
            await run_in_threadpool(shutil.copyfileobj, audio.file, target)
        await db.commit()
        result = await _load(db, user_id, attempt.id)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    background.add_task(process, attempt.id, folder, source)
    return result


@router.get("/attempts", response_model=list[AttemptResponse])
async def list_attempts(
    limit: int = Query(20, ge=1, le=50),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Attempt]:
    await _expire_stuck(db, user.id)
    query = (
        select(Attempt)
        .options(*_LOADED)
        .where(Attempt.user_id == user.id)
        .order_by(Attempt.created_at.desc(), Attempt.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(await db.scalars(query))


@router.get("/attempts/{attempt_id}", response_model=AttemptResponse)
async def get_attempt(
    attempt_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Attempt:
    await _expire_stuck(db, user.id)
    return await _load(db, user.id, attempt_id)
