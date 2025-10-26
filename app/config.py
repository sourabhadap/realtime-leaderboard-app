from functools import lru_cache

from pydantic import AnyUrl, Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Realtime Leaderboard API"
    secret_key: str = Field("change-me", env="SECRET_KEY")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(60 * 24, ge=5)

    database_url: PostgresDsn = Field(..., env="DATABASE_URL")
    redis_url: AnyUrl = Field("redis://redis:6379/0", env="REDIS_URL")

    leaderboard_default_limit: int = Field(10, ge=1, le=100)

    @property
    def async_database_url(self) -> str:
        value = str(self.database_url)
        if value.startswith("postgresql+"):
            return value
        return value.replace("postgresql://", "postgresql+asyncpg://", 1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
