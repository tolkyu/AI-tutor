from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.states import Dialog, Flashcard, Registration, Test
from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.streak_repository import StreakRepository
from app.database.repositories.user_repository import UserRepository
from app.services.ai_service import AIService

logger = get_logger(__name__)
router = Router()

# Match text that looks like a question OR the explicit "Ask teacher" button
_QUESTION_FILTER = F.text & ~F.text.startswith("/")

_ACTIVE_STATES = (
    Dialog.active,
    Test.answering,
    Flashcard.reviewing,
    Registration.waiting_level,
)


@router.message(
    F.text == "❓ Запитати викладача",
    StateFilter(default_state),
)
async def cmd_ask_teacher(message: Message) -> None:
    await message.answer(
        "✏️ *Задай своє питання про німецьку мову!*\n\n"
        "Наприклад:\n"
        "• _Поясни різницю між haben та sein_\n"
        "• _Як правильно відмінювати der/die/das?_\n"
        "• _Що означає Konjunktiv II?_",
        parse_mode="Markdown",
    )


@router.message(
    _QUESTION_FILTER,
    StateFilter(default_state),
)
async def handle_question(
    message: Message,
    user: User,
    session: AsyncSession,
    ai_service: AIService,
    state: FSMContext,
    redis=None,
    ai_rate_key: str = "",
) -> None:
    from app.bot.middlewares.rate_limit import ai_rate_exceeded_reply, check_ai_rate_limit

    text = message.text or ""

    # Ignore main-menu buttons — they have their own handlers
    menu_buttons = {"📚 Урок", "📝 Словник", "💬 Діалог", "🧪 Тест", "🃏 Картки", "📊 Прогрес", "⚙️ Налаштування"}
    if text in menu_buttons:
        return

    if redis and not await check_ai_rate_limit(redis, ai_rate_key):
        await ai_rate_exceeded_reply(message)
        return

    wait_msg = await message.answer("🤔 Думаю над відповіддю...")
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        answer = await ai_service.answer_question(
            question=text,
            level=user.german_level,
            user_name=user.first_name,
        )

        user_repo = UserRepository(session)
        streak_repo = StreakRepository(session)
        await user_repo.increment_ai_requests(user)
        await streak_repo.record_activity(user.id)

        await wait_msg.delete()
        await message.answer(answer, parse_mode="Markdown")

    except Exception as e:
        logger.error("question_failed", user_id=user.id, error=str(e))
        await wait_msg.edit_text(
            "😔 Не вдалось обробити запитання. Спробуй ще раз або перефразуй питання."
        )
