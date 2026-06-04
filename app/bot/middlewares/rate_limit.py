from collections.abc import Awaitable, Callable
from typing import Any

import redis.asyncio as aioredis
from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

_MSG_KEY = "rate:msg:{uid}"
_AI_KEY = "rate:ai:{uid}"


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, redis_client: aioredis.Redis) -> None:
        self.redis = redis_client

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or event.from_user is None:
            return await handler(event, data)

        uid = event.from_user.id
        msg_key = _MSG_KEY.format(uid=uid)

        # Per-minute message rate limit
        count = await self.redis.incr(msg_key)
        if count == 1:
            await self.redis.expire(msg_key, 60)

        if count > settings.rate_limit_messages_per_minute:
            await event.answer("⏳ Забагато повідомлень. Зачекай хвилинку.")
            return None

        # Pass AI rate limiter via data so handlers can check before calling AI
        data["redis"] = self.redis
        data["ai_rate_key"] = _AI_KEY.format(uid=uid)
        return await handler(event, data)


async def check_ai_rate_limit(redis: aioredis.Redis, ai_rate_key: str) -> bool:
    """Returns True if the user is within the AI hourly limit."""
    count = await redis.incr(ai_rate_key)
    if count == 1:
        await redis.expire(ai_rate_key, 3600)
    return count <= settings.rate_limit_ai_per_hour


async def ai_rate_exceeded_reply(message: Message) -> None:
    await message.answer(
        f"⚠️ Ти вичерпав ліміт AI-запитів ({settings.rate_limit_ai_per_hour} на годину).\n"
        "Спробуй через деякий час! ⏰"
    )
