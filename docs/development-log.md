# DirectDine — Development Log

## Day 2 — 2026-12-28 — Menu, Floor Plan & Order Management (`v0.2.0-menu-orders`)

### Features Completed
- **Menu Management (`feature/menu-management`, commit `ecca87e`):**
  - Tables: `menu_categories`, `menu_items`, `menu_item_versions`, `modifiers` (migration `20261228_0002`).
  - Category CRUD with duplicate protection and non-empty delete guard.
  - Menu item CRUD with INR prices, GST rates, veg/non-veg indicator, kitchen station, sold-out toggle, and automatic price/GST/name history versioning (`v1`, `v2`, ...).
  - Modifier CRUD and idempotent seed (4 categories, 12 dishes, 19 modifiers).
  - Full `MenuPage` UI wired to live PostgreSQL APIs.
- **Floor Plan & Table Management (`feature/table-management`, commit `8512a58`):**
  - Table: `dining_tables` (migration `20261228_0003`) with section, capacity, status (`available`/`occupied`/`reserved`/`cleaning`), and waiter assignment.
  - Open table endpoint (`POST /api/v1/tables/{id}/open`) with conflict guards for occupied/cleaning tables.
  - Idempotent seed (10 tables across Main Hall, Window Side, Garden Patio, and Private Dining — including **Table 7 / `T7`**).
  - Interactive `TablesPage` UI with section grouping, status filter pills, and quick actions.
- **Order Management (`feature/order-management`):**
  - Tables: `orders` and `order_items` (migration `20261228_0004`).
  - Dine-in and takeaway order creation with sequential numbering (`ORD-0001`, ...), server-side authoritative totals, GST calculation, and historical price/modifier snapshots.
  - Automatic table occupancy on dine-in order creation and live `active_order` summary embedded in `GET /api/v1/tables`.
  - Role-enforced item removal: waiters can remove items while `open`, while removing items after `sent_to_kitchen` requires Owner or Manager.
  - Waiter-friendly `OrdersPage` UI with Dine-In/Takeaway switcher, modifier picker, live cart, active orders strip, and Send to Kitchen trigger.
  - Unified idempotent seed script (`database/seed/seed.py`) now seeds auth + menu + tables together.

### Pending Work for Day 3
- Kitchen Order Tickets (KOT) generation and numbering with duplicate prevention.
- Real-time WebSocket Kitchen Display System (KDS) receiving `sent_to_kitchen` orders without exposing billing info.
- POS & GST Billing (CGST/SGST breakdown, discounts, split bills, simulated Cash/UPI).
- PRD Case Study Validation: Table 7 bill = ₹1,743.00 and 3-way split of ₹100 = ₹33.34 + ₹33.33 + ₹33.33.

---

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

### PostgreSQL 19 Integration (Branch: `feature/postgresql-integration`, commit `0c45e54`)
- Connected directly to local **PostgreSQL 19.0** (`postgresql-x64-19` on `localhost:5432`) using the **`psycopg` v3** (`3.3.11`) driver.
- Created database `directdine_db` and applied Alembic migration `20261227_0001 (head)` cleanly via `PostgresqlImpl`.
- Removed silent SQLite fallback from `config.py`, `database.py`, `alembic.ini`, `migrations/env.py`, and `database/seed/seed.py`.
- Updated `backend/tests/conftest.py` to print the explicit test database header (`DirectDine Test Database: ...`) and support `TEST_DATABASE_URL`.
- Verified live FastAPI CRUD write (`POST /api/v1/users`), restart persistence across full `uvicorn` restart, and cleaned up the temporary verification record afterward.
