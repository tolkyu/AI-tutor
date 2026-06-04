"""Tests for /lesson handler."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.bot.handlers.lesson import cmd_lesson, cb_lesson_done
from app.bot.keyboards.inline import LessonDoneCD


def _make_message(user_id: int = 1):
    message = AsyncMock()
    message.from_user = MagicMock(id=user_id)
    message.chat.id = user_id
    message.answer = AsyncMock(return_value=AsyncMock())
    message.bot = AsyncMock()
    message.bot.send_chat_action = AsyncMock()
    return message


def _make_state():
    state = AsyncMock()
    state.clear = AsyncMock()
    return state


class TestCmdLesson:
    async def test_sends_lesson_content(self, sample_user, mock_ai_service, mock_session):
        message = _make_message()
        state = _make_state()

        wait_msg = AsyncMock()
        wait_msg.delete = AsyncMock()
        message.answer = AsyncMock(return_value=wait_msg)

        with (
            patch("app.bot.handlers.lesson.LessonRepository") as MockLessonRepo,
            patch("app.bot.handlers.lesson.LessonService") as MockLessonService,
            patch("app.bot.handlers.lesson.StreakRepository"),
        ):
            mock_service = AsyncMock()
            from app.database.models.lesson import Lesson
            lesson = Lesson()
            lesson.id = 42
            lesson.content = "# Урок\n\nПояснення артиклів..."
            lesson.is_completed = False
            mock_service.generate_and_save = AsyncMock(return_value=lesson)
            MockLessonService.return_value = mock_service

            await cmd_lesson(
                message=message,
                user=sample_user,
                session=mock_session,
                ai_service=mock_ai_service,
                state=state,
            )

        mock_service.generate_and_save.assert_called_once_with(sample_user)

    async def test_rate_limit_blocks_call(self, sample_user, mock_ai_service, mock_session):
        message = _make_message()
        state = _make_state()

        redis = AsyncMock()
        ai_rate_key = "rate:ai:1"

        with patch(
            "app.bot.handlers.lesson.check_ai_rate_limit", AsyncMock(return_value=False)
        ):
            await cmd_lesson(
                message=message,
                user=sample_user,
                session=mock_session,
                ai_service=mock_ai_service,
                state=state,
                redis=redis,
                ai_rate_key=ai_rate_key,
            )

        # Should not call AI
        mock_ai_service.generate_lesson.assert_not_called()

    async def test_ai_error_shows_user_message(self, sample_user, mock_ai_service, mock_session):
        message = _make_message()
        state = _make_state()

        wait_msg = AsyncMock()
        message.answer = AsyncMock(return_value=wait_msg)

        mock_ai_service.generate_lesson = AsyncMock(side_effect=Exception("OpenAI timeout"))

        with (
            patch("app.bot.handlers.lesson.LessonRepository"),
            patch("app.bot.handlers.lesson.LessonService") as MockLS,
            patch("app.bot.handlers.lesson.StreakRepository"),
        ):
            mock_service = AsyncMock()
            mock_service.generate_and_save = AsyncMock(side_effect=Exception("OpenAI timeout"))
            MockLS.return_value = mock_service

            await cmd_lesson(
                message=message,
                user=sample_user,
                session=mock_session,
                ai_service=mock_ai_service,
                state=state,
            )

        wait_msg.edit_text.assert_called_once()
        error_text = wait_msg.edit_text.call_args.args[0]
        assert "Не вдалося" in error_text or "помилка" in error_text.lower()


class TestCbLessonDone:
    async def test_marks_lesson_completed(self, mock_session, sample_user, sample_lesson):
        callback = AsyncMock()
        callback.message = AsyncMock()
        callback.answer = AsyncMock()
        callback_data = LessonDoneCD(lesson_id=sample_lesson.id)

        with patch("app.bot.handlers.lesson.LessonRepository") as MockRepo:
            mock_repo = AsyncMock()
            mock_repo.get_by_id = AsyncMock(return_value=sample_lesson)
            mock_repo.mark_completed = AsyncMock(return_value=sample_lesson)
            MockRepo.return_value = mock_repo

            await cb_lesson_done(
                callback=callback,
                callback_data=callback_data,
                session=mock_session,
                user=sample_user,
            )

        mock_repo.mark_completed.assert_called_once_with(sample_lesson)
        callback.answer.assert_called_once()

    async def test_already_completed_lesson(self, mock_session, sample_user, sample_lesson):
        sample_lesson.is_completed = True
        callback = AsyncMock()
        callback.answer = AsyncMock()
        callback_data = LessonDoneCD(lesson_id=sample_lesson.id)

        with patch("app.bot.handlers.lesson.LessonRepository") as MockRepo:
            mock_repo = AsyncMock()
            mock_repo.get_by_id = AsyncMock(return_value=sample_lesson)
            mock_repo.mark_completed = AsyncMock()
            MockRepo.return_value = mock_repo

            await cb_lesson_done(
                callback=callback,
                callback_data=callback_data,
                session=mock_session,
                user=sample_user,
            )

        mock_repo.mark_completed.assert_not_called()
