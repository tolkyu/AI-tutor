from app.core.logging import get_logger
from app.database.models.lesson import Lesson
from app.database.models.user import User
from app.database.repositories.lesson_repository import LessonRepository
from app.services.ai_service import AIService

logger = get_logger(__name__)


class LessonService:
    def __init__(self, lesson_repo: LessonRepository, ai_service: AIService) -> None:
        self._repo = lesson_repo
        self._ai = ai_service

    async def generate_and_save(self, user: User, topic: str | None = None) -> Lesson:
        """Generate a lesson via AI and persist it."""
        logger.info("generating_lesson", user_id=user.id, level=user.german_level)
        topic, content = await self._ai.generate_lesson(
            level=user.german_level,
            topic=topic,
        )
        lesson = await self._repo.create(
            user_id=user.id,
            topic=topic,
            level=user.german_level,
            content=content,
        )
        logger.info("lesson_saved", lesson_id=lesson.id, topic=topic)
        return lesson

    async def complete_lesson(self, lesson_id: int) -> Lesson | None:
        lesson = await self._repo.get_by_id(lesson_id)
        if lesson and not lesson.is_completed:
            lesson = await self._repo.mark_completed(lesson)
        return lesson

    async def get_user_lessons(self, user_id: int, limit: int = 10) -> list[Lesson]:
        return await self._repo.get_user_lessons(user_id, limit=limit)

    async def get_completed_count(self, user_id: int) -> int:
        return await self._repo.get_completed_count(user_id)
