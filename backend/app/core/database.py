import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _build_engine():
    url = settings.database_url
    if url.startswith("sqlite"):
        # Only reachable when APP_ENV == "test" (enforced by Settings.validate_database_url).
        return create_engine(url, connect_args={"check_same_thread": False})

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=5,
        max_overflow=10,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_safe_database_target() -> str:
    """Return a credential-free description of the configured database target."""
    parsed = make_url(settings.database_url)
    host = parsed.host or "local"
    port = f":{parsed.port}" if parsed.port else ""
    database = parsed.database or "(unnamed)"
    return f"{parsed.drivername}://{host}{port}/{database}"


def verify_database_connection() -> str:
    """Verify PostgreSQL connectivity on startup and raise a clear error if unreachable."""
    target = get_safe_database_target()
    try:
        with engine.connect() as connection:
            version = connection.execute(text("SELECT version()")).scalar_one()
        logger.info("Connected to database: %s", target)
        return str(version)
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Could not connect to PostgreSQL database at {target}. "
            "Check that PostgreSQL 19 is running, 'directdine_db' exists, and "
            "DATABASE_URL credentials in backend/.env are correct. "
            "SQLite fallback is disabled."
        ) from exc


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
