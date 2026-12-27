# Database Documentation

DirectDine uses SQLAlchemy 2.0 ORM with Alembic migrations located in `backend/migrations/`.

## Supported Engines

- **PostgreSQL 16 (Primary / Docker):** Configure `DATABASE_URL=postgresql+psycopg2://directdine:directdine_dev_password@localhost:5432/directdine` in `.env` and start via `docker compose up -d db`.
- **SQLite (Local Fallback):** Default when PostgreSQL/Docker is not installed locally (`sqlite:///./directdine.db`). Foreign keys are explicitly enabled on every SQLite connection via `PRAGMA foreign_keys=ON`.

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

The seed script is **idempotent**: running it multiple times will never duplicate the restaurant, outlet, roles, permissions, or staff records.
