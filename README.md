# DirectDine — Restaurant Intelligence & Management Platform

DirectDine is a full-stack restaurant operating system and direct ordering network built in six days as a modular monolith MVP based on the **AI Mill DirectDine PRD**.

> **Status:** Day 6 (`v1.0.0-mvp`) — All P0 modules, the controlled AI ordering assistant, all three PRD case studies, and Vercel + Render + Neon deployment configs are complete and verified locally against **PostgreSQL 19 (27 tables)**.

## Completed Features (Days 1–6)

| Day | Milestone | Modules |
| --- | --- | --- |
| Day 1 | `v0.1.0-foundation` | JWT Auth, 7 RBAC roles, 21 permissions, Audit Logs, Dashboard Shell, PostgreSQL 19 (`psycopg` v3) |
| Day 2 | `v0.2.0-menu-orders` | Menu Categories/Items/Modifiers/GST/Versioning, Floor Plan & Tables (`T1`–`T10`), Dine-in & Takeaway Orders |
| Day 3 | `v0.3.0-kitchen-pos` | Idempotent KOT generation, Real-time WebSocket KDS (no PII/billing leaked), POS with CGST/SGST, Discounts, Split Bills, Simulated Cash/UPI |
| Day 4 | `v0.4.0-direct-ordering` | Recipe-based Inventory with auto-deduction & low/negative stock alerts, Public Direct Ordering Storefront (`/order/spice-route-kitchen`) entering the shared KDS |
| Day 5 | `v0.5.0-intelligence` | CSV Settlement Reconciliation (`₹63.00` discrepancy & duplicate refund detection), Daily Reports (Sales, Channels, Popular Dishes, Payments, Inventory), Controlled Menu-Grounded AI Ordering Assistant |
| Day 6 | `v1.0.0-mvp` | Deployment-ready configuration for **Vercel (Frontend) + Render (Backend) + Neon (PostgreSQL)**, `postgres://` URL normalization, production `SECRET_KEY` guard, WebSocket `wss://` auto-reconnect, full PRD end-to-end verification |

## PRD Case-Study Validations (Automated & Passing)

- **Table 7 GST Bill:** `2× Paneer Butter Masala + 2× Butter Chicken + 2× Butter Naan + 1× Fresh Lime Soda` = `₹1,660.00` + `₹41.50 CGST` + `₹41.50 SGST` = **`₹1,743.00`**
- **3-Way Split Rounding:** `₹100.00 ÷ 3` = **`₹33.34 + ₹33.33 + ₹33.33`**
- **Direct Online Order:** `1× Paneer Butter Masala + 1× Hyderabadi Dum Biryani` = `₹660.00` + `₹33.00 GST` + `₹19.00 DirectDine Fixed Fee` + `₹49.00 Delivery Fee` = **`₹761.00`**
- **Settlement Reconciliation:** Detects **`₹63.00` short payout** (`DIR-1002`) and **duplicate refund** (`REF-9001` on `ORD-1003`) using [sample_settlement_prd.csv](database/seed/sample_settlement_prd.csv)

## Core Architecture

DirectDine unifies two interconnected products on a single database, menu, kitchen, and accounting backbone:

1. **Restaurant Operating System** — Staff auth & RBAC, menu management, floor plan & tables, dine-in/takeaway orders, KOTs, real-time KDS, POS with GST & split billing, recipe-based inventory, and financial reconciliation.
2. **Direct Ordering Network** — Public restaurant page, digital menu, online cart & checkout entering the same kitchen queue with a transparent fixed-fee model.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Router, Axios, Lucide Icons |
| Backend | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic |
| Database | PostgreSQL 19 (required for development & production) via `psycopg` v3 driver |
| Auth | JWT (`PyJWT`) + `bcrypt` password hashing + server-side RBAC |
| Testing | Pytest + HTTPX (backend), Vitest + React Testing Library (frontend) |
| Real-time | WebSockets (`WS /api/v1/ws/kitchen`) for live Kitchen Display System updates |

## Repository Structure

```text
DirectDine-AiMILL/
├── frontend/               # React + TypeScript + Vite SPA
├── backend/                # FastAPI modular monolith API
│   ├── app/
│   │   ├── api/v1/         # Versioned API routes
│   │   ├── core/           # Config, DB session, JWT/bcrypt security, RBAC deps
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Business logic & audit service
│   │   ├── integrations/   # Future payment/delivery adapters
│   │   ├── ai/             # Future controlled AI ordering assistant (Day 5)
│   │   ├── workers/        # Background tasks placeholder
│   │   └── main.py         # FastAPI entry point
│   ├── migrations/         # Alembic migrations
│   └── tests/              # Pytest suite
├── database/
│   ├── seed/               # Idempotent seed scripts
│   └── documentation/      # DB notes
├── docs/                   # Architecture, schema, API docs, dev log, screenshots
├── scripts/                # Helper scripts
├── .github/workflows/      # CI workflow
├── docker-compose.yml      # Local PostgreSQL 16 + backend container
├── .env.example
├── CHANGELOG.md
└── README.md
```

