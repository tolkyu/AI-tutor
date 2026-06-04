import json
import random
from dataclasses import dataclass

from openai import AsyncOpenAI
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.prompts import (
    DAILY_WORD_PROMPT,
    DIALOG_SYSTEM_PROMPT,
    LESSON_SYSTEM_PROMPT,
    LESSON_TOPICS,
    MOTIVATION_MESSAGES,
    TEACHER_SYSTEM_PROMPT,
    TEST_SYSTEM_PROMPT,
    VOCABULARY_SYSTEM_PROMPT,
    VOCABULARY_TOPICS,
)

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class GeneratedTest:
    topic: str
    level: str
    questions: list[dict]


@dataclass
class GeneratedVocabulary:
    topic: str
    level: str
    words: list[dict]


class AIService:
    def __init__(self) -> None:
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @retry(
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def _chat(
        self,
        system: str,
        user_message: str,
        temperature: float | None = None,
        response_format: str = "text",
    ) -> str:
        kwargs: dict = {
            "model": settings.openai_model,
            "max_tokens": settings.openai_max_tokens,
            "temperature": temperature if temperature is not None else settings.openai_temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_message},
            ],
        }
        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}

        response = await self._client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content or ""
        logger.debug("ai_response", tokens=response.usage.total_tokens if response.usage else 0)
        return content

    async def _chat_stream(
        self,
        system: str,
        messages: list[dict],
        temperature: float | None = None,
    ):
        """Yields text chunks for streaming responses."""
        async with self._client.chat.completions.stream(
            model=settings.openai_model,
            max_tokens=settings.openai_max_tokens,
            temperature=temperature if temperature is not None else settings.openai_temperature,
            messages=[{"role": "system", "content": system}, *messages],
        ) as stream:
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def answer_question(self, question: str, level: str, user_name: str) -> str:
        """Answer a free-form grammar/vocabulary question in Ukrainian."""
        system = TEACHER_SYSTEM_PROMPT.format(level=level)
        prompt = (
            f"Студент {user_name} (рівень {level}) запитує:\n\n{question}\n\n"
            "Дай розгорнуту відповідь за форматом промпту."
        )
        logger.info("answer_question", level=level)
        return await self._chat(system, prompt)

    async def generate_lesson(self, level: str, topic: str | None = None) -> tuple[str, str]:
        """Generate a full lesson. Returns (topic, content)."""
        if not topic:
            available = LESSON_TOPICS.get(level, LESSON_TOPICS["A1"])
            topic = random.choice(available)

        system = LESSON_SYSTEM_PROMPT.format(level=level, topic=topic)
        prompt = (
            f"Створи повний структурований урок на тему '{topic}' для рівня {level}. "
            "Суворо дотримуйся формату з промпту."
        )
        logger.info("generate_lesson", level=level, topic=topic)
        content = await self._chat(system, prompt, temperature=0.6)
        return topic, content

    async def generate_test(self, level: str) -> GeneratedTest:
        """Generate a 10-question multiple-choice test. Returns structured data."""
        system = TEST_SYSTEM_PROMPT.format(level=level)
        prompt = (
            f"Створи тест з 10 питань для рівня {level}. "
            "Поверни ТІЛЬКИ валідний JSON відповідно до формату."
        )
        logger.info("generate_test", level=level)
        raw = await self._chat(system, prompt, temperature=0.5, response_format="json")

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            logger.error("test_json_parse_error", error=str(e), raw=raw[:200])
            raise ValueError("AI повернув некоректний JSON для тесту") from e

        return GeneratedTest(
            topic=data.get("topic", f"Тест рівень {level}"),
            level=level,
            questions=data.get("questions", []),
        )

    async def generate_vocabulary(
        self, level: str, topic: str | None = None
    ) -> GeneratedVocabulary:
        """Generate 20 vocabulary words with metadata."""
        if not topic:
            available = VOCABULARY_TOPICS.get(level, VOCABULARY_TOPICS["A1"])
            topic = random.choice(available)

        system = VOCABULARY_SYSTEM_PROMPT.format(level=level, topic=topic)
        prompt = (
            f"Згенеруй 20 слів на тему '{topic}' для рівня {level}. "
            "Поверни ТІЛЬКИ валідний JSON відповідно до формату."
        )
        logger.info("generate_vocabulary", level=level, topic=topic)
        raw = await self._chat(system, prompt, temperature=0.5, response_format="json")

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            logger.error("vocab_json_parse_error", error=str(e))
            raise ValueError("AI повернув некоректний JSON для словника") from e

        return GeneratedVocabulary(
            topic=topic,
            level=level,
            words=data.get("words", []),
        )

    async def run_dialog(
        self,
        user_name: str,
        level: str,
        history: list[dict],
        user_message: str,
    ) -> str:
        """Continue a dialog session. history is list of {role, content} dicts."""
        system = DIALOG_SYSTEM_PROMPT.format(name=user_name, level=level, correction_block="{correction_block}")
        messages = [*history, {"role": "user", "content": user_message}]

        logger.info("run_dialog", level=level, history_len=len(history))

        kwargs = {
            "model": settings.openai_model,
            "max_tokens": settings.openai_max_tokens,
            "temperature": 0.8,
            "messages": [{"role": "system", "content": system}, *messages],
        }
        response = await self._client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    async def generate_daily_word(self, level: str) -> str:
        """Generate a 'word of the day' notification message."""
        prompt = (
            f"Створи 'Слово дня' для студента рівня {level}. "
            "Обери цікаве, практичне слово. Дотримуйся формату промпту точно."
        )
        motivation = random.choice(MOTIVATION_MESSAGES)
        logger.info("generate_daily_word", level=level)
        content = await self._chat(DAILY_WORD_PROMPT.split("\n")[0], prompt, temperature=0.9)
        return f"{content}\n\n{motivation}"
