from datetime import datetime, timedelta, timezone

from app.core.logging import get_logger
from app.database.models.user import User
from app.database.models.vocabulary import Review, VocabularyWord
from app.database.repositories.vocabulary_repository import ReviewRepository, VocabularyRepository
from app.services.ai_service import AIService, GeneratedVocabulary

logger = get_logger(__name__)

# SM-2 constants
SM2_MIN_EASE = 1.3
SM2_DEFAULT_EASE = 2.5


def _sm2_next(
    quality: int,      # 0–5 (0-2 fail, 3-5 pass)
    repetitions: int,
    ease_factor: float,
    interval: int,
) -> tuple[int, float, int]:
    """Apply SM-2 algorithm. Returns (new_interval_days, new_ease, new_repetitions)."""
    if quality < 3:
        # Incorrect answer — reset
        return 1, max(SM2_MIN_EASE, ease_factor - 0.2), 0

    new_ease = ease_factor + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)
    new_ease = max(SM2_MIN_EASE, new_ease)

    if repetitions == 0:
        new_interval = 1
    elif repetitions == 1:
        new_interval = 6
    else:
        new_interval = round(interval * ease_factor)

    return new_interval, new_ease, repetitions + 1


class VocabularyService:
    def __init__(
        self,
        vocab_repo: VocabularyRepository,
        review_repo: ReviewRepository,
        ai_service: AIService,
    ) -> None:
        self._vocab = vocab_repo
        self._review = review_repo
        self._ai = ai_service

    async def generate_and_save(
        self, user: User, topic: str | None = None
    ) -> GeneratedVocabulary:
        """Generate vocabulary via AI, save words and create initial Review cards."""
        result = await self._ai.generate_vocabulary(
            level=user.german_level, topic=topic
        )
        now = datetime.now(timezone.utc)

        for w in result.words:
            word = await self._vocab.create(
                user_id=user.id,
                word=w.get("word", ""),
                article=w.get("article", ""),
                plural=w.get("plural", ""),
                transcription=w.get("transcription", ""),
                translation=w.get("translation", ""),
                example_de=w.get("example_de", ""),
                example_ua=w.get("example_ua", ""),
                word_type=w.get("word_type", "noun"),
                topic=result.topic,
            )
            # Create initial Review card — due immediately for first review
            await self._review.create(
                user_id=user.id,
                word_id=word.id,
                next_review=now,
                interval=1,
                repetitions=0,
                ease_factor=SM2_DEFAULT_EASE,
                success_rate=0.0,
                total_reviews=0,
            )

        logger.info("vocabulary_saved", user_id=user.id, count=len(result.words), topic=result.topic)
        return result

    async def get_due_flashcards(self, user_id: int, limit: int = 10) -> list[Review]:
        return await self._review.get_due_cards(user_id, limit=limit)

    async def get_due_count(self, user_id: int) -> int:
        return await self._review.get_due_count(user_id)

    async def process_review(self, review: Review, quality: int) -> Review:
        """Update SM-2 state after user answers. quality: 0=total fail, 5=perfect."""
        quality = max(0, min(5, quality))

        new_interval, new_ease, new_reps = _sm2_next(
            quality=quality,
            repetitions=review.repetitions,
            ease_factor=review.ease_factor,
            interval=review.interval,
        )

        now = datetime.now(timezone.utc)
        total = review.total_reviews + 1
        # Incremental success rate update
        new_success_rate = (
            review.success_rate * review.total_reviews + (1.0 if quality >= 3 else 0.0)
        ) / total

        return await self._review.update(
            review,
            interval=new_interval,
            ease_factor=new_ease,
            repetitions=new_reps,
            next_review=now + timedelta(days=new_interval),
            last_reviewed_at=now,
            total_reviews=total,
            success_rate=round(new_success_rate, 4),
        )

    async def get_user_words(self, user_id: int, limit: int = 20) -> list[VocabularyWord]:
        return await self._vocab.get_user_words(user_id, limit=limit)

    async def get_total_words_count(self, user_id: int) -> int:
        return await self._vocab.get_total_words_count(user_id)

    async def get_average_success_rate(self, user_id: int) -> float:
        return await self._review.get_average_success_rate(user_id)
