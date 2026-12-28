# Changelog

All notable changes to **DirectDine** are documented in this file.

## [0.2.0-menu-orders] - Day 2 (2026-12-28)

### Added
- **Menu Management (`feature/menu-management`):** `menu_categories`, `menu_items`, `menu_item_versions`, `modifiers` tables (migration `20261228_0002`), full CRUD APIs, sold-out toggle, GST configuration, automatic price history snapshots, idempotent seed (4 categories, 12 dishes, 19 modifiers), and `MenuPage` UI.
- **Floor Plan & Table Management (`feature/table-management`):** `dining_tables` table (migration `20261228_0003`), table CRUD, open-table flow, status transitions (`available`, `occupied`, `reserved`, `cleaning`), idempotent seed (10 tables including `T7`), and interactive `TablesPage` UI.
- **Order Management (`feature/order-management`):** `orders` and `order_items` tables (migration `20261228_0004`), dine-in & takeaway ordering with authoritative server-side totals and historical price/modifier snapshots, automatic table occupancy & active order display on floor plan, RBAC-restricted item removal after sending to kitchen, and waiter-friendly `OrdersPage` UI.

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
