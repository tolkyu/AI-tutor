from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.database.models.user import User


class VocabularyWord(Base):
    __tablename__ = "vocabulary_words"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    word: Mapped[str] = mapped_column(String(128), nullable=False)
    article: Mapped[str] = mapped_column(String(16), nullable=False, default="")
    plural: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    transcription: Mapped[str] = mapped_column(String(128), nullable=False, default="")
    translation: Mapped[str] = mapped_column(String(256), nullable=False)
    example_de: Mapped[str] = mapped_column(Text, nullable=False, default="")
    example_ua: Mapped[str] = mapped_column(Text, nullable=False, default="")
    word_type: Mapped[str] = mapped_column(String(32), nullable=False, default="noun")
    topic: Mapped[str] = mapped_column(String(128), nullable=False, default="")

    user: Mapped["User"] = relationship(back_populates="vocabulary_words")
    reviews: Mapped[list["Review"]] = relationship(back_populates="word", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<VocabularyWord id={self.id} word={self.word!r}>"


class Review(Base):
    """SM-2 spaced repetition card state per word per user."""

    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    word_id: Mapped[int] = mapped_column(ForeignKey("vocabulary_words.id", ondelete="CASCADE"), nullable=False, index=True)

    # SM-2 algorithm fields
    next_review: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    interval: Mapped[int] = mapped_column(Integer, default=1, nullable=False)       # days until next review
    repetitions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)    # successful review count
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5, nullable=False)  # SM-2 EF (min 1.3)
    success_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False) # lifetime 0.0–1.0
    total_reviews: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="reviews")
    word: Mapped["VocabularyWord"] = relationship(back_populates="reviews")

    def __repr__(self) -> str:
        return f"<Review id={self.id} word_id={self.word_id} next={self.next_review}>"
