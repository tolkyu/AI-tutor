from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.bot.states import Registration
from app.core.logging import get_logger
from app.database.repositories.user_repository import UserRepository

logger = get_logger(__name__)


class AuthMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        # Extract telegram user from Message or CallbackQuery
        if isinstance(event, Message):
            tg_user = event.from_user
        elif isinstance(event, CallbackQuery):
            tg_user = event.from_user
        else:
            return await handler(event, data)

        if tg_user is None:
            return await handler(event, data)

        session = data["session"]
        repo = UserRepository(session)
        user = await repo.get_by_telegram_id(tg_user.id)

        if user is None:
            # For callbacks — allow through (registration flow uses callbacks)
            if isinstance(event, CallbackQuery):
                data["user"] = None
                return await handler(event, data)

            # For messages — only allow /start and registration state
            state: FSMContext = data.get("state")
            text = event.text or ""
            if text.startswith("/start") or (state and await state.get_state() in (
                Registration.waiting_level,
            )):
                data["user"] = None
                return await handler(event, data)

            await event.answer(
                "👋 Схоже, ти ще не зареєстрований!\n"
                "Натисни /start щоб розпочати.",
                parse_mode="Markdown",
            )
            return None

        data["user"] = user
        return await handler(event, data)
