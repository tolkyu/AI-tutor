from datetime import datetime, timezone

from sqlalchemy import func, select

from app.database.models.user import User
from app.database.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        telegram_id: int,
        first_name: str,
        username: str | None = None,
    ) -> tuple[User, bool]:
        user = await self.get_by_telegram_id(telegram_id)
        if user:
            return user, False
        user = await self.create(
            telegram_id=telegram_id,
            first_name=first_name,
            username=username,
        )
        return user, True

    async def get_active_users_today(self) -> int:
        """Count users who made at least one AI request today."""
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        result = await self.session.execute(
            select(func.count(User.id)).where(
                User.is_active == True,  # noqa: E712
                User.updated_at >= today_start,
            )
        )
        return result.scalar_one()

    async def get_users_with_notifications(self) -> list[User]:
        result = await self.session.execute(
            select(User).where(
                User.notifications_enabled == True,  # noqa: E712
                User.notification_time.is_not(None),
                User.is_active == True,  # noqa: E712
            )
        )
        return list(result.scalars().all())

    async def increment_ai_requests(self, user: User) -> User:
        return await self.update(user, total_ai_requests=user.total_ai_requests + 1)

    async def get_total_ai_requests(self) -> int:
        result = await self.session.execute(
            select(func.sum(User.total_ai_requests))
        )
        return result.scalar_one() or 0
