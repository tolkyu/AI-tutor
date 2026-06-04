from datetime import datetime, timezone

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.repositories.user_repository import UserRepository
from app.services.ai_service import AIService
from app.services.notification_service import NotificationService

logger = get_logger(__name__)
settings = get_settings()


async def send_daily_notifications(
    bot: Bot,
    session_factory: async_sessionmaker[AsyncSession],
    ai_service: AIService,
) -> None:
    """
    Runs every minute. Finds users whose notification_time matches current HH:MM
    and sends them a daily word + motivation message.
    """
    now = datetime.now(timezone.utc)
    # Use Kyiv time for matching user preferences
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(settings.timezone)
    local_now = now.astimezone(tz)
    current_h, current_m = local_now.hour, local_now.minute

    async with session_factory() as session:
        user_repo = UserRepository(session)
        users = await user_repo.get_users_with_notifications()

    matching = [
        u for u in users
        if u.notification_time is not None
        and u.notification_time.hour == current_h
        and u.notification_time.minute == current_m
    ]

    if not matching:
        return

    logger.info("sending_daily_notifications", count=len(matching), time=f"{current_h:02d}:{current_m:02d}")

    sent = failed = 0
    for user in matching:
        async with session_factory() as session:
            user_repo = UserRepository(session)
            from app.database.repositories.lesson_repository import LessonRepository
            from app.database.repositories.streak_repository import StreakRepository
            from app.database.repositories.test_repository import TestRepository
            from app.database.repositories.vocabulary_repository import ReviewRepository, VocabularyRepository
            from app.services.progress_service import ProgressService

            progress_service = ProgressService(
                lesson_repo=LessonRepository(session),
                vocab_repo=VocabularyRepository(session),
                review_repo=ReviewRepository(session),
                test_repo=TestRepository(session),
                streak_repo=StreakRepository(session),
            )
            notification_service = NotificationService(
                bot=bot,
                user_repo=user_repo,
                ai_service=ai_service,
                progress_service=progress_service,
            )
            success = await notification_service.send_daily_to_user(user)
            if success:
                sent += 1
            else:
                failed += 1

    logger.info("daily_notifications_done", sent=sent, failed=failed)


def setup_scheduler(
    bot: Bot,
    session_factory: async_sessionmaker[AsyncSession],
    ai_service: AIService,
) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=settings.timezone)

    scheduler.add_job(
        send_daily_notifications,
        trigger="cron",
        minute="*",          # check every minute
        kwargs={
            "bot": bot,
            "session_factory": session_factory,
            "ai_service": ai_service,
        },
        id="daily_notifications",
        replace_existing=True,
        max_instances=1,     # never overlap
    )

    logger.info("scheduler_configured", jobs=len(scheduler.get_jobs()))
    return scheduler
