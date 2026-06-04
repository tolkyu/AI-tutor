from functools import lru_cache
from typing import ClassVar

from pydantic import Field, PostgresDsn, computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # Telegram
    # ------------------------------------------------------------------
    bot_token: str = Field(..., description="Telegram Bot API token")
    admin_ids: list[int] = Field(default_factory=list)

    # ------------------------------------------------------------------
    # OpenAI
    # ------------------------------------------------------------------
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = "gpt-4o-mini"
    openai_max_tokens: int = 2048
    openai_temperature: float = 0.7

    # ------------------------------------------------------------------
    # PostgreSQL
    # ------------------------------------------------------------------
    postgres_host: str = "db"
    postgres_port: int = 5432
    postgres_db: str = "deutsch_bot"
    postgres_user: str = "postgres"
    postgres_password: str = Field(..., description="PostgreSQL password")

    @computed_field  # type: ignore[misc]
    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[misc]
    @property
    def database_url_sync(self) -> str:
        """Sync URL used by Alembic migrations."""
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ------------------------------------------------------------------
    # Redis
    # ------------------------------------------------------------------
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0

    @computed_field  # type: ignore[misc]
    @property
    def redis_url(self) -> str:
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # ------------------------------------------------------------------
    # App
    # ------------------------------------------------------------------
    debug: bool = False
    log_level: str = "INFO"
    timezone: str = "Europe/Kyiv"

    # ------------------------------------------------------------------
    # Rate limiting
    # ------------------------------------------------------------------
    rate_limit_ai_per_hour: int = 20
    rate_limit_messages_per_minute: int = 30

    # ------------------------------------------------------------------
    # German levels (reference)
    # ------------------------------------------------------------------
    german_levels: ClassVar[list[str]] = ["A1", "A2", "B1", "B2", "C1"]

    @model_validator(mode="before")
    @classmethod
    def validate_admin_ids(cls, values: dict) -> dict:
        raw = values.get("admin_ids", "")
        if isinstance(raw, str):
            raw = raw.strip()
            if not raw or raw == "[]":
                values["admin_ids"] = []
            elif raw.startswith("["):
                import json
                values["admin_ids"] = json.loads(raw)
            else:
                values["admin_ids"] = [int(x.strip()) for x in raw.split(",") if x.strip()]
        return values


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
