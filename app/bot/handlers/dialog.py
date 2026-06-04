from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.reply import main_menu_kb, stop_dialog_kb
from app.bot.states import Dialog
from app.core.logging import get_logger
from app.core.prompts import DIALOG_STARTER_PROMPTS
from app.database.models.user import User
from app.database.repositories.streak_repository import StreakRepository
from app.services.ai_service import AIService

logger = get_logger(__name__)
router = Router()

_MAX_HISTORY = 20  # keep last N messages to avoid token overflow


@router.message(Command("dialog"))
@router.message(F.text == "💬 Діалог")
async def cmd_dialog(
    message: Message,
    user: User,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await state.clear()

    starters = DIALOG_STARTER_PROMPTS.get(user.german_level, DIALOG_STARTER_PROMPTS["A1"])
    starter_text = "\n".join(f"• {s}" for s in starters[:3])

    await message.answer(
        f"💬 *Режим діалогу активовано!*\n\n"
        f"Я граю роль носія мови. Спілкуємось тільки *по-німецьки*.\n"
        f"Після кожного твого повідомлення я виправлю помилки українською.\n\n"
        f"*Теми для початку ({user.german_level}):*\n{starter_text}\n\n"
        f"_Напиши перше повідомлення або натисни '🛑 Завершити діалог' для виходу._",
        reply_markup=stop_dialog_kb(),
        parse_mode="Markdown",
    )
    await state.set_state(Dialog.active)
    await state.update_data(history=[])


@router.message(F.text == "🛑 Завершити діалог", Dialog.active)
async def cmd_stop_dialog(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    history: list = data.get("history", [])
    message_count = len([m for m in history if m["role"] == "user"])

    await state.clear()
    await message.answer(
        f"✅ *Діалог завершено!*\n\n"
        f"Ти надіслав *{message_count}* повідомлень у цій сесії.\n"
        f"Продовжуй практикуватись — це ключ до успіху! 💪",
        reply_markup=main_menu_kb(),
        parse_mode="Markdown",
    )


@router.message(Dialog.active)
async def handle_dialog_message(
    message: Message,
    user: User,
    session: AsyncSession,
    ai_service: AIService,
    state: FSMContext,
    redis=None,
    ai_rate_key: str = "",
) -> None:
    from app.bot.middlewares.rate_limit import ai_rate_exceeded_reply, check_ai_rate_limit
    from app.database.repositories.user_repository import UserRepository

    if not message.text:
        return

    if redis and not await check_ai_rate_limit(redis, ai_rate_key):
        await ai_rate_exceeded_reply(message)
        return

    data = await state.get_data()
    history: list[dict] = data.get("history", [])

    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        response = await ai_service.run_dialog(
            user_name=user.first_name,
            level=user.german_level,
            history=history[-_MAX_HISTORY:],
            user_message=message.text,
        )

        # Append to history
        history.append({"role": "user", "content": message.text})
        history.append({"role": "assistant", "content": response})
        await state.update_data(history=history[-_MAX_HISTORY:])

        # Update streak & AI counter
        user_repo = UserRepository(session)
        streak_repo = StreakRepository(session)
        await user_repo.increment_ai_requests(user)
        await streak_repo.record_activity(user.id)

        await message.answer(response, parse_mode="Markdown")

    except Exception as e:
        logger.error("dialog_failed", user_id=user.id, error=str(e))
        await message.answer("😔 Помилка AI. Спробуй ще раз або /start для перезапуску.")
