"""Application configuration via Pydantic BaseSettings (TRD §3.3, T07)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Typed environment settings covering all 25 backend/shared env vars + feature flags."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Runtime & CORS
    APP_ENV: Literal["development", "staging", "production", "test"] = "development"
    LOG_LEVEL: str = "INFO"
    CORS_ALLOWED_ORIGINS: str = "http://localhost:3000"

    # Database PostgreSQL (Supabase Supavisor)
    DATABASE_URL: str = Field(
        default="postgresql+psycopg://postgres:postgres@127.0.0.1:5432/postgres"
    )
    DATABASE_MIGRATION_URL: str = Field(default="")

    # Supabase Auth & Storage
    SUPABASE_URL: str = Field(default="https://example.supabase.co")
    SUPABASE_ANON_KEY: str = Field(default="")
    SUPABASE_SERVICE_ROLE_KEY: str = Field(default="")
    SUPABASE_JWKS_URL: str = Field(
        default="https://example.supabase.co/auth/v1/.well-known/jwks.json"
    )
    SUPABASE_JWT_SECRET: str = Field(default="")

    # Machine Learning Model
    MODEL_BACKEND: Literal["dummy", "svm", "indobert"] = "dummy"
    MODEL_SOURCE: Literal["local", "hf_hub"] = "local"
    MODEL_LOCAL_DIR: str = "./artifacts/svm"
    HF_MODEL_REPO: str = ""
    HF_TOKEN: str = ""

    # Cron Maintenance
    INTERNAL_CRON_SECRET: str = Field(default="dev-cron-secret")

    # Manual QRIS Payment Settings (Stage 0)
    QRIS_MERCHANT_NAME: str = "Kabarindong Digital"
    QRIS_IMAGE_STORAGE_PATH: str = "qris-assets/qris-static.png"
    ADMIN_WHATSAPP_NUMBER: str = "628xxxxxxxxxx"
    ADMIN_OPERATIONAL_HOURS: str = "08.00-21.00 WIB (maks. 1x24 jam)"

    # Feature Flags (Upgrade 1 / 3)
    ENABLE_ENTITIES: bool = False
    ENABLE_BATCH: bool = False
    ENABLE_TITLE_VS_BODY: bool = False

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [
            item.strip().rstrip("/")
            for item in self.CORS_ALLOWED_ORIGINS.split(",")
            if item.strip()
        ]
        return origins or ["http://localhost:3000"]

    @property
    def effective_migration_url(self) -> str:
        """Return Session Pooler URL (port 5432) for Alembic, falling back to DATABASE_URL."""
        return self.DATABASE_MIGRATION_URL.strip() or self.DATABASE_URL


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()


settings: Settings = get_settings()
