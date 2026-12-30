"""Turn an uploaded recording into saved feedback."""
import asyncio
import logging
import shutil
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.orm import joinedload

from app import database
from app.config import settings
from app.models import Attempt, Feedback, User
from app.services import audio, demo, language, speech

logger = logging.getLogger(__name__)
MIN_SECONDS = 1.0


async def _finish(attempt_id: int, **values: object) -> None:
    async with database.SessionLocal() as db:
        await db.execute(update(Attempt).where(Attempt.id == attempt_id).values(**values))
        await db.commit()


async def process(attempt_id: int, folder: Path, source: Path) -> None:
    """Always ends as completed or failed, and always deletes the audio."""
    error = "processing_failed"
    try:
        await _score(attempt_id, source)
        return
    except audio.InvalidAudioError:
        error = "invalid_audio"
    except speech.NoSpeechError:
        error = "no_speech"
    except (speech.SpeechServiceError, language.LanguageServiceError) as exc:
        error = "service_unavailable"
        logger.error("attempt %s: %s: %s", attempt_id, type(exc).__name__, exc)
    except Exception:
        logger.exception("attempt %s failed", attempt_id)
    finally:
        await asyncio.to_thread(shutil.rmtree, folder, True)
    await _finish(attempt_id, status="failed", error_code=error)


async def _score(attempt_id: int, source: Path) -> None:
    wav = source.with_name("converted.wav")
    seconds = await asyncio.to_thread(
        audio.convert_to_wav, source, wav, settings.MAX_AUDIO_SECONDS
    )
    if seconds < MIN_SECONDS:
        raise speech.NoSpeechError

    async with database.SessionLocal() as db:
        attempt = await db.scalar(
            select(Attempt).options(joinedload(Attempt.prompt)).where(Attempt.id == attempt_id)
        )
        if attempt is None:
            return
        user = await db.get(User, attempt.user_id)
        prompt_text, native_language = attempt.prompt.text, user.native_language

    is_demo = settings.demo_mode
    if is_demo:
        spoken, written = demo.SPEECH, demo.LANGUAGE
    else:
        spoken = await asyncio.to_thread(speech.assess, wav)
        written = await language.analyse(prompt_text, spoken.transcript, native_language)

    async with database.SessionLocal() as db:
        # The account may have been deleted while the recording was processed.
        attempt = await db.get(Attempt, attempt_id, with_for_update=True)
        if attempt is None or attempt.status != "processing":
            return
        attempt.status = "completed"
        attempt.transcript = spoken.transcript
        attempt.duration_seconds = round(seconds, 1)
        db.add(
            Feedback(
                attempt_id=attempt_id,
                is_demo=is_demo,
                pronunciation=spoken.pronunciation,
                fluency=spoken.fluency,
                prosody=spoken.prosody,
                grammar=written.grammar,
                vocabulary=written.vocabulary,
                summary=written.summary,
                filler_words=language.count_fillers(spoken.transcript),
                word_scores=spoken.words,
                corrections=[c.model_dump() for c in written.corrections],
            )
        )
        await db.commit()
    logger.info("attempt %s scored, audio_seconds=%.1f demo=%s", attempt_id, seconds, is_demo)
