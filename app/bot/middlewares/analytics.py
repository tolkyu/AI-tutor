import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from app.core.logging import get_logger

logger = get_logger(__name__)


class AnalyticsMiddleware(BaseMiddleware):
    """Log message metadata and measure handler execution time."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message):
            return await handler(event, data)

        user = data.get("user")
        uid = event.from_user.id if event.from_user else "anon"
        text_preview = (event.text or "")[:40]

        start = time.monotonic()
        try:
            result = await handler(event, data)
            elapsed = round((time.monotonic() - start) * 1000)
            logger.info(
                "message_handled",
                uid=uid,
                db_user_id=user.id if user else None,
                text=text_preview,
                elapsed_ms=elapsed,
            )
            return result
        except Exception as exc:
            elapsed = round((time.monotonic() - start) * 1000)
            logger.error(
                "message_handler_error",
                uid=uid,
                text=text_preview,
                elapsed_ms=elapsed,
                error=str(exc),
            )
            raise
