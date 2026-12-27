"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment settings for the LAKSHYA API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "LAKSHYA API"
    app_env: str = "development"
    app_version: str = "1.0.0"
    debug: bool = False

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Supabase configuration (never invent defaults for credentials)
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_service_role_key: str = ""

    # AI Provider (OpenAI or any free OpenAI-compatible API: Gemini, Groq, OpenRouter, Ollama)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    # Production safeguard: max AI generation requests per user per UTC day
    ai_daily_limit_per_user: int = 30

    # Web Push (VAPID) — 100% free push notifications for Web/PWA & mobile Home Screen
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:notifications@lakshya.app"
    # Secret header (X-Cron-Secret) required by POST /api/v1/notifications/cron/dispatch
    cron_secret: str = ""

    @property
    def web_push_configured(self) -> bool:
        return bool(self.vapid_public_key.strip() and self.vapid_private_key.strip())

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_anon_key.strip())

    @property
    def normalized_supabase_url(self) -> str:
        return self.supabase_url.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
