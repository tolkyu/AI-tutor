from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.filters.admin import AdminFilter
from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.lesson_repository import LessonRepository
from app.database.repositories.test_repository import TestRepository
from app.database.repositories.user_repository import UserRepository

logger = get_logger(__name__)
router = Router()
router.message.filter(AdminFilter())


@router.message(Command("admin"))
async def cmd_admin(
    message: Message,
    user: User,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await state.clear()

    user_repo = UserRepository(session)
    lesson_repo = LessonRepository(session)
    test_repo = TestRepository(session)

    import asyncio
    total_users, active_today, total_ai_requests, total_lessons = await asyncio.gather(
        user_repo.count(),
        user_repo.get_active_users_today(),
        user_repo.get_total_ai_requests(),
        lesson_repo.count(),
    )

    await message.answer(
        f"🛠 *Адмін-панель*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Всього користувачів: *{total_users}*\n"
        f"✅ Активних сьогодні: *{active_today}*\n\n"
        f"🤖 Всього AI-запитів: *{total_ai_requests}*\n"
        f"📚 Уроків згенеровано: *{total_lessons}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━",
        parse_mode="Markdown",
    )
