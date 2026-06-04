from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.core.config import get_settings

settings = get_settings()


# ──────────────────────────────────────────────
# CallbackData schemas
# ──────────────────────────────────────────────

class LevelCD(CallbackData, prefix="lvl"):
    level: str


class LessonDoneCD(CallbackData, prefix="ldone"):
    lesson_id: int


class TestAnswerCD(CallbackData, prefix="tans"):
    q_idx: int
    answer: str


class FlashcardFlipCD(CallbackData, prefix="fcflip"):
    review_id: int


class FlashcardRateCD(CallbackData, prefix="fcrate"):
    review_id: int
    quality: int   # 0, 3, or 5


class NotifyTimeCD(CallbackData, prefix="ntime"):
    hour: int
    minute: int


class NotifyOffCD(CallbackData, prefix="noff"):
    pass


class AdminActionCD(CallbackData, prefix="adm"):
    action: str


# ──────────────────────────────────────────────
# Keyboard factories
# ──────────────────────────────────────────────

def level_selection_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for level in settings.german_levels:
        labels = {"A1": "🟢 A1", "A2": "🟡 A2", "B1": "🟠 B1", "B2": "🔴 B2", "C1": "🟣 C1"}
        builder.button(text=labels[level], callback_data=LevelCD(level=level))
    builder.adjust(3, 2)
    return builder.as_markup()


def change_level_kb(current: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for level in settings.german_levels:
        label = f"✅ {level}" if level == current else level
        builder.button(text=label, callback_data=LevelCD(level=level))
    builder.adjust(3, 2)
    return builder.as_markup()


def lesson_done_kb(lesson_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Урок завершено", callback_data=LessonDoneCD(lesson_id=lesson_id))
    return builder.as_markup()


def test_options_kb(q_idx: int, options: dict[str, str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for letter, text in options.items():
        builder.button(
            text=f"{letter}. {text}",
            callback_data=TestAnswerCD(q_idx=q_idx, answer=letter),
        )
    builder.adjust(1)
    return builder.as_markup()


def flashcard_front_kb(review_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="👁 Показати переклад", callback_data=FlashcardFlipCD(review_id=review_id))
    return builder.as_markup()


def flashcard_rate_kb(review_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Не знаю", callback_data=FlashcardRateCD(review_id=review_id, quality=0))
    builder.button(text="😕 Важко", callback_data=FlashcardRateCD(review_id=review_id, quality=3))
    builder.button(text="✅ Легко", callback_data=FlashcardRateCD(review_id=review_id, quality=5))
    builder.adjust(3)
    return builder.as_markup()


def notification_time_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    times = [(7, 0), (8, 0), (9, 0), (18, 0), (19, 0), (20, 0)]
    for h, m in times:
        builder.button(
            text=f"{h:02d}:{m:02d}",
            callback_data=NotifyTimeCD(hour=h, minute=m),
        )
    builder.button(text="🔕 Вимкнути", callback_data=NotifyOffCD())
    builder.adjust(3, 3, 1)
    return builder.as_markup()
