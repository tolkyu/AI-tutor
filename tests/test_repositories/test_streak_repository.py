"""Tests for StreakRepository — especially streak counting logic."""
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.database.models.daily_streak import DailyStreak
from app.database.repositories.streak_repository import StreakRepository
from tests.conftest import make_scalar_result


def _make_streak(
    current: int = 0,
    longest: int = 0,
    last_date: date | None = None,
    total: int = 0,
) -> DailyStreak:
    streak = DailyStreak()
    streak.id = 1
    streak.user_id = 1
    streak.current_streak = current
    streak.longest_streak = longest
    streak.last_activity_date = last_date
    streak.total_study_days = total
    return streak


class TestStreakRecordActivity:
    async def test_first_activity_starts_streak(self, mock_session):
        streak = _make_streak()
        mock_session.execute = AsyncMock(return_value=make_scalar_result(streak))
        mock_session.refresh = AsyncMock(return_value=None)

        repo = StreakRepository(mock_session)

        today = date.today()
        with patch("app.database.repositories.streak_repository.date") as mock_date:
            mock_date.today.return_value = today
            result = await repo.record_activity(user_id=1)

        assert result.current_streak == 1
        assert result.total_study_days == 1

    async def test_consecutive_day_increments_streak(self, mock_session):
        yesterday = date.today() - timedelta(days=1)
        streak = _make_streak(current=5, longest=7, last_date=yesterday, total=20)
        mock_session.execute = AsyncMock(return_value=make_scalar_result(streak))
        mock_session.refresh = AsyncMock(return_value=None)

        repo = StreakRepository(mock_session)

        today = date.today()
        with patch("app.database.repositories.streak_repository.date") as mock_date:
            mock_date.today.return_value = today
            result = await repo.record_activity(user_id=1)

        assert result.current_streak == 6
        assert result.total_study_days == 21

    async def test_same_day_does_not_change_streak(self, mock_session):
        today = date.today()
        streak = _make_streak(current=3, longest=7, last_date=today, total=10)
        mock_session.execute = AsyncMock(return_value=make_scalar_result(streak))

        repo = StreakRepository(mock_session)

        with patch("app.database.repositories.streak_repository.date") as mock_date:
            mock_date.today.return_value = today
            result = await repo.record_activity(user_id=1)

        # Already recorded today — no update, no flush
        assert result.current_streak == 3
        mock_session.flush.assert_not_called()

    async def test_gap_resets_streak_to_one(self, mock_session):
        two_days_ago = date.today() - timedelta(days=2)
        streak = _make_streak(current=10, longest=10, last_date=two_days_ago, total=15)
        mock_session.execute = AsyncMock(return_value=make_scalar_result(streak))
        mock_session.refresh = AsyncMock(return_value=None)

        repo = StreakRepository(mock_session)

        today = date.today()
        with patch("app.database.repositories.streak_repository.date") as mock_date:
            mock_date.today.return_value = today
            result = await repo.record_activity(user_id=1)

        assert result.current_streak == 1
        assert result.longest_streak == 10  # longest preserved

    async def test_longest_streak_updated(self, mock_session):
        yesterday = date.today() - timedelta(days=1)
        streak = _make_streak(current=9, longest=9, last_date=yesterday, total=30)
        mock_session.execute = AsyncMock(return_value=make_scalar_result(streak))
        mock_session.refresh = AsyncMock(return_value=None)

        repo = StreakRepository(mock_session)

        today = date.today()
        with patch("app.database.repositories.streak_repository.date") as mock_date:
            mock_date.today.return_value = today
            result = await repo.record_activity(user_id=1)

        assert result.current_streak == 10
        assert result.longest_streak == 10  # updated to new record
