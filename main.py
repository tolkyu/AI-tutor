import asyncio
import signal
import sys

import redis.asyncio as aioredis
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import BotCommand

from app.bot.handlers import all_routers
from app.bot.middlewares import (
    AnalyticsMiddleware,
    AuthMiddleware,
    DBSessionMiddleware,
    RateLimitMiddleware,
)
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.database.session import AsyncSessionFactory, engine
from app.scheduler.tasks import setup_scheduler
from app.services.ai_service import AIService

setup_logging()
logger = get_logger(__name__)
settings = get_settings()


BOT_COMMANDS = [
    BotCommand(command="start", description="Головне меню"),
    BotCommand(command="lesson", description="Отримати урок"),
    BotCommand(command="vocabulary", description="Нові слова (20 штук)"),
    BotCommand(command="dialog", description="Розмовна практика"),
    BotCommand(command="test", description="Тест (10 питань)"),
    BotCommand(command="flashcards", description="Картки Spaced Repetition"),
    BotCommand(command="progress", description="Моя статистика"),
    BotCommand(command="settings", description="Налаштування"),
]


async def on_startup(bot: Bot) -> None:
    await bot.set_my_commands(BOT_COMMANDS)
    me = await bot.get_me()
    logger.info("bot_started", username=me.username, id=me.id)


async def on_shutdown(bot: Bot) -> None:
    logger.info("bot_stopping")
    await bot.session.close()
    await engine.dispose()
    logger.info("bot_stopped")


async def main() -> None:
    logger.info("initializing", model=settings.openai_model, debug=settings.debug)

    # ── Redis ───────────────────────────────────────────────────────────
    redis_client = aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=False,
    )

    # ── Bot & Dispatcher ────────────────────────────────────────────────
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
    )

    storage = RedisStorage.from_url(settings.redis_url)
    dp = Dispatcher(storage=storage)

    # ── Shared services (singleton per process) ─────────────────────────
    ai_service = AIService()
    dp["ai_service"] = ai_service

    # ── Middlewares (order matters: DB → Auth → RateLimit → Analytics) ──
    # DBSession on update level — sets data["session"] for all event types
    dp.update.outer_middleware(DBSessionMiddleware(AsyncSessionFactory))
    # Auth on message+callback level — event is Message/CallbackQuery, not Update
    dp.message.outer_middleware(AuthMiddleware())
    dp.callback_query.outer_middleware(AuthMiddleware())
    dp.message.outer_middleware(RateLimitMiddleware(redis_client))
    dp.message.outer_middleware(AnalyticsMiddleware())

    # ── Routers ─────────────────────────────────────────────────────────
    for router in all_routers:
        dp.include_router(router)

    # ── Lifecycle hooks ──────────────────────────────────────────────────
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # ── Scheduler ───────────────────────────────────────────────────────
    scheduler = setup_scheduler(
        bot=bot,
        session_factory=AsyncSessionFactory,
        ai_service=ai_service,
    )
    scheduler.start()

    # ── Graceful shutdown on SIGTERM (Docker stop) ──────────────────────
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(_shutdown(dp, scheduler)))

    logger.info("starting_polling")
    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types(),
            drop_pending_updates=True,
        )
    finally:
        scheduler.shutdown(wait=False)
        await redis_client.aclose()
        logger.info("polling_stopped")


async def _shutdown(dp: Dispatcher, scheduler) -> None:
    scheduler.shutdown(wait=False)
    await dp.stop_polling()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("bot_interrupted")
        sys.exit(0)
