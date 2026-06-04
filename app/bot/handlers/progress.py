from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.lesson_repository import LessonRepository
from app.database.repositories.streak_repository import StreakRepository
from app.database.repositories.test_repository import TestRepository
from app.database.repositories.vocabulary_repository import ReviewRepository, VocabularyRepository
from app.services.progress_service import ProgressService

logger = get_logger(__name__)
router = Router()


@router.message(Command("progress"))
@router.message(F.text == "📊 Прогрес")
async def cmd_progress(
    message: Message,
    user: User,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await state.clear()

    service = ProgressService(
        lesson_repo=LessonRepository(session),
        vocab_repo=VocabularyRepository(session),
        review_repo=ReviewRepository(session),
        test_repo=TestRepository(session),
        streak_repo=StreakRepository(session),
    )

    try:
        progress = await service.get_progress(user)
        text = service.format_progress_message(progress, user.first_name)
        await message.answer(text, parse_mode="Markdown")
    except Exception as e:
        logger.error("progress_fetch_failed", user_id=user.id, error=str(e))
        await message.answer("😔 Не вдалося завантажити прогрес. Спробуй ще раз!")