## Quick Start (Under 30 Minutes)

### 1. Clone & Configure Environment

```bash
git clone https://github.com/medhatiwarii/DirectDine-AiMILL.git
cd DirectDine-AiMILL
cp backend/.env.example backend/.env
```

> **PostgreSQL 19 setup (Required):**
> 1. Install **PostgreSQL 19** (with pgAdmin 4) and ensure the `postgresql-x64-19` Windows service is running on port `5432`.
> 2. Create a database named `directdine_db` in pgAdmin 4 (or via `psql -U postgres -p 5432 -c "CREATE DATABASE directdine_db;"`).
> 3. Edit `backend/.env` locally (never commit it!) and set your credentials:
>    ```env
>    DATABASE_URL=postgresql+psycopg://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/directdine_db
>    ```
> 4. If you prefer Docker, run `docker compose up -d db` and match `DATABASE_URL` accordingly.
>
> There is **no silent SQLite fallback** in development or production — FastAPI and Alembic fail loudly if PostgreSQL cannot be reached.

### 2. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
cd ..
python -m database.seed.seed
cd backend
uvicorn app.main:app --reload --port 8000
```

API interactive docs: `http://localhost:8000/docs`
Health endpoint: `http://localhost:8000/api/v1/health`

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` for Staff Login, or `http://localhost:5173/order/spice-route-kitchen` for the **Public Direct Ordering Storefront**.

## Demo Accounts (Seeded Locally)

All demo accounts share the password **`DirectDine@123`** (for local student demonstration only — change immediately in any real environment).

| Role | Email | Key Access |
| --- | --- | --- |
| Owner | `owner@spiceroute.in` | Full access including staff, roles, audit logs, billing, reports |
| Manager | `manager@spiceroute.in` | Operations, menu, orders, billing, staff view, inventory, reports |
| Cashier | `cashier@spiceroute.in` | Billing, payments, discounts, orders view |
| Waiter | `waiter@spiceroute.in` | Tables, orders, menu view |
| Kitchen Staff | `kitchen@spiceroute.in` | Kitchen Display System, KOTs |
| Store Keeper | `store@spiceroute.in` | Inventory & recipes |
| Accountant | `accountant@spiceroute.in` | Finance, settlements, audit logs, reports |

## Running Tests

```bash
# Backend tests (from backend/)
pytest -v

# Frontend tests (from frontend/)
npm test -- --run
```

## Git Branching Strategy

- `main`: stable, demonstrable versions
- `develop`: integration branch
- `feature/*`: feature branches created from `develop` and merged via Pull Requests

## Deployment (Vercel + Render + Neon PostgreSQL)

DirectDine keeps the frontend and backend independently deployable:

- **Database:** Hosted PostgreSQL (**Neon**) via `DATABASE_URL` secret env var (never committed).
- **Backend:** **Render** Web Service configured in [render.yaml](render.yaml) (runs `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"`).
- **Frontend:** **Vercel** SPA with deep-link rewrites in [frontend/vercel.json](frontend/vercel.json).

See the full step-by-step guide, free-tier usage limits, WebSocket (`wss://`) notes, and post-deployment verification checklist in **[docs/deployment.md](docs/deployment.md)**.

## Documentation

- [Deployment Guide](docs/deployment.md)
- [Architecture](docs/architecture.md)
- [Database Schema](docs/database-schema.md)
- [API Documentation](docs/api-documentation.md)
- [Development Log](docs/development-log.md)
- [Changelog](CHANGELOG.md)

## Known Limitations

- Automated backend unit tests (`pytest`) default to an isolated in-memory SQLite database (explicitly printed in the pytest header) so test teardown never drops tables in `directdine_db`. Set `TEST_DATABASE_URL` to run tests against a dedicated PostgreSQL test database.
- Payments (Cash/UPI/Card in POS and Direct Ordering checkout) are **simulated locally** for student demonstration — no live payment gateway is integrated.
- The AI quick-order assistant uses a deterministic menu-grounded parser with strict Pydantic schema validation (zero external LLM API keys needed, zero hallucinated dishes).
- Visual browser screenshots (`docs/screenshots/`) at `390px`/`768px`/`1440px` and live post-deployment verification on Vercel/Render/Neon have not yet been captured/executed.
- This is a student demonstration MVP, **not** a production-hardened deployment.
