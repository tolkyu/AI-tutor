from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.vocabulary_repository import ReviewRepository, VocabularyRepository
from app.services.ai_service import AIService
from app.services.vocabulary_service import VocabularyService

logger = get_logger(__name__)
router = Router()


def _format_words(words: list[dict], topic: str, level: str) -> str:
    lines = [f"📝 *Словник: {topic}* ({level})\n{'━' * 22}\n"]
    for i, w in enumerate(words, 1):
        article = f"{w.get('article', '')} " if w.get("article") else ""
        plural = f" | мн.: {w['plural']}" if w.get("plural") else ""
        transcription = f" [{w['transcription']}]" if w.get("transcription") else ""
        lines.append(
            f"*{i}. {article}{w['word']}*{transcription}{plural}\n"
            f"   🇺🇦 {w['translation']}\n"
            f"   _{w.get('example_de', '')}_ → {w.get('example_ua', '')}\n"
        )
    lines.append("━" * 22)
    lines.append("💡 Всі слова додано до твоїх карток! Використай /flashcards для повторення.")
    return "\n".join(lines)


@router.message(Command("vocabulary"))
@router.message(F.text == "📝 Словник")
async def cmd_vocabulary(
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

    wait_msg = await message.answer(
        f"📚 Генерую 20 слів для рівня *{user.german_level}*...",
        parse_mode="Markdown",
    )
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        vocab_repo = VocabularyRepository(session)
        review_repo = ReviewRepository(session)
        service = VocabularyService(vocab_repo, review_repo, ai_service)
        result = await service.generate_and_save(user)

        await wait_msg.delete()

        text = _format_words(result.words, result.topic, result.level)
        # Telegram limit is 4096; split if needed
        if len(text) > 4000:
            mid = len(result.words) // 2
            await message.answer(_format_words(result.words[:mid], result.topic, result.level), parse_mode="Markdown")
            await message.answer(_format_words(result.words[mid:], result.topic + " (продовження)", result.level), parse_mode="Markdown")
        else:
            await message.answer(text, parse_mode="Markdown")

    except Exception as e:
        logger.error("vocabulary_generation_failed", user_id=user.id, error=str(e))
        await wait_msg.edit_text("😔 Не вдалося згенерувати словник. Спробуй ще раз!")
