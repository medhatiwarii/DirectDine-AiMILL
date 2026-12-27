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

### Technical Decisions
- **Isolated Git init:** Detected an unrelated empty `.git` at `C:\Users\medha\.git`. Ran `git init -b main` inside `AI-MILL-DirectDine` to keep repository history clean without touching the home directory.
- **Database engine portability:** PostgreSQL 16 and Docker are not installed locally on this machine. Designed SQLAlchemy 2.0 models and Alembic migration using engine-agnostic types (`String(36)` UUIDs, `JSON`, `DateTime(timezone=True)`) so the app runs immediately on SQLite (`sqlite:///./directdine.db`) today and switches to PostgreSQL seamlessly via `DATABASE_URL` and `docker-compose.yml`.
- **Password hashing:** Used `bcrypt` directly + `PyJWT` instead of `passlib` to avoid known `passlib` + `bcrypt>=4.1` compatibility issues on Python 3.11.
- **Branch workflow:** Initial scaffold committed on `main`, branched `develop`, then implemented authentication, RBAC, and dashboard on `feature/authentication`.

### Issues Encountered & Fixes
- *(Will be updated as tests and builds complete.)*

### Pending Work for Day 2
- Menu categories, items, GST tax configuration, modifiers, sold-out status, and item price history versioning.
- Floor plan & table management.
- Dine-in and takeaway order management persisted in the database.
