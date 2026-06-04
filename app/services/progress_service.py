from dataclasses import dataclass

from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.lesson_repository import LessonRepository
from app.database.repositories.streak_repository import StreakRepository
from app.database.repositories.test_repository import TestRepository
from app.database.repositories.vocabulary_repository import ReviewRepository, VocabularyRepository

logger = get_logger(__name__)

LEVEL_LABELS = {
    "A1": "A1 — Початківець",
    "A2": "A2 — Елементарний",
    "B1": "B1 — Середній",
    "B2": "B2 — Вище середнього",
    "C1": "C1 — Просунутий",
}


@dataclass
class UserProgress:
    level: str
    level_label: str
    total_words: int
    completed_lessons: int
    tests_count: int
    average_score: float
    current_streak: int
    longest_streak: int
    total_study_days: int
    due_flashcards: int
    success_rate: float


class ProgressService:
    def __init__(
        self,
        lesson_repo: LessonRepository,
        vocab_repo: VocabularyRepository,
        review_repo: ReviewRepository,
        test_repo: TestRepository,
        streak_repo: StreakRepository,
    ) -> None:
        self._lessons = lesson_repo
        self._vocab = vocab_repo
        self._reviews = review_repo
        self._tests = test_repo
        self._streaks = streak_repo

    async def get_progress(self, user: User) -> UserProgress:
        """Collect all stats for the /progress command."""
        (
            completed_lessons,
            total_words,
            tests_count,
            average_score,
            due_flashcards,
            success_rate,
            streak,
        ) = await _gather(
            self._lessons.get_completed_count(user.id),
            self._vocab.get_total_words_count(user.id),
            self._tests.get_tests_count(user.id),
            self._tests.get_average_score(user.id),
            self._reviews.get_due_count(user.id),
            self._reviews.get_average_success_rate(user.id),
            self._streaks.get_or_create(user.id),
        )

        return UserProgress(
            level=user.german_level,
            level_label=LEVEL_LABELS.get(user.german_level, user.german_level),
            total_words=total_words,
            completed_lessons=completed_lessons,
            tests_count=tests_count,
            average_score=average_score,
            current_streak=streak.current_streak,
            longest_streak=streak.longest_streak,
            total_study_days=streak.total_study_days,
            due_flashcards=due_flashcards,
            success_rate=success_rate,
        )

    async def record_activity(self, user_id: int) -> None:
        """Call once per study session to maintain streak."""
        await self._streaks.record_activity(user_id)

    def format_progress_message(self, progress: UserProgress, name: str) -> str:
        streak_emoji = "🔥" if progress.current_streak >= 3 else "📅"
        score_bar = _progress_bar(progress.average_score, max_val=10, length=10)
        success_bar = _progress_bar(progress.success_rate * 10, max_val=10, length=10)

        return (
            f"📊 *Прогрес {name}*\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🎓 Рівень: *{progress.level_label}*\n\n"
            f"📚 Вивчено слів: *{progress.total_words}*\n"
            f"   Успішність: {success_bar} {int(progress.success_rate * 100)}%\n\n"
            f"📖 Пройдено уроків: *{progress.completed_lessons}*\n\n"
            f"🧪 Тестів пройдено: *{progress.tests_count}*\n"
            f"   Середній бал: {score_bar} {progress.average_score}/10\n\n"
            f"🃏 Карток для повторення: *{progress.due_flashcards}*\n\n"
            f"{streak_emoji} Серія: *{progress.current_streak} днів* "
            f"(рекорд: {progress.longest_streak})\n"
            f"📆 Всього днів навчання: *{progress.total_study_days}*\n"
            f"━━━━━━━━━━━━━━━━━━━━━"
        )


def _progress_bar(value: float, max_val: float, length: int = 10) -> str:
    filled = round(value / max_val * length) if max_val else 0
    filled = max(0, min(length, filled))
    return "█" * filled + "░" * (length - filled)


async def _gather(*coros):
    """Thin wrapper around asyncio.gather for readability."""
    import asyncio
    return await asyncio.gather(*coros)
