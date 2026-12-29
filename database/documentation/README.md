# Database Documentation

DirectDine uses SQLAlchemy 2.0 ORM with the **`psycopg` (v3)** driver and Alembic migrations located in `backend/migrations/`.

## Required Database

- **PostgreSQL 19 (Local Development / Primary):** Configure `DATABASE_URL=postgresql+psycopg://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/directdine_db` in `backend/.env`.
- **Docker Compose:** Start PostgreSQL with `docker compose up -d db`.
- **No SQLite Fallback:** Development and production environments explicitly require PostgreSQL. If PostgreSQL is unreachable or `DATABASE_URL` is missing, FastAPI fails loudly on startup instead of silently switching to SQLite.
- **Automated Tests:** Pytest explicitly announces the database target in the test report header (`DirectDine Test Database: ...`). Default unit tests run against an isolated in-memory SQLite database so running `pytest` never modifies or drops tables in `directdine_db`. Set `TEST_DATABASE_URL` to run tests against a dedicated PostgreSQL test database.

## Running Migrations & Seed

From repository root:

```powershell
.\scripts\setup-db.ps1
```

Or manually:

```bash
cd backend
alembic upgrade head
cd ..
python -m database.seed.seed
```

The unified seed script is **idempotent**: running it multiple times will never duplicate restaurants, outlets, roles, permissions, staff accounts, menu categories/items/modifiers, dining tables, kitchen stations, ingredients, or recipe links.

Current schema head (Day 4): **`20261229_0007`** (23 tables in `directdine_db`).
