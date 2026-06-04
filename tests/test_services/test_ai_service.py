"""Tests for AIService — OpenAI integration with retry and JSON parsing."""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.ai_service import AIService


def _make_openai_response(content: str):
    """Build a minimal mock of openai ChatCompletion response."""
    choice = MagicMock()
    choice.message.content = content
    response = MagicMock()
    response.choices = [choice]
    response.usage.total_tokens = 100
    return response


class TestAnswerQuestion:
    async def test_returns_ai_response(self):
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response("📚 *ТЕОРІЯ*\nPerfekt...")
        )

        result = await service.answer_question(
            question="Як утворюється Perfekt?",
            level="A1",
            user_name="Іван",
        )

        assert "ТЕОРІЯ" in result or "Perfekt" in result

    async def test_calls_openai_with_system_prompt(self):
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response("відповідь")
        )

        await service.answer_question("питання", level="B1", user_name="Марія")

        call_args = service._client.chat.completions.create.call_args
        messages = call_args.kwargs["messages"]
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"


class TestGenerateLesson:
    async def test_returns_topic_and_content(self):
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response("# Урок\n\nПояснення...")
        )

        topic, content = await service.generate_lesson(level="A1", topic="Артиклі")

        assert topic == "Артиклі"
        assert "Урок" in content or len(content) > 0

    async def test_picks_random_topic_when_none(self):
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response("урок...")
        )

        topic, _ = await service.generate_lesson(level="A1", topic=None)

        from app.core.prompts import LESSON_TOPICS
        assert topic in LESSON_TOPICS["A1"]


class TestGenerateTest:
    async def test_parses_valid_json(self):
        test_data = {
            "topic": "Артиклі",
            "level": "A1",
            "questions": [
                {
                    "id": 1,
                    "question": "Який артикль у 'Haus'?",
                    "options": {"A": "der", "B": "die", "C": "das", "D": "ein"},
                    "correct": "C",
                    "explanation": "Haus — середній рід.",
                }
            ],
        }
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response(json.dumps(test_data))
        )

        result = await service.generate_test(level="A1")

        assert result.topic == "Артиклі"
        assert len(result.questions) == 1
        assert result.questions[0]["correct"] == "C"

    async def test_raises_on_invalid_json(self):
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response("це не JSON {{{{")
        )

        with pytest.raises(ValueError, match="некоректний JSON"):
            await service.generate_test(level="A1")


class TestGenerateVocabulary:
    async def test_parses_valid_json(self):
        vocab_data = {
            "topic": "Будинок",
            "level": "A1",
            "words": [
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
        }
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response(json.dumps(vocab_data))
        )

        result = await service.generate_vocabulary(level="A1", topic="Будинок")

        assert result.topic == "Будинок"
        assert result.words[0]["word"] == "das Haus"

    async def test_raises_on_invalid_json(self):
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response("broken json}")
        )

        with pytest.raises(ValueError, match="некоректний JSON"):
            await service.generate_vocabulary(level="A1")


class TestRunDialog:
    async def test_sends_history_to_openai(self):
        service = AIService.__new__(AIService)
        service._client = AsyncMock()
        service._client.chat.completions.create = AsyncMock(
            return_value=_make_openai_response("Guten Tag!")
        )

        history = [
            {"role": "user", "content": "Hallo"},
            {"role": "assistant", "content": "Hallo! Wie geht es?"},
        ]
        await service.run_dialog(
            user_name="Іван",
            level="A1",
            history=history,
            user_message="Gut, danke!",
        )

        call_args = service._client.chat.completions.create.call_args
        messages = call_args.kwargs["messages"]
        # system + 2 history + 1 new user message
        assert len(messages) == 4
        assert messages[-1]["content"] == "Gut, danke!"
