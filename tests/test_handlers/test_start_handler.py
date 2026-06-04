"""Tests for /start handler and registration flow."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.bot.handlers.start import cmd_start, cb_select_level
from app.bot.states import Registration


def _make_message(text: str = "/start", user_id: int = 123):
    message = AsyncMock()
    message.text = text
    message.from_user = MagicMock()
    message.from_user.id = user_id
    message.from_user.first_name = "Іван"
    message.from_user.username = "test_user"
    message.chat.id = user_id
    message.answer = AsyncMock()
    message.bot = AsyncMock()
    return message


def _make_state(current_state=None, data=None):
    state = AsyncMock()
    state.get_state = AsyncMock(return_value=current_state)
    state.get_data = AsyncMock(return_value=data or {})
    state.set_state = AsyncMock()
    state.update_data = AsyncMock()
    state.clear = AsyncMock()
    return state


def _make_callback(level: str = "A1", user_id: int = 123):
    callback = AsyncMock()
    callback.from_user = MagicMock()
    callback.from_user.id = user_id
    callback.from_user.first_name = "Іван"
    callback.from_user.username = "test_user"
    callback.message = AsyncMock()
    callback.message.edit_text = AsyncMock()
    callback.message.answer = AsyncMock()
    callback.answer = AsyncMock()
    return callback


class TestCmdStart:
    async def test_existing_user_sees_main_menu(self, mock_session, sample_user):
        message = _make_message()
        state = _make_state()

        await cmd_start(
            message=message,
            session=mock_session,
            user=sample_user,
            state=state,
        )

        message.answer.assert_called_once()
        call_text = message.answer.call_args.args[0]
        assert "поверненням" in call_text.lower() or sample_user.first_name in call_text

    async def test_new_user_sees_level_selection(self, mock_session):
        message = _make_message()
        state = _make_state()

        await cmd_start(
            message=message,
            session=mock_session,
            user=None,  # new user
            state=state,
        )

        message.answer.assert_called_once()
        call_text = message.answer.call_args.args[0]
        assert "рівень" in call_text.lower() or "Вітаємо" in call_text

        # FSM state should be set
        state.set_state.assert_called_once_with(Registration.waiting_level)

    async def test_existing_user_state_cleared(self, mock_session, sample_user):
        message = _make_message()
        state = _make_state()

        await cmd_start(
            message=message,
            session=mock_session,
            user=sample_user,
            state=state,
        )

        state.clear.assert_called_once()


class TestCbSelectLevel:
    async def test_creates_user_with_selected_level(self, mock_session, sample_user):
        from app.bot.keyboards.inline import LevelCD

        callback = _make_callback(level="B1")
        callback_data = LevelCD(level="B1")
        state = _make_state()

        with patch(
            "app.bot.handlers.start.UserRepository"
        ) as MockRepo:
            mock_repo = AsyncMock()
            mock_repo.get_or_create = AsyncMock(return_value=(sample_user, True))
            mock_repo.update = AsyncMock(return_value=sample_user)
            MockRepo.return_value = mock_repo

            await cb_select_level(
                callback=callback,
                callback_data=callback_data,
                session=mock_session,
                state=state,
            )

        mock_repo.get_or_create.assert_called_once()
        mock_repo.update.assert_called_once()
        update_kwargs = mock_repo.update.call_args.kwargs
        assert update_kwargs["german_level"] == "B1"

    async def test_state_cleared_after_registration(self, mock_session, sample_user):
        from app.bot.keyboards.inline import LevelCD

        callback = _make_callback()
        callback_data = LevelCD(level="A2")
        state = _make_state()

        with patch("app.bot.handlers.start.UserRepository") as MockRepo:
            mock_repo = AsyncMock()
            mock_repo.get_or_create = AsyncMock(return_value=(sample_user, True))
            mock_repo.update = AsyncMock(return_value=sample_user)
            MockRepo.return_value = mock_repo

            await cb_select_level(
                callback=callback,
                callback_data=callback_data,
                session=mock_session,
                state=state,
            )

        state.clear.assert_called_once()
        callback.answer.assert_called_once()

    async def test_success_message_contains_level(self, mock_session, sample_user):
        from app.bot.keyboards.inline import LevelCD

        callback = _make_callback()
        callback_data = LevelCD(level="C1")
        state = _make_state()

        with patch("app.bot.handlers.start.UserRepository") as MockRepo:
            mock_repo = AsyncMock()
            mock_repo.get_or_create = AsyncMock(return_value=(sample_user, True))
            mock_repo.update = AsyncMock(return_value=sample_user)
            MockRepo.return_value = mock_repo

            await cb_select_level(
                callback=callback,
                callback_data=callback_data,
                session=mock_session,
                state=state,
            )

        edit_text = callback.message.edit_text.call_args.args[0]
        assert "C1" in edit_text
