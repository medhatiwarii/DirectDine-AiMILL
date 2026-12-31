# Changelog

All notable changes to **DirectDine** are documented in this file.

## [1.0.0-mvp] - Day 6 / Final QA & Deployment Readiness (2026-12-30 / 2026-12-31)

### Added
- **Day 6 QA & Polish (`feature/day6-qa-polish`):**
  - Removed unused `frontend/src/pages/ModuleComingSoonPage.tsx` placeholder page.
  - Added full-shift end-to-end backend regression test (`backend/tests/test_e2e_case_studies.py`) validating Table 7 (`₹1,743.00`), 3-way split (`₹33.34 + ₹33.33 + ₹33.33`), direct online order (`₹761.00`), shared sanitized KDS queue, inventory deduction across both channels, settlement CSV (`₹63.00` discrepancy + duplicate refund), and aggregated daily reports (`₹2,504.00` gross sales).
  - Added frontend tests (`frontend/tests/DirectOrderAndFormatting.test.tsx`) covering INR formatting and AI Quick-Order confirmation flow on `DirectOrderPage`.
- **Vercel + Render + Neon deployment readiness (`feature/deployment-readiness`):**
  - `render.yaml` Render Blueprint with Alembic migration startup and `/api/v1/health` health check.
  - `backend/scripts/start.sh` production start script (`alembic upgrade head && exec uvicorn ... --proxy-headers`).
  - `frontend/vercel.json` SPA rewrites for React Router deep links.
  - Automatic normalization of `postgres://` and `postgresql://` URLs to `postgresql+psycopg://` plus `pool_recycle=300` for serverless PostgreSQL.
  - Production guard requiring strong `SECRET_KEY` (>= 32 chars) when `APP_ENV=production`.
  - WebSocket auto-reconnect (5s backoff) and HTTPS→`wss://` handling in `KitchenDisplayPage`.
  - Full step-by-step deployment guide and free-tier limits in `docs/deployment.md`.
  - Deployment configuration unit tests (`backend/tests/test_deployment_config.py`).

## [0.5.0-intelligence] - Day 5 (2026-12-30)

### Added
- **Finance Reconciliation & Reports (`feature/finance-reconciliation`):** `settlements`, `settlement_lines`, `refunds` tables (migration `20261230_0008`), CSV upload reconciliation detecting payout shortfalls (`₹63.00`) and duplicate refunds (`REF-9001`), exception dashboard, daily sales/channel/dish/payment/inventory reports, and `FinancePage` UI.
- **Controlled AI Ordering Assistant (`feature/ai-ordering`):** `ai_order_logs` table (migration `20261230_0009`), menu-grounded natural language parser (`backend/app/ai/parser.py`) with strict Pydantic schema validation, explicit rejection of sold-out and unknown dishes, mandatory customer confirmation before placing orders, and Quick-Order AI widget on `DirectOrderPage`.

## [0.4.0-direct-ordering] - Day 4 (2026-12-29)

### Added
- **Recipe-Based Inventory (`feature/inventory`):** `ingredients`, `recipes`, `stock_movements` tables (migration `20261229_0007`), idempotent auto-deduction when orders are confirmed, low-stock and negative-stock alerts, stock adjustment ledger, seed (11 ingredients, 24 recipe links), and `InventoryPage` UI.
- **Direct Ordering Network (`feature/direct-ordering`):** Public unauthenticated restaurant storefront (`/order/spice-route-kitchen`), transparent fixed-fee model (`₹19.00` fixed platform fee + `₹49.00` delivery fee), authoritative server-side pricing, simulated online payment, shared KDS kitchen queue integration, live diner order status tracker, and PRD direct order total validation (`₹761.00`).

## [0.3.0-kitchen-pos] - Day 3 (2026-12-29)

### Added
- **KOT & Kitchen Display System (`feature/kitchen-display`):** `kitchen_stations` and `kots` tables (migration `20261229_0005`), idempotent KOT generation, real-time WebSocket hub (`/api/v1/ws/kitchen`), strict kitchen PII/billing sanitization, and `KitchenDisplayPage` UI.
- **POS & GST Billing (`feature/pos-billing`):** `bills`, `bill_items`, `payments` tables (migration `20261229_0006`), exact `Decimal` CGST/SGST calculation, authorized discounts, paisa-accurate split calculator (`₹100.00 / 3 = ₹33.34 + ₹33.33 + ₹33.33`), simulated Cash/UPI/Card payment recording, finalized-bill locking, PRD Table 7 validation (`₹1,743.00`), and `BillingPage` UI.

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
