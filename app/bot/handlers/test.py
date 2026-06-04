from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.inline import TestAnswerCD, test_options_kb
from app.bot.keyboards.reply import main_menu_kb
from app.bot.states import Test
from app.core.logging import get_logger
from app.database.models.user import User
from app.database.repositories.test_repository import TestRepository
from app.database.repositories.user_repository import UserRepository
from app.services.ai_service import AIService

logger = get_logger(__name__)
router = Router()


def _format_question(q: dict, idx: int, total: int) -> str:
    return (
        f"🧪 *Питання {idx + 1}/{total}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{q['question']}"
    )


def _format_results(topic: str, correct: int, total: int, answers: list[dict], questions: list[dict]) -> str:
    score = round(correct / total * 10, 1)
    pct = round(correct / total * 100)
    emoji = "🏆" if pct >= 80 else "👍" if pct >= 60 else "📚"

    lines = [
        f"{emoji} *Результати тесту*",
        f"Тема: {topic}",
        f"━━━━━━━━━━━━━━━━━━━━━",
        f"✅ Правильно: *{correct}/{total}* ({pct}%)",
        f"⭐ Бал: *{score}/10*",
        "",
        "📋 *Розбір помилок:*",
    ]

    has_errors = False
    for i, (ans, q) in enumerate(zip(answers, questions)):
        if not ans["is_correct"]:
            has_errors = True
            lines.append(
                f"\n❌ *Питання {i + 1}:* {q['question']}\n"
                f"   Ти обрав: {ans['chosen']} | Правильно: {ans['correct']}\n"
                f"   💡 {q.get('explanation', '')}"
            )

    if not has_errors:
        lines.append("\n🎉 Всі відповіді правильні! Відмінна робота!")

    return "\n".join(lines)


@router.message(Command("test"))
@router.message(F.text == "🧪 Тест")
async def cmd_test(
    message: Message,
    user: User,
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
        f"⏳ Генерую тест для рівня *{user.german_level}*...",
        parse_mode="Markdown",
    )
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        test = await ai_service.generate_test(user.german_level)

        if not test.questions:
            await wait_msg.edit_text("😔 Не вдалося згенерувати тест. Спробуй ще раз!")
            return

        await state.set_state(Test.answering)
        await state.update_data(
            questions=test.questions,
            topic=test.topic,
            current=0,
            answers=[],
            correct_count=0,
        )

        await wait_msg.delete()

        q = test.questions[0]
        await message.answer(
            _format_question(q, 0, len(test.questions)),
            reply_markup=test_options_kb(0, q["options"]),
            parse_mode="Markdown",
        )

    except Exception as e:
        logger.error("test_generation_failed", user_id=user.id, error=str(e))
        await wait_msg.edit_text("😔 Помилка генерації тесту. Спробуй ще раз!")


@router.callback_query(TestAnswerCD.filter(), Test.answering)
async def cb_test_answer(
    callback: CallbackQuery,
    callback_data: TestAnswerCD,
    user: User,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    questions: list[dict] = data["questions"]
    answers: list[dict] = data["answers"]
    current: int = data["current"]
    correct_count: int = data["correct_count"]
    topic: str = data["topic"]

    if callback_data.q_idx != current:
        await callback.answer("Це питання вже відповіли!")
        return

    q = questions[current]
    is_correct = callback_data.answer == q["correct"]
    if is_correct:
        correct_count += 1

    answers.append({
        "chosen": callback_data.answer,
        "correct": q["correct"],
        "is_correct": is_correct,
    })

    feedback = "✅ Правильно!" if is_correct else f"❌ Неправильно. Правильна відповідь: *{q['correct']}*"
    await callback.answer(feedback)

    next_idx = current + 1

    if next_idx >= len(questions):
        # Test finished
        await state.clear()

        score = round(correct_count / len(questions) * 10, 1)
        test_repo = TestRepository(session)
        await test_repo.create(
            user_id=user.id,
            topic=topic,
            level=user.german_level,
            total_questions=len(questions),
            correct_answers=correct_count,
            score=score,
            answers=answers,
        )

        if callback.message:
            await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(
            _format_results(topic, correct_count, len(questions), answers, questions),
            reply_markup=main_menu_kb(),
            parse_mode="Markdown",
        )
        return

    # Next question
    await state.update_data(current=next_idx, answers=answers, correct_count=correct_count)
    q_next = questions[next_idx]

    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)

    await callback.message.answer(
        _format_question(q_next, next_idx, len(questions)),
        reply_markup=test_options_kb(next_idx, q_next["options"]),
        parse_mode="Markdown",
    )
