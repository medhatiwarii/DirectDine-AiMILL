# DirectDine — Development Log

## Day 1 — 2026-12-27 — Project Foundation & Authentication

### Objectives
- Inspect workspace, Git configuration, and GitHub repository (`medhatiwarii/DirectDine-AiMILL`).
- Initialize isolated Git repo and monorepo structure.
- Build FastAPI backend, SQLAlchemy ORM models, Alembic migration, and idempotent seed script.
- Implement JWT authentication, server-side RBAC for all 7 roles, and audit logging.
- Build React + TypeScript + Vite + Tailwind CSS dashboard shell with login and auth-protected views.
- Add automated backend and frontend tests.
- Push commits cleanly to GitHub (`main`, `develop`, `feature/authentication`).

### Features Completed
- Monorepo layout with Docker Compose (PostgreSQL 16), GitHub Actions CI, `.env.example`, and `.gitignore`.
- Normalized SQLAlchemy 2.0 schema (`restaurants`, `outlets`, `roles`, `permissions`, `role_permissions`, `users`, `audit_logs`) with Alembic initial migration `20261227_0001`.
- Idempotent seed script populating `Spice Route Kitchen` (`Indiranagar Flagship` / `SRK-IND-01`), 7 roles, 21 permissions, and 7 demo staff accounts.
- FastAPI v1 API: `/health`, `/auth/login`, `/auth/me`, `/auth/logout`, `/outlet/current`, `/users` (list/create/status toggle), `/roles`, `/permissions`, `/audit-logs`, `/dashboard/summary`.
- React + TypeScript + Vite + Tailwind CSS v4 frontend: split-panel Login page, ProtectedRoute, reusable responsive DashboardLayout with mobile drawer, Overview dashboard, Staff Directory with Create modal & Activate/Deactivate confirm dialog, live Roles & Permissions matrix, Audit Log viewer, and Day 2–5 roadmap shells.
- Verified persistence across full uvicorn server restart (audit logs and `last_login_at` retained).

### Technical Decisions
- **Isolated Git init:** Detected an unrelated empty `.git` at `C:\Users\medha\.git`. Ran `git init -b main` inside `AI-MILL-DirectDine` to keep repository history clean without touching the home directory.
- **Database engine portability:** PostgreSQL 16 and Docker are not installed locally on this machine. Designed SQLAlchemy 2.0 models and Alembic migration using engine-agnostic types (`String(36)` UUIDs, `JSON`, `DateTime(timezone=True)`) so the app runs immediately on SQLite (`sqlite:///./directdine.db`) with `PRAGMA foreign_keys=ON` today and switches to PostgreSQL seamlessly via `DATABASE_URL` and `docker-compose.yml`.
- **Password hashing:** Used `bcrypt` directly + `PyJWT` instead of `passlib` to avoid known `passlib` + `bcrypt>=4.1` compatibility issues on Python 3.11.
- **Branch workflow:** Initial scaffold committed on `main`, branched `develop`, then implemented authentication, RBAC, and dashboard on `feature/authentication`.

### Issues Encountered & Fixes
1. **TypeScript `ImportMeta.env` error (`TS2339`):** Added `frontend/src/vite-env.d.ts` with `/// <reference types="vite/client" />`.
2. **Vitest selector ambiguity:** Updated `getByLabelText(/password/i)` to `getByLabelText(/^password$/i)` (to avoid matching the "Show password" button) and `getByText("SRK-IND-01")` to `getAllByText("SRK-IND-01")` (displayed in both sidebar and outlet card).
3. **PyJWT `InsecureKeyLengthWarning` in test fixture:** Extended the pytest-only `SECRET_KEY` to >= 32 bytes.
4. **Windows `gh` CLI unavailable:** Cannot open GitHub PRs via CLI automatically; pushed `feature/authentication` and documented the exact GitHub Compare/PR URL.

### Test Results
- **Backend Pytest:** 8 passed, 0 failed (`pytest -v`).
- **Frontend Typecheck (`tsc --noEmit`):** Passed with 0 errors.
- **Frontend Vitest + RTL:** 3 passed, 0 failed (`npm test -- --run`).
- **Frontend Production Build (`vite build`):** Passed cleanly (`dist/` generated in 4.91s).
- **Alembic + Idempotent Seed:** Applied `20261227_0001`; second seed run created 0 duplicate records.
- **Restart Persistence Check:** Verified `health=ok`, 7 staff users, and 3 persisted audit logs across server restart.

### PostgreSQL 19 Integration (Branch: `feature/postgresql-integration`)
- Connected directly to local **PostgreSQL 19.0** (`postgresql-x64-19` on `localhost:5432`) using the **`psycopg` v3** (`3.3.11`) driver.
- Created database `directdine_db` and applied Alembic migration `20261227_0001 (head)` cleanly via `PostgresqlImpl`.
- Created tables verified: `alembic_version`, `restaurants`, `outlets`, `roles`, `permissions`, `role_permissions`, `users`, `audit_logs`.
- Removed silent SQLite fallback from `config.py`, `database.py`, `alembic.ini`, `migrations/env.py`, and `database/seed/seed.py`. FastAPI now fails fast with a clear error on startup if PostgreSQL is unreachable.
- Updated `backend/tests/conftest.py` to print the explicit test database header (`DirectDine Test Database: ...`) and support `TEST_DATABASE_URL`.
- Verified live FastAPI CRUD write (`POST /api/v1/users`), restart persistence across full `uvicorn` restart, and cleaned up the temporary verification record afterward.
- Protected credentials in gitignored `backend/.env`; reset `backend/.env.example` and `.env.example` to placeholders only.

### Pending Work for Day 2
- Menu categories, items, GST tax configuration, modifiers, sold-out status, and item price history versioning.
- Floor plan & table management.
- Dine-in and takeaway order management persisted in the database.
