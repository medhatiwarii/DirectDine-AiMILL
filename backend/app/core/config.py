from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = Path(__file__).resolve().parents[3]
DEFAULT_DEV_SECRET = "dev-only-insecure-secret-key-change-in-env"


def normalize_postgres_url(raw_url: str) -> str:
    """Normalize Neon/Render postgres:// or postgresql:// URLs to psycopg v3 driver."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


class Settings(BaseSettings):
    app_name: str = "DirectDine"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    secret_key: str = DEFAULT_DEV_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # Required PostgreSQL URL (no silent SQLite fallback).
    # Example: postgresql+psycopg://postgres:PASSWORD@localhost:5432/directdine_db
    database_url: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_database_url(self) -> "Settings":
        url = (self.database_url or "").strip()
        if self.app_env != "test":
            if not url:
                raise ValueError(
                    "DATABASE_URL is not set. Configure PostgreSQL in backend/.env "
                    "(e.g. postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/directdine_db). "
                    "SQLite fallback has been disabled for development/production."
                )
            url = normalize_postgres_url(url)
            if not url.startswith(("postgresql+psycopg://", "postgresql+psycopg2://")):
                raise ValueError(
                    f"Invalid DATABASE_URL scheme for APP_ENV='{self.app_env}'. "
                    "DirectDine requires PostgreSQL (postgresql+psycopg://...). "
                    "SQLite fallback has been disabled."
                )
            if self.app_env == "production":
                if self.secret_key == DEFAULT_DEV_SECRET or len(self.secret_key) < 32:
                    raise ValueError(
                        "SECRET_KEY must be a strong random value (>= 32 chars) in production."
                    )
        elif not url:
            raise ValueError("DATABASE_URL must be explicitly set when APP_ENV='test'.")
        self.database_url = url
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def database_scheme(self) -> str:
        return self.database_url.split("://", 1)[0]


@lru_cache
def get_settings() -> Settings:
    return Settings()
