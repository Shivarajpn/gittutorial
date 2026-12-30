"""Speech recognition and pronunciation scoring with Azure."""
import threading
from dataclasses import dataclass, field
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from app.config import settings

RECOGNITION_TIMEOUT_SECONDS = 120


class SpeechServiceError(Exception):
    pass


class NoSpeechError(Exception):
    pass


@dataclass
class Segment:
    text: str
    pronunciation: float
    fluency: float
    prosody: float | None
    words: list[dict[str, str | int]]


@dataclass
class SpeechResult:
    transcript: str
    pronunciation: int
    fluency: int
    prosody: int | None
    words: list[dict[str, str | int]] = field(default_factory=list)


def combine(segments: list[Segment]) -> SpeechResult:
    """Merge the scores of each spoken segment, weighted by its number of words."""
    segments = [s for s in segments if s.words]
    if not segments:
        raise NoSpeechError

    def average(items: list[tuple[float, int]]) -> int:
        return round(sum(v * n for v, n in items) / sum(n for _, n in items))

    prosody = [(s.prosody, len(s.words)) for s in segments if s.prosody is not None]
    return SpeechResult(
        transcript=" ".join(s.text for s in segments),
        pronunciation=average([(s.pronunciation, len(s.words)) for s in segments]),
        fluency=average([(s.fluency, len(s.words)) for s in segments]),
        prosody=average(prosody) if prosody else None,
        words=[word for s in segments for word in s.words],
    )


def assess(wav: Path) -> SpeechResult:
    """Score unscripted US English speech. Continuous mode allows over 30 seconds."""
    config = speechsdk.SpeechConfig(
        subscription=settings.AZURE_SPEECH_KEY, region=settings.AZURE_SPEECH_REGION
    )
    recognizer = speechsdk.SpeechRecognizer(
        speech_config=config,
        audio_config=speechsdk.audio.AudioConfig(filename=str(wav)),
        language="en-US",
    )
    assessment = speechsdk.PronunciationAssessmentConfig(
        reference_text="",
        grading_system=speechsdk.PronunciationAssessmentGradingSystem.HundredMark,
        granularity=speechsdk.PronunciationAssessmentGranularity.Word,
    )
    assessment.enable_prosody_assessment()
    assessment.apply_to(recognizer)

    segments: list[Segment] = []
    errors: list[str] = []
    done = threading.Event()

    def on_recognized(event: speechsdk.SpeechRecognitionEventArgs) -> None:
        if event.result.reason != speechsdk.ResultReason.RecognizedSpeech:
            return
        try:
            scores = speechsdk.PronunciationAssessmentResult(event.result)
            segments.append(
                Segment(
                    text=event.result.text,
                    pronunciation=scores.accuracy_score,
                    fluency=scores.fluency_score,
                    prosody=scores.prosody_score,
                    words=[
                        {"word": w.word, "score": round(w.accuracy_score)}
                        for w in scores.words or []
                    ],
                )
            )
        except Exception as exc:  # SDK callbacks would otherwise swallow this
            errors.append(repr(exc))

    def on_canceled(event: speechsdk.SpeechRecognitionCanceledEventArgs) -> None:
        details = event.cancellation_details
        if details.reason == speechsdk.CancellationReason.Error:
            errors.append(str(details.code))
        done.set()

    recognizer.recognized.connect(on_recognized)
    recognizer.canceled.connect(on_canceled)
    recognizer.session_stopped.connect(lambda _: done.set())
    recognizer.start_continuous_recognition_async().get()
    finished = done.wait(RECOGNITION_TIMEOUT_SECONDS)
    recognizer.stop_continuous_recognition_async().get()

    if errors or not finished:
        raise SpeechServiceError(errors[0] if errors else "timeout")
    return combine(segments)
