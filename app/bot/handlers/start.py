from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.inline import LevelCD, level_selection_kb
from app.bot.keyboards.reply import main_menu_kb
from app.bot.states import Registration, UserSettings
from app.core.config import get_settings
from app.database.models.user import User
from app.database.repositories.user_repository import UserRepository

router = Router()
settings = get_settings()

_WELCOME_NEW = (
    "👋 *Вітаємо у боті для вивчення німецької мови!*\n\n"
    "Я — твій персональний AI-викладач, який:\n"
    "• 📚 Створює уроки під твій рівень\n"
    "• 💬 Практикує діалог\n"
    "• 🧪 Генерує тести та словник\n"
    "• 🃏 Нагадує слова за системою Spaced Repetition\n\n"
    "*Який у тебе зараз рівень німецької?*"
)

_WELCOME_BACK = (
    "👋 З поверненням, *{name}*!\n\n"
    "Рівень: *{level}* | Обери що робимо сьогодні 👇"
)


@router.message(Command("start"))
async def cmd_start(message: Message, session: AsyncSession, user: User | None, state: FSMContext) -> None:
    await state.clear()

    if user is not None:
        await message.answer(
            _WELCOME_BACK.format(name=user.first_name, level=user.german_level),
            reply_markup=main_menu_kb(),
            parse_mode="Markdown",
        )
        return

    await message.answer(_WELCOME_NEW, reply_markup=level_selection_kb(), parse_mode="Markdown")
    await state.set_state(Registration.waiting_level)


@router.callback_query(LevelCD.filter(), Registration.waiting_level)
async def cb_select_level(
    callback: CallbackQuery,
    callback_data: LevelCD,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    if callback.from_user is None or callback.message is None:
        return

    repo = UserRepository(session)
    user, _ = await repo.get_or_create(
        telegram_id=callback.from_user.id,
        first_name=callback.from_user.first_name or "Студент",
        username=callback.from_user.username,
    )
    await repo.update(user, german_level=callback_data.level)
    await state.clear()

    await callback.message.edit_text(
        f"✅ *Чудово!* Рівень *{callback_data.level}* збережено.\n\n"
        f"Привіт, *{user.first_name}*! Я готовий навчати. "
        "Обери команду з меню 👇",
        parse_mode="Markdown",
    )
    await callback.message.answer("Головне меню:", reply_markup=main_menu_kb())
    await callback.answer()


@router.message(Command("settings"))
@router.message(F.text == "⚙️ Налаштування")
async def cmd_settings(message: Message, user: User, state: FSMContext) -> None:
    from app.bot.keyboards.inline import change_level_kb, notification_time_kb

    await state.clear()
    await message.answer(
        f"⚙️ *Налаштування*\n\n"
        f"Поточний рівень: *{user.german_level}*\n\n"
        "Змінити рівень:",
        reply_markup=change_level_kb(user.german_level),
        parse_mode="Markdown",
    )
    await message.answer(
        "🔔 Щоденне нагадування — обери зручний час:",
        reply_markup=notification_time_kb(),
    )


@router.callback_query(LevelCD.filter())
async def cb_change_level(
    callback: CallbackQuery,
    callback_data: LevelCD,
    session: AsyncSession,
    user: User,
) -> None:
    repo = UserRepository(session)
    await repo.update(user, german_level=callback_data.level)
    await callback.answer(f"✅ Рівень змінено на {callback_data.level}!")
    if callback.message:
        from app.bot.keyboards.inline import change_level_kb
        await callback.message.edit_reply_markup(
            reply_markup=change_level_kb(callback_data.level)
        )


@router.callback_query(F.data.startswith("ntime:"))
async def cb_set_notification(
    callback: CallbackQuery,
    session: AsyncSession,
    user: User,
) -> None:
    from app.bot.keyboards.inline import NotifyTimeCD
    from datetime import time

    data = callback.data or ""
    parts = data.split(":") if data else []
    if len(parts) == 3:
        _, hour, minute = parts
        t = time(int(hour), int(minute))
        repo = UserRepository(session)
        await repo.update(user, notification_time=t, notifications_enabled=True)
        await callback.answer(f"✅ Нагадування встановлено на {int(hour):02d}:{int(minute):02d}!")


@router.callback_query(F.data == "noff:")
async def cb_disable_notification(
    callback: CallbackQuery,
    session: AsyncSession,
    user: User,
) -> None:
    repo = UserRepository(session)
    await repo.update(user, notifications_enabled=False)
    await callback.answer("🔕 Сповіщення вимкнено.")
