import pytest

from app.core.config import DEFAULT_DEV_SECRET, Settings, normalize_postgres_url


def test_normalize_postgres_urls_for_neon_and_render():
    assert (
        normalize_postgres_url("postgres://user:pass@ep-cool.neon.tech/directdine?sslmode=require")
        == "postgresql+psycopg://user:pass@ep-cool.neon.tech/directdine?sslmode=require"
    )
    assert (
        normalize_postgres_url("postgresql://user:pass@host:5432/directdine_db")
        == "postgresql+psycopg://user:pass@host:5432/directdine_db"
    )
    already = "postgresql+psycopg://user:pass@host:5432/directdine_db"
    assert normalize_postgres_url(already) == already


def test_production_rejects_default_or_short_secret_key():
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(
            app_env="production",
            database_url="postgresql://user:pass@host/db",
            secret_key=DEFAULT_DEV_SECRET,
        )

    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(
            app_env="production",
            database_url="postgresql://user:pass@host/db",
            secret_key="too-short",
        )


def test_production_accepts_neon_url_and_strips_cors_trailing_slash():
    s = Settings(
        app_env="production",
        database_url="postgres://user:pass@ep-demo.neon.tech/directdine?sslmode=require",
        secret_key="a-very-strong-production-secret-key-at-least-32-chars",
        cors_origins="https://directdine.vercel.app/, http://localhost:5173/",
    )
    assert s.database_url.startswith("postgresql+psycopg://")
    assert s.cors_origins_list == ["https://directdine.vercel.app", "http://localhost:5173"]


def test_development_rejects_sqlite_fallback():
    with pytest.raises(ValueError, match="SQLite fallback has been disabled"):
        Settings(
            app_env="development",
            database_url="sqlite:///./directdine.db",
        )
