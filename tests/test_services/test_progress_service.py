"""Tests for ProgressService — aggregation and formatting."""
from unittest.mock import AsyncMock

import pytest

from app.database.models.daily_streak import DailyStreak
from app.services.progress_service import ProgressService, UserProgress, _progress_bar


class TestProgressBar:
    def test_full_bar(self):
        bar = _progress_bar(10, max_val=10, length=10)
        assert bar == "█" * 10

    def test_empty_bar(self):
        bar = _progress_bar(0, max_val=10, length=10)
        assert bar == "░" * 10

    def test_half_bar(self):
        bar = _progress_bar(5, max_val=10, length=10)
        assert bar.count("█") == 5
        assert bar.count("░") == 5

    def test_total_length_always_correct(self):
        for value in range(0, 11):
            bar = _progress_bar(value, max_val=10, length=10)
            assert len(bar) == 10

    def test_zero_max_returns_empty(self):
        bar = _progress_bar(5, max_val=0, length=10)
        assert bar == "░" * 10


class TestFormatProgressMessage:
    def _make_progress(self, **kwargs) -> UserProgress:
        defaults = dict(
            level="B1",
            level_label="B1 — Середній",
            total_words=150,
            completed_lessons=12,
            tests_count=8,
            average_score=7.5,
            current_streak=5,
            longest_streak=14,
            total_study_days=30,
            due_flashcards=3,
            success_rate=0.82,
        )
        defaults.update(kwargs)
        return UserProgress(**defaults)

    def test_contains_user_name(self):
        service = ProgressService.__new__(ProgressService)
        progress = self._make_progress()
        text = service.format_progress_message(progress, "Іван")
        assert "Іван" in text

    def test_contains_level(self):
        service = ProgressService.__new__(ProgressService)
        progress = self._make_progress()
        text = service.format_progress_message(progress, "Тест")
        assert "B1" in text

    def test_contains_all_stats(self):
        service = ProgressService.__new__(ProgressService)
        progress = self._make_progress()
        text = service.format_progress_message(progress, "Тест")
        assert "150" in text   # words
        assert "12" in text    # lessons
        assert "8" in text     # tests
        assert "5" in text     # streak
        assert "30" in text    # study days

    def test_fire_emoji_for_long_streak(self):
        service = ProgressService.__new__(ProgressService)
        progress = self._make_progress(current_streak=5)
        text = service.format_progress_message(progress, "Тест")
        assert "🔥" in text

    def test_no_fire_emoji_for_short_streak(self):
        service = ProgressService.__new__(ProgressService)
        progress = self._make_progress(current_streak=1)
        text = service.format_progress_message(progress, "Тест")
        assert "🔥" not in text


class TestGetProgress:
    async def test_aggregates_all_repos(self, sample_user, sample_streak):
        lesson_repo = AsyncMock()
        lesson_repo.get_completed_count = AsyncMock(return_value=5)

        vocab_repo = AsyncMock()
        vocab_repo.get_total_words_count = AsyncMock(return_value=100)

        review_repo = AsyncMock()
        review_repo.get_due_count = AsyncMock(return_value=7)
        review_repo.get_average_success_rate = AsyncMock(return_value=0.75)

        test_repo = AsyncMock()
        test_repo.get_tests_count = AsyncMock(return_value=10)
        test_repo.get_average_score = AsyncMock(return_value=8.0)

        streak_repo = AsyncMock()
        streak_repo.get_or_create = AsyncMock(return_value=sample_streak)

        service = ProgressService(lesson_repo, vocab_repo, review_repo, test_repo, streak_repo)
        progress = await service.get_progress(sample_user)

        assert progress.completed_lessons == 5
        assert progress.total_words == 100
        assert progress.tests_count == 10
        assert progress.average_score == 8.0
        assert progress.due_flashcards == 7
        assert progress.current_streak == sample_streak.current_streak
