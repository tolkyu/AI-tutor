from datetime import date, timedelta

from sqlalchemy import select

from app.database.models.daily_streak import DailyStreak
from app.database.repositories.base import BaseRepository


class StreakRepository(BaseRepository[DailyStreak]):
    model = DailyStreak

    async def get_by_user_id(self, user_id: int) -> DailyStreak | None:
        result = await self.session.execute(
            select(DailyStreak).where(DailyStreak.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_or_create(self, user_id: int) -> DailyStreak:
        streak = await self.get_by_user_id(user_id)
        if not streak:
            streak = await self.create(user_id=user_id)
        return streak

    async def record_activity(self, user_id: int) -> DailyStreak:
        """Update streak for today's activity. Handles consecutive days logic."""
        streak = await self.get_or_create(user_id)
        today = date.today()

        if streak.last_activity_date == today:
            # Already recorded today — nothing to update
            return streak

        yesterday = today - timedelta(days=1)
        if streak.last_activity_date == yesterday:
            new_streak = streak.current_streak + 1
        else:
            new_streak = 1

        return await self.update(
            streak,
            current_streak=new_streak,
            longest_streak=max(streak.longest_streak, new_streak),
            last_activity_date=today,
            total_study_days=streak.total_study_days + 1,
        )
