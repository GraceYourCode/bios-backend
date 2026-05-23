"""
==============================================================================
app/config.py — Centralized Application Settings (Phase 2)
==============================================================================

WHAT'S NEW IN PHASE 2:
    - MinIO/S3 object storage settings
    - Redis URL for Celery
    - Celery broker/backend URLs
    - Embedding provider toggle (openai | sentence_transformers)
    - Chunking parameters
    - Pipeline timeouts and retry settings

Everything is loaded from .env via Pydantic. Type-safe, environment-aware.
"""

from functools import lru_cache
from typing import List, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict  # type: ignore


class Settings(BaseSettings):
    """All application settings, loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "BIOS"
    APP_VERSION: str = "0.2.0"
    APP_DESCRIPTION: str = "Business Intelligence Operating System"
    ENVIRONMENT: str = Field(default="development")

    DATABASE_URL: str = Field(...)

    SECRET_KEY: str = Field(..., min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    STORAGE_ENDPOINT_URL: str = Field(default="http://localhost:9000")
    STORAGE_ACCESS_KEY: str = Field(default="bios_access_key")
    STORAGE_SECRET_KEY: str = Field(default="bios_secret_key")
    STORAGE_BUCKET: str = Field(default="bios-documents")
    STORAGE_REGION: str = Field(default="us-east-1")
    STORAGE_USE_SSL: bool = Field(default=False)

    REDIS_URL: str = Field(default="redis://localhost:6379/0")

    @property
    def celery_broker_url(self) -> str:
        return self.REDIS_URL

    @property
    def celery_result_backend(self) -> str:
        return self.REDIS_URL.replace("/0", "/1")

    EMBEDDING_PROVIDER: Literal["openai", "sentence_transformers"] = Field(
        default="sentence_transformers",
    )

    OPENAI_API_KEY: str = Field(default="")
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_EMBEDDING_DIMENSIONS: int = 1536

    ST_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    ST_EMBEDDING_DIMENSIONS: int = 384

    OPENAI_MODEL: str = "gpt-4o-mini"

    @property
    def embedding_dimensions(self) -> int:
        """Returns the dimension of vectors produced by the active embedder."""
        if self.EMBEDDING_PROVIDER == "openai":
            return self.OPENAI_EMBEDDING_DIMENSIONS
        return self.ST_EMBEDDING_DIMENSIONS

    CHUNK_SIZE_DEFAULT: int = 1000
    CHUNK_OVERLAP_DEFAULT: int = 100
    CHUNK_SIZE_PDF: int = 1500
    CHUNK_SIZE_DOCX: int = 1500
    CHUNK_SIZE_CSV: int = 500
    CHUNK_SIZE_XLSX: int = 500

    SPACY_MODEL: str = "en_core_web_sm"

    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_FILE_EXTENSIONS: str = "pdf,docx,csv,xlsx,txt"

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {ext.strip().lower() for ext in self.ALLOWED_FILE_EXTENSIONS.split(",")}

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    PIPELINE_TIMEOUT_SECONDS: int = 600
    PIPELINE_MAX_RETRIES: int = 3

    LOG_LEVEL: str = "INFO"

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
