"""Pytest fixtures for DirectDine backend tests.

Tests explicitly announce which database they use via pytest_report_header.
By default, unit tests use an isolated in-memory SQLite database so running
pytest never mutates or drops tables in the developer's PostgreSQL database.
To run tests against a dedicated PostgreSQL test database, set TEST_DATABASE_URL.
"""
from __future__ import annotations

import os
import sys
from collections.abc import Generator
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
for path in (str(ROOT_DIR), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite://")
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-minimum-32-bytes-long"
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from database.seed.seed import seed_database


def _safe_test_db_label() -> str:
    if TEST_DATABASE_URL == "sqlite://":
        return "sqlite:// (in-memory, isolated unit tests only — not PostgreSQL dev DB)"
    parsed = make_url(TEST_DATABASE_URL)
    host = parsed.host or "local"
    port = f":{parsed.port}" if parsed.port else ""
    db = parsed.database or "(unnamed)"
    return f"{parsed.drivername}://{host}{port}/{db}"


def pytest_report_header(config) -> str:  # noqa: ARG001
    return f"DirectDine Test Database: {_safe_test_db_label()}"


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    if TEST_DATABASE_URL.startswith("sqlite"):
        test_engine = create_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(test_engine, "connect")
        def _enable_fk(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    else:
        test_engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    session = TestingSessionLocal()
    try:
        seed_database(session)
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def login_as(client: TestClient, email: str, password: str = "DirectDine@123") -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, f"Login failed for {email}: {response.text}"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
