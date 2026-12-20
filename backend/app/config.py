from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # PostgreSQL (Neon) in production: postgresql+psycopg://... ; SQLite is for quick local runs only.
    database_url: str = "sqlite:///./dev.db"
    jwt_secret: str = "dev-only-change-me"
    jwt_expire_minutes: int = 60 * 24 * 7
    cors_origins: str = "http://localhost:5173"

    ai_provider: str = "gemini"  # gemini | groq (the other one becomes the fallback)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_embedding_model: str = "text-embedding-004"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # LibreTranslate (open source, Argos Translate engine). Self-hosted URL, e.g. https://translate.example.com
    # When empty, translation falls back to the AI model.
    libretranslate_url: str = ""
    libretranslate_api_key: str = ""  # only if your instance was started with API keys enabled

    ai_timeout_seconds: float = 30.0
    ai_max_retries: int = 2  # retries on 429 / 5xx before falling back to the other provider

    @field_validator("database_url", mode="before")
    @classmethod
    def _use_psycopg3(cls, v: str) -> str:
        """Neon (and Render) give postgresql:// or postgres://, which SQLAlchemy maps to psycopg2.
        This project installs psycopg 3, so rewrite the scheme to postgresql+psycopg://."""
        if not isinstance(v, str):
            return v
        for old in ("postgresql://", "postgres://"):
            if v.startswith(old):
                return "postgresql+psycopg://" + v[len(old):]
        return v

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


EMBEDDING_DIM = 768  # text-embedding-004 output size; must match the migration


@lru_cache
def get_settings() -> Settings:
    return Settings()
