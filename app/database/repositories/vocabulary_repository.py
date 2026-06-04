from datetime import datetime, timezone

from sqlalchemy import func, select

from app.database.models.vocabulary import Review, VocabularyWord
from app.database.repositories.base import BaseRepository


class VocabularyRepository(BaseRepository[VocabularyWord]):
    model = VocabularyWord

    async def get_user_words(self, user_id: int, limit: int = 20) -> list[VocabularyWord]:
        result = await self.session.execute(
            select(VocabularyWord)
            .where(VocabularyWord.user_id == user_id)
            .order_by(VocabularyWord.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_total_words_count(self, user_id: int) -> int:
        result = await self.session.execute(
            select(func.count(VocabularyWord.id)).where(VocabularyWord.user_id == user_id)
        )
        return result.scalar_one()


class ReviewRepository(BaseRepository[Review]):
    model = Review

    async def get_due_cards(self, user_id: int, limit: int = 10) -> list[Review]:
        """Return flashcards due for review, ordered by most overdue first."""
        now = datetime.now(timezone.utc)
        result = await self.session.execute(
            select(Review)
            .where(
                Review.user_id == user_id,
                Review.next_review <= now,
            )
            .order_by(Review.next_review.asc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_due_count(self, user_id: int) -> int:
        now = datetime.now(timezone.utc)
        result = await self.session.execute(
            select(func.count(Review.id)).where(
                Review.user_id == user_id,
                Review.next_review <= now,
            )
        )
        return result.scalar_one()

    async def get_review_for_word(self, user_id: int, word_id: int) -> Review | None:
        result = await self.session.execute(
            select(Review).where(
                Review.user_id == user_id,
                Review.word_id == word_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_average_success_rate(self, user_id: int) -> float:
        result = await self.session.execute(
            select(func.avg(Review.success_rate)).where(Review.user_id == user_id)
        )
        return round(result.scalar_one() or 0.0, 2)
