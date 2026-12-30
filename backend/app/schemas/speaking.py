import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class FromModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PromptResponse(FromModel):
    id: int
    text: str
    topic: str
    level: str


class WordScore(BaseModel):
    word: str
    score: int


class Correction(BaseModel):
    original: str
    corrected: str
    explanation: str


class FeedbackResponse(FromModel):
    is_demo: bool
    pronunciation: int
    fluency: int
    prosody: int | None
    grammar: int
    vocabulary: int
    summary: str
    filler_words: dict[str, int]
    word_scores: list[WordScore]
    corrections: list[Correction]


class AttemptResponse(FromModel):
    id: int
    client_id: uuid.UUID
    status: Literal["processing", "completed", "failed"]
    error_code: str | None
    transcript: str | None
    duration_seconds: float | None
    created_at: datetime
    prompt: PromptResponse
    feedback: FeedbackResponse | None
