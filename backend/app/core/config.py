from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List


class Settings(BaseSettings):
    # API
    api_version: str = "v1"
    debug: bool = True
    environment: str = "development"

    # Security
    secret_key: str = "nexus-dev-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Anthropic
    anthropic_api_key: str = ""
    anthropic_base_url: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # OpenAI
    openai_api_key: str = ""

    # Database
    database_url: str = "sqlite+aiosqlite:///./nexus.db"
    database_url_sync: str = "sqlite:///./nexus.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # ChromaDB
    chroma_persist_directory: str = "./data/chroma"

    # Storage
    upload_dir: str = "./uploads"
    max_upload_size: int = 52428800  # 50MB

    # CORS
    allowed_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Webhooks
    webhook_base_url: str = "http://localhost:8000"

    # Logging
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
