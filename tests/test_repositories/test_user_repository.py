"""Tests for UserRepository."""
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.database.models.user import User
from app.database.repositories.user_repository import UserRepository
from tests.conftest import make_scalar_result


class TestUserRepositoryGetByTelegramId:
    async def test_returns_user_when_found(self, mock_session, sample_user):
        mock_session.execute = AsyncMock(return_value=make_scalar_result(sample_user))
        repo = UserRepository(mock_session)

        result = await repo.get_by_telegram_id(123_456_789)

        assert result is sample_user
        mock_session.execute.assert_called_once()

    async def test_returns_none_when_not_found(self, mock_session):
        mock_session.execute = AsyncMock(return_value=make_scalar_result(None))
        repo = UserRepository(mock_session)

        result = await repo.get_by_telegram_id(999_999_999)

        assert result is None


class TestUserRepositoryGetOrCreate:
    async def test_returns_existing_user(self, mock_session, sample_user):
        mock_session.execute = AsyncMock(return_value=make_scalar_result(sample_user))
        repo = UserRepository(mock_session)

        user, created = await repo.get_or_create(
            telegram_id=sample_user.telegram_id,
            first_name="Іван",
        )

        assert user is sample_user
        assert created is False

    async def test_creates_new_user(self, mock_session):
        # First call: not found; subsequent calls from create/refresh
        mock_session.execute = AsyncMock(return_value=make_scalar_result(None))

        created_user = User()
        created_user.id = 2
        created_user.telegram_id = 555_000_000
        created_user.first_name = "Марія"
        created_user.german_level = "A1"
        mock_session.refresh = AsyncMock(side_effect=lambda obj, *a, **kw: setattr(obj, "id", 2) or None)

        repo = UserRepository(mock_session)
        user, created = await repo.get_or_create(
            telegram_id=555_000_000,
            first_name="Марія",
        )

        assert created is True
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()


class TestUserRepositoryIncrementAI:
    async def test_increments_counter(self, mock_session, sample_user):
        sample_user.total_ai_requests = 5
        mock_session.refresh = AsyncMock(return_value=None)

        repo = UserRepository(mock_session)
        updated = await repo.increment_ai_requests(sample_user)

        assert updated.total_ai_requests == 6


class TestUserRepositoryGetActiveToday:
    async def test_returns_count(self, mock_session):
        mock_session.execute = AsyncMock(return_value=make_scalar_result(42))
        repo = UserRepository(mock_session)

        count = await repo.get_active_users_today()

        assert count == 42


class TestUserRepositoryGetTotalAIRequests:
    async def test_returns_sum(self, mock_session):
        mock_session.execute = AsyncMock(return_value=make_scalar_result(1337))
        repo = UserRepository(mock_session)

        total = await repo.get_total_ai_requests()

        assert total == 1337

    async def test_returns_zero_when_null(self, mock_session):
        mock_session.execute = AsyncMock(return_value=make_scalar_result(None))
        repo = UserRepository(mock_session)

        total = await repo.get_total_ai_requests()

        assert total == 0
