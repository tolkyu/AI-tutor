"""Tests for VocabularyService — SM-2 algorithm and word generation."""
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

import pytest

from app.services.vocabulary_service import VocabularyService, _sm2_next


# ──────────────────────────────────────────────────────────────────────────────
# Pure SM-2 algorithm unit tests (no DB needed)
# ──────────────────────────────────────────────────────────────────────────────

class TestSM2Algorithm:
    def test_quality_below_3_resets_interval(self):
        interval, ease, reps = _sm2_next(quality=0, repetitions=5, ease_factor=2.5, interval=10)
        assert interval == 1
        assert reps == 0

    def test_quality_2_also_resets(self):
        interval, ease, reps = _sm2_next(quality=2, repetitions=3, ease_factor=2.5, interval=6)
        assert interval == 1
        assert reps == 0

    def test_quality_below_3_reduces_ease(self):
        _, ease, _ = _sm2_next(quality=1, repetitions=0, ease_factor=2.5, interval=1)
        assert ease < 2.5

    def test_ease_never_drops_below_min(self):
        _, ease, _ = _sm2_next(quality=0, repetitions=10, ease_factor=1.3, interval=1)
        assert ease >= 1.3

    def test_first_correct_answer_gives_interval_1(self):
        interval, _, reps = _sm2_next(quality=5, repetitions=0, ease_factor=2.5, interval=1)
        assert interval == 1
        assert reps == 1

    def test_second_correct_answer_gives_interval_6(self):
        interval, _, reps = _sm2_next(quality=4, repetitions=1, ease_factor=2.5, interval=1)
        assert interval == 6
        assert reps == 2

    def test_third_correct_multiplies_by_ease(self):
        interval, _, _ = _sm2_next(quality=5, repetitions=2, ease_factor=2.5, interval=6)
        assert interval == round(6 * 2.5)

    def test_perfect_quality_increases_ease(self):
        _, ease, _ = _sm2_next(quality=5, repetitions=2, ease_factor=2.5, interval=6)
        assert ease > 2.5

    def test_poor_pass_quality_decreases_ease(self):
        _, ease, _ = _sm2_next(quality=3, repetitions=2, ease_factor=2.5, interval=6)
        assert ease < 2.5


# ──────────────────────────────────────────────────────────────────────────────
# VocabularyService.process_review
# ──────────────────────────────────────────────────────────────────────────────

class TestProcessReview:
    async def test_correct_answer_updates_next_review(self, mock_session, sample_review):
        vocab_repo = AsyncMock()
        review_repo = AsyncMock()
        review_repo.update = AsyncMock(side_effect=lambda r, **kw: _apply(r, kw))

        service = VocabularyService(vocab_repo, review_repo, None)  # type: ignore

        await service.process_review(sample_review, quality=5)

        review_repo.update.assert_called_once()
        call_kwargs = review_repo.update.call_args.kwargs
        assert call_kwargs["repetitions"] == 1
        assert call_kwargs["total_reviews"] == 1

    async def test_incorrect_answer_resets_repetitions(self, mock_session, sample_review):
        sample_review.repetitions = 5
        sample_review.interval = 30
        sample_review.total_reviews = 10
        sample_review.success_rate = 0.8

        vocab_repo = AsyncMock()
        review_repo = AsyncMock()
        review_repo.update = AsyncMock(side_effect=lambda r, **kw: _apply(r, kw))

        service = VocabularyService(vocab_repo, review_repo, None)  # type: ignore
        await service.process_review(sample_review, quality=0)

        call_kwargs = review_repo.update.call_args.kwargs
        assert call_kwargs["repetitions"] == 0
        assert call_kwargs["interval"] == 1

    async def test_success_rate_calculated_incrementally(self, mock_session, sample_review):
        sample_review.total_reviews = 4
        sample_review.success_rate = 0.75  # 3/4 correct

        vocab_repo = AsyncMock()
        review_repo = AsyncMock()
        review_repo.update = AsyncMock(side_effect=lambda r, **kw: _apply(r, kw))

        service = VocabularyService(vocab_repo, review_repo, None)  # type: ignore
        await service.process_review(sample_review, quality=5)  # correct

        call_kwargs = review_repo.update.call_args.kwargs
        # (0.75 * 4 + 1.0) / 5 = 4.0/5 = 0.8
        assert abs(call_kwargs["success_rate"] - 0.8) < 0.001

    async def test_quality_clamped_to_0_5(self, mock_session, sample_review):
        vocab_repo = AsyncMock()
        review_repo = AsyncMock()
        review_repo.update = AsyncMock(side_effect=lambda r, **kw: _apply(r, kw))

        service = VocabularyService(vocab_repo, review_repo, None)  # type: ignore
        # Should not raise
        await service.process_review(sample_review, quality=99)
        await service.process_review(sample_review, quality=-5)


# ──────────────────────────────────────────────────────────────────────────────
# VocabularyService.generate_and_save
# ──────────────────────────────────────────────────────────────────────────────

class TestGenerateAndSave:
    async def test_saves_words_and_creates_reviews(self, sample_user, mock_ai_service):
        vocab_repo = AsyncMock()
        review_repo = AsyncMock()

        created_word = AsyncMock()
        created_word.id = 42
        vocab_repo.create = AsyncMock(return_value=created_word)

        service = VocabularyService(vocab_repo, review_repo, mock_ai_service)
        result = await service.generate_and_save(sample_user)

        vocab_repo.create.assert_called_once()
        review_repo.create.assert_called_once()
        assert result.topic == "Будинок"

    async def test_review_created_with_correct_defaults(self, sample_user, mock_ai_service):
        vocab_repo = AsyncMock()
        review_repo = AsyncMock()

        created_word = AsyncMock()
        created_word.id = 1
        vocab_repo.create = AsyncMock(return_value=created_word)

        service = VocabularyService(vocab_repo, review_repo, mock_ai_service)
        await service.generate_and_save(sample_user)

        create_kwargs = review_repo.create.call_args.kwargs
        assert create_kwargs["ease_factor"] == 2.5
        assert create_kwargs["repetitions"] == 0
        assert create_kwargs["success_rate"] == 0.0


def _apply(obj, kwargs):
    """Test helper: apply update kwargs to object and return it."""
    for k, v in kwargs.items():
        setattr(obj, k, v)
    return obj
