from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.inline import LessonDoneCD, lesson_done_kb
from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.lesson_repository import LessonRepository
from app.database.repositories.streak_repository import StreakRepository
from app.services.ai_service import AIService
from app.services.lesson_service import LessonService

logger = get_logger(__name__)
router = Router()


@router.message(Command("lesson"))
@router.message(F.text == "📚 Урок")
async def cmd_lesson(
    message: Message,
    user: User,
    session: AsyncSession,
    ai_service: AIService,
    state: FSMContext,
    redis=None,
    ai_rate_key: str = "",
) -> None:
    from app.bot.middlewares.rate_limit import ai_rate_exceeded_reply, check_ai_rate_limit

    await state.clear()

    if redis and not await check_ai_rate_limit(redis, ai_rate_key):
        await ai_rate_exceeded_reply(message)
        return

    wait_msg = await message.answer("⏳ Генерую урок для рівня *{}*...".format(user.german_level), parse_mode="Markdown")
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        lesson_repo = LessonRepository(session)
        service = LessonService(lesson_repo, ai_service)
        lesson = await service.generate_and_save(user)

        # Update streak
        streak_repo = StreakRepository(session)
        await streak_repo.record_activity(user.id)

        await wait_msg.delete()
        await message.answer(
            lesson.content,
            reply_markup=lesson_done_kb(lesson.id),
            parse_mode="Markdown",
        )
    except Exception as e:
        logger.error("lesson_generation_failed", user_id=user.id, error=str(e))
        await wait_msg.edit_text(
            "😔 Не вдалося згенерувати урок. Спробуй ще раз!\n"
            "Якщо проблема повторюється — зв'яжись з підтримкою."
        )


@router.callback_query(LessonDoneCD.filter())
async def cb_lesson_done(
    callback: CallbackQuery,
    callback_data: LessonDoneCD,
    session: AsyncSession,
    user: User,
) -> None:
    lesson_repo = LessonRepository(session)
    lesson = await lesson_repo.get_by_id(callback_data.lesson_id)

    if lesson and lesson.user_id == user.id and not lesson.is_completed:
        await lesson_repo.mark_completed(lesson)
        await callback.answer("🎉 Урок відмічено як завершений!")
        if callback.message:
            await callback.message.edit_reply_markup(reply_markup=None)
    else:
        await callback.answer("Урок вже відмічено! 👍")
