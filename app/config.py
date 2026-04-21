from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str = Field(validation_alias=AliasChoices("BOT_TOKEN", "bot_token"))
    database_url: str = Field(
        default="sqlite+aiosqlite:///planner.db",
        validation_alias=AliasChoices("DATABASE_URL", "database_url"),
    )
    log_level: str = Field(
        default="INFO",
        validation_alias=AliasChoices("LOG_LEVEL", "log_level"),
    )
    reminder_tick_seconds: int = Field(
        default=60,
        validation_alias=AliasChoices("REMINDER_TICK_SECONDS", "reminder_tick_seconds"),
    )
    telegram_proxy_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "TELEGRAM_PROXY_URL",
            "telegram_proxy_url",
            "HTTPS_PROXY",
            "https_proxy",
            "HTTP_PROXY",
            "http_proxy",
        ),
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        populate_by_name=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
