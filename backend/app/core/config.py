"""Application configuration using Pydantic settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    environment: str = "development"

    # Database
    database_url: str = "postgresql+asyncpg://insightquant:insightquant@localhost:5433/insightquant"
    database_echo: bool = False

    # Redis
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"

    # CORS
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])


settings = Settings()
