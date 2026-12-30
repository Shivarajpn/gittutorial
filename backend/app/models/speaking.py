import uuid
from typing import Any

from sqlalchemy import Boolean, Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Prompt(TimestampMixin, Base):
    __tablename__ = "prompts"

    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(String(50), index=True)
    level: Mapped[str] = mapped_column(String(20), index=True)


class Attempt(TimestampMixin, Base):
    __tablename__ = "attempts"
    __table_args__ = (
        # The app sends the same client_id when it retries an upload.
        UniqueConstraint("user_id", "client_id", name="uq_attempts_user_client"),
        Index("ix_attempts_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[uuid.UUID]
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    prompt_id: Mapped[int] = mapped_column(ForeignKey("prompts.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(String(20), default="processing")
    error_code: Mapped[str | None] = mapped_column(String(50))
    transcript: Mapped[str | None] = mapped_column(Text)
    duration_seconds: Mapped[float | None] = mapped_column(Float)

    prompt: Mapped[Prompt] = relationship(lazy="raise")
    feedback: Mapped["Feedback | None"] = relationship(lazy="raise", passive_deletes=True)


class Feedback(TimestampMixin, Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(
        ForeignKey("attempts.id", ondelete="CASCADE"), unique=True
    )
    is_demo: Mapped[bool] = mapped_column(Boolean)
    pronunciation: Mapped[int]
    fluency: Mapped[int]
    prosody: Mapped[int | None]
    grammar: Mapped[int]
    vocabulary: Mapped[int]
    summary: Mapped[str] = mapped_column(Text)
    filler_words: Mapped[dict[str, int]] = mapped_column(JSONB)
    word_scores: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    corrections: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
