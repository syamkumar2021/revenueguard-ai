"""
Central configuration for RevenueGuard AI.
Uses pydantic-settings for simple environment variable management.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "RevenueGuard AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/revenueguard"

    # Kafka (KRaft – no ZooKeeper)
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_CLIENT_ID: str = "revenueguard-backend"
    KAFKA_CONSUMER_GROUP: str = "revenueguard-workers"
    RECONCILE_INTERVAL_SECONDS: int = 120

    SECRET_KEY: str = "change-this-to-a-secure-random-string-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    LOG_LEVEL: str = "INFO"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    LANGCHAIN_TRACING_V2: str = "false"
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_PROJECT: str = "revenueguard-ai"

    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_FROM: str = "noreply@revenueguard.local"
    MAIL_ENABLED: bool = True
    MAIL_TO_FINANCE: str = "finance@revenueguard.local"

    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = ""

    EVIDENCE_SERVICE_URL: str = "http://evidence:8090"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()