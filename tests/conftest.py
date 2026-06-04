"""Shared fixtures for all tests."""
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.database.models.daily_streak import DailyStreak
from app.database.models.lesson import Lesson
from app.database.models.test_result import TestResult
from app.database.models.user import User
from app.database.models.vocabulary import Review, VocabularyWord


# ──────────────────────────────────────────────────────────────────────────────
# Session mock
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_session():
    session = AsyncMock()
    session.flush = AsyncMock(return_value=None)
    session.refresh = AsyncMock(return_value=None)
    session.delete = AsyncMock(return_value=None)
    session.add = MagicMock()
    return session


def make_scalar_result(value):
    """Helper: mock session.execute() result that returns a single value."""
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalar_one.return_value = value
    result.scalars.return_value.all.return_value = value if isinstance(value, list) else [value]
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Model fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def sample_user() -> User:
    user = User()
    user.id = 1
    user.telegram_id = 123_456_789
    user.username = "test_user"
    user.first_name = "Іван"
    user.german_level = "A1"
    user.is_active = True
    user.is_admin = False
    user.notifications_enabled = True
    user.total_ai_requests = 0
    user.notification_time = None
    user.created_at = datetime.now(timezone.utc)
    user.updated_at = datetime.now(timezone.utc)
    return user


@pytest.fixture
def sample_lesson(sample_user: User) -> Lesson:
    lesson = Lesson()
    lesson.id = 1
    lesson.user_id = sample_user.id
    lesson.topic = "Артиклі der, die, das"
    lesson.level = "A1"
    lesson.content = "# Урок: Артиклі\n\nВ німецькій мові є три артиклі..."
    lesson.is_completed = False
    lesson.created_at = datetime.now(timezone.utc)
    lesson.updated_at = datetime.now(timezone.utc)
    return lesson


@pytest.fixture
def sample_word(sample_user: User) -> VocabularyWord:
    word = VocabularyWord()
    word.id = 1
    word.user_id = sample_user.id
    word.word = "das Haus"
    word.article = "das"
    word.plural = "die Häuser"
    word.transcription = "[haʊs]"
    word.translation = "будинок"
    word.example_de = "Das Haus ist groß."
    word.example_ua = "Будинок великий."
    word.word_type = "noun"
    word.topic = "Будинок"
    word.created_at = datetime.now(timezone.utc)
    word.updated_at = datetime.now(timezone.utc)
    return word


@pytest.fixture
def sample_review(sample_user: User, sample_word: VocabularyWord) -> Review:
    review = Review()
    review.id = 1
    review.user_id = sample_user.id
    review.word_id = sample_word.id
    review.word = sample_word
    review.next_review = datetime.now(timezone.utc)
    review.interval = 1
    review.repetitions = 0
    review.ease_factor = 2.5
    review.success_rate = 0.0
    review.total_reviews = 0
    review.last_reviewed_at = None
    review.created_at = datetime.now(timezone.utc)
    review.updated_at = datetime.now(timezone.utc)
    return review


@pytest.fixture
def sample_streak(sample_user: User) -> DailyStreak:
    streak = DailyStreak()
    streak.id = 1
    streak.user_id = sample_user.id
    streak.current_streak = 3
    streak.longest_streak = 7
    streak.last_activity_date = None
    streak.total_study_days = 10
    streak.created_at = datetime.now(timezone.utc)
    streak.updated_at = datetime.now(timezone.utc)
    return streak


# ──────────────────────────────────────────────────────────────────────────────
# Service mocks
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_ai_service():
    from app.services.ai_service import GeneratedTest, GeneratedVocabulary

    service = AsyncMock()
    service.answer_question = AsyncMock(
        return_value="📚 *ТЕОРІЯ*\nPerfekt утворюється за допомогою haben/sein + Partizip II."
    )
    service.generate_lesson = AsyncMock(
        return_value=("Артиклі der, die, das", "# Урок\n\nАртиклі в німецькій мові...")
    )
    service.generate_test = AsyncMock(
        return_value=GeneratedTest(
            topic="Артиклі",
            level="A1",
            questions=[
                {
                    "id": 1,
                    "question": "Який артикль у слова 'Haus'?",
                    "options": {"A": "der", "B": "die", "C": "das", "D": "ein"},
                    "correct": "C",
                    "explanation": "Haus — середній рід, тому артикль 'das'.",
                }
            ],
        )
    )
    service.generate_vocabulary = AsyncMock(
        return_value=GeneratedVocabulary(
            topic="Будинок",
            level="A1",
            words=[
                {
                    "word": "das Haus",
                    "article": "das",
                    "plural": "die Häuser",
                    "transcription": "[haʊs]",
                    "translation": "будинок",
                    "example_de": "Das Haus ist groß.",
                    "example_ua": "Будинок великий.",
                    "word_type": "noun",
                }
            ],
        )
    )
    service.generate_daily_word = AsyncMock(
        return_value="🌟 *СЛОВО ДНЯ*\n\n🇩🇪 *das Haus* [haʊs]\n🇺🇦 *будинок*"
    )
    service.run_dialog = AsyncMock(
        return_value="Hallo! Wie geht es dir?\n\n✅ Чудово написано!"
    )
    return service


@pytest.fixture
def mock_bot():
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    bot.send_chat_action = AsyncMock()
    return bot
