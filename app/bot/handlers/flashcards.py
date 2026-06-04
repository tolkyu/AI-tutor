from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.inline import FlashcardFlipCD, FlashcardRateCD, flashcard_front_kb, flashcard_rate_kb
from app.bot.keyboards.reply import main_menu_kb
from app.bot.states import Flashcard
from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.vocabulary_repository import ReviewRepository, VocabularyRepository
from app.services.vocabulary_service import VocabularyService

logger = get_logger(__name__)
router = Router()


def _card_front_text(word_data: dict, idx: int, total: int) -> str:
    article = f"{word_data['article']} " if word_data.get("article") else ""
    transcription = f" [{word_data['transcription']}]" if word_data.get("transcription") else ""
    return (
        f"🃏 *Картка {idx + 1}/{total}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🇩🇪 *{article}{word_data['word']}*{transcription}\n\n"
        f"_Пригадай переклад і натисни кнопку нижче_"
    )


def _card_back_text(word_data: dict, idx: int, total: int) -> str:
    article = f"{word_data['article']} " if word_data.get("article") else ""
    transcription = f" [{word_data['transcription']}]" if word_data.get("transcription") else ""
    return (
        f"🃏 *Картка {idx + 1}/{total}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🇩🇪 *{article}{word_data['word']}*{transcription}\n"
        f"🇺🇦 *{word_data['translation']}*\n\n"
        f"_{word_data.get('example_de', '')}_\n"
        f"→ {word_data.get('example_ua', '')}\n\n"
        f"*Як ти згадав це слово?*"
    )


@router.message(Command("flashcards"))
@router.message(F.text == "🃏 Картки")
async def cmd_flashcards(
    message: Message,
    user: User,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await state.clear()

    review_repo = ReviewRepository(session)
    vocab_repo = VocabularyRepository(session)
    service = VocabularyService(vocab_repo, review_repo, None)  # type: ignore[arg-type]

    due_cards = await service.get_due_flashcards(user.id, limit=20)

    if not due_cards:
        total = await service.get_total_words_count(user.id)
        if total == 0:
            await message.answer(
                "📭 У тебе ще немає карток!\n\n"
                "Використай /vocabulary щоб додати нові слова.",
                reply_markup=main_menu_kb(),
            )
        else:
            await message.answer(
                "✅ *Молодець!* На сьогодні всі картки повторені.\n\n"
                f"Всього в колекції: *{total}* слів.\n"
                "Поверни завтра для нових повторень! 🌅",
                reply_markup=main_menu_kb(),
                parse_mode="Markdown",
            )
        return

    # Build lightweight card data list to store in FSM
    cards = []
    for review in due_cards:
        # Load word via relationship — already joined
        await session.refresh(review, ["word"])
        w = review.word
        cards.append({
            "review_id": review.id,
            "word": w.word,
            "article": w.article,
            "transcription": w.transcription,
            "translation": w.translation,
            "example_de": w.example_de,
            "example_ua": w.example_ua,
        })

    await state.set_state(Flashcard.reviewing)
    await state.update_data(cards=cards, current=0, correct=0, total=len(cards))

    await message.answer(
        f"🃏 *Повторення!* Сьогодні: *{len(cards)}* карток\n\n"
        "Побачиш слово → спробуй згадати → розкрий переклад → оціни себе.",
        parse_mode="Markdown",
    )

    card = cards[0]
    await message.answer(
        _card_front_text(card, 0, len(cards)),
        reply_markup=flashcard_front_kb(card["review_id"]),
        parse_mode="Markdown",
    )


@router.callback_query(FlashcardFlipCD.filter(), Flashcard.reviewing)
async def cb_flip_card(
    callback: CallbackQuery,
    callback_data: FlashcardFlipCD,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    cards: list[dict] = data["cards"]
    current: int = data["current"]
    card = cards[current]

    if card["review_id"] != callback_data.review_id:
        await callback.answer()
        return

    if callback.message:
        await callback.message.edit_text(
            _card_back_text(card, current, len(cards)),
            reply_markup=flashcard_rate_kb(card["review_id"]),
            parse_mode="Markdown",
        )
    await callback.answer()


@router.callback_query(FlashcardRateCD.filter(), Flashcard.reviewing)
async def cb_rate_card(
    callback: CallbackQuery,
    callback_data: FlashcardRateCD,
    user: User,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    cards: list[dict] = data["cards"]
    current: int = data["current"]
    correct: int = data["correct"]

    review_repo = ReviewRepository(session)
    vocab_repo = VocabularyRepository(session)
    service = VocabularyService(vocab_repo, review_repo, None)  # type: ignore[arg-type]

    review = await review_repo.get_by_id(callback_data.review_id)
    if review and review.user_id == user.id:
        await service.process_review(review, callback_data.quality)

    if callback_data.quality >= 3:
        correct += 1

    next_idx = current + 1

    if next_idx >= len(cards):
        # Session complete
        await state.clear()
        pct = round(correct / len(cards) * 100)
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(
            f"🎉 *Сесію завершено!*\n\n"
            f"Правильно: *{correct}/{len(cards)}* ({pct}%)\n\n"
            "Картки, які ти забував, повернуться раніше. "
            "Картки, які знаєш добре — через кілька днів. 📈",
            reply_markup=main_menu_kb(),
            parse_mode="Markdown",
        )
        await callback.answer("✅ Сесію завершено!")
        return

    await state.update_data(current=next_idx, correct=correct)
    next_card = cards[next_idx]

    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)

    await callback.message.answer(
        _card_front_text(next_card, next_idx, len(cards)),
        reply_markup=flashcard_front_kb(next_card["review_id"]),
        parse_mode="Markdown",
    )
    await callback.answer()
