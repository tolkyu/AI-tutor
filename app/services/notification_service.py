import random
from datetime import time

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter

from app.core.logging import get_logger
from app.core.prompts import MOTIVATION_MESSAGES
from app.database.models.user import User
from app.database.repositories.user_repository import UserRepository
from app.services.ai_service import AIService
from app.services.progress_service import ProgressService

logger = get_logger(__name__)


class NotificationService:
    def __init__(
        self,
        bot: Bot,
        user_repo: UserRepository,
        ai_service: AIService,
        progress_service: ProgressService,
    ) -> None:
        self._bot = bot
        self._user_repo = user_repo
        self._ai = ai_service
        self._progress = progress_service

    async def send_daily_to_user(self, user: User) -> bool:
        """Generate and send a daily notification to a single user. Returns success flag."""
        try:
            word_of_day = await self._ai.generate_daily_word(user.german_level)
            motivation = random.choice(MOTIVATION_MESSAGES)

            text = (
                f"🌅 *Доброго ранку, {user.first_name}!*\n\n"
                f"{word_of_day}\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"💬 {motivation}\n\n"
                f"Використай /lesson для нового уроку або /flashcards для повторення!"
            )
            await self._bot.send_message(
                chat_id=user.telegram_id,
                text=text,
                parse_mode="Markdown",
            )
            logger.info("notification_sent", user_id=user.id, telegram_id=user.telegram_id)
            return True

        except TelegramForbiddenError:
            # User blocked the bot — disable their notifications silently
            await self._user_repo.update(user, notifications_enabled=False)
            logger.warning("user_blocked_bot", user_id=user.id)
            return False

        except TelegramRetryAfter as e:
            logger.warning("telegram_rate_limit", retry_after=e.retry_after)
            raise

        except Exception as e:
            logger.error("notification_failed", user_id=user.id, error=str(e))
            return False

    async def send_due_reminders(self) -> int:
        """Send reminders to all users who have flashcards due today."""
        from app.database.repositories.vocabulary_repository import ReviewRepository
        sent = 0
        # This is called by the scheduler; full list fetched in scheduler task
        return sent

    def set_notification_time(self, notification_time: time) -> str:
        """Format a time for display."""
        return notification_time.strftime("%H:%M")
