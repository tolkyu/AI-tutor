from datetime import time
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.database.models.daily_streak import DailyStreak
    from app.database.models.lesson import Lesson
    from app.database.models.test_result import TestResult
    from app.database.models.vocabulary import Review, VocabularyWord


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_name: Mapped[str] = mapped_column(String(128), nullable=False)
    german_level: Mapped[str] = mapped_column(String(2), default="A1", nullable=False)
    # Time stored in user's local timezone (Europe/Kyiv by default)
    notification_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # AI request counter for analytics
    total_ai_requests: Mapped[int] = mapped_column(default=0, nullable=False)

    # Relationships
    lessons: Mapped[list["Lesson"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    vocabulary_words: Mapped[list["VocabularyWord"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    reviews: Mapped[list["Review"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    test_results: Mapped[list["TestResult"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    daily_streak: Mapped["DailyStreak | None"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id} telegram_id={self.telegram_id} level={self.german_level}>"
