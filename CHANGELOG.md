# Changelog

All notable changes to **DirectDine** are documented in this file.

## [0.1.0-foundation] - Day 1 (2026-12-27)

### Added
- Monorepo structure (`frontend/`, `backend/`, `database/`, `docs/`, `scripts/`, `.github/workflows/`).
- Isolated Git repository connected to `https://github.com/medhatiwarii/DirectDine-AiMILL.git` with `main`, `develop`, and `feature/authentication` branch workflow.
- Docker Compose configuration for PostgreSQL 16 and backend API.
- FastAPI modular monolith backend with Pydantic v2 settings, SQLAlchemy 2.0 ORM, and Alembic migrations.
- Initial normalized database schema: `restaurants`, `outlets`, `roles`, `permissions`, `role_permissions`, `users`, `audit_logs`.
- Idempotent database seed script populating demo restaurant (`Spice Route Kitchen`), outlet (`Indiranagar Flagship`), 7 RBAC roles, permissions matrix, and staff accounts.
- JWT authentication (`/api/v1/auth/login`, `/api/v1/auth/me`, `/api/v1/auth/logout`) using `bcrypt` password hashing.
- Server-side role & permission enforcement across staff management, roles matrix, outlet metadata, and audit logs.
- React + TypeScript + Vite + Tailwind CSS frontend with reusable dashboard layout, role-aware sidebar navigation, login view, Owner/Admin overview, Staff Management, Roles & Permissions matrix, Audit Log viewer, and placeholder route shells for upcoming Days 2–5 modules.
- Automated backend tests (Pytest) and frontend tests (Vitest + React Testing Library).
- Foundation documentation: `README.md`, `docs/architecture.md`, `docs/database-schema.md`, `docs/api-documentation.md`, `docs/development-log.md`.
