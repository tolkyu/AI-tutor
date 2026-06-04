from sqlalchemy import func, select

from app.database.models.lesson import Lesson
from app.database.repositories.base import BaseRepository


class LessonRepository(BaseRepository[Lesson]):
    model = Lesson

    async def get_user_lessons(self, user_id: int, limit: int = 10) -> list[Lesson]:
        result = await self.session.execute(
            select(Lesson)
            .where(Lesson.user_id == user_id)
            .order_by(Lesson.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_completed_count(self, user_id: int) -> int:
        result = await self.session.execute(
            select(func.count(Lesson.id)).where(
                Lesson.user_id == user_id,
                Lesson.is_completed == True,  # noqa: E712
            )
        )
        return result.scalar_one()

    async def mark_completed(self, lesson: Lesson) -> Lesson:
        return await self.update(lesson, is_completed=True)

    async def topic_already_studied(self, user_id: int, topic: str) -> bool:
        result = await self.session.execute(
            select(Lesson.id).where(
                Lesson.user_id == user_id,
                Lesson.topic == topic,
            ).limit(1)
        )
        return result.scalar_one_or_none() is not None
