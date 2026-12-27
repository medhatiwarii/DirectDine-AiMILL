# DirectDine — Architecture Overview

## Architectural Style

DirectDine uses a **Modular Monolith** rather than microservices. This keeps deployment simple for a six-day MVP while maintaining clear domain boundaries so modules can evolve cleanly.

```mermaid
flowchart LR
    UI["React + TS + Vite Frontend"] -->|REST JSON / JWT| API["FastAPI API Gateway (/api/v1)"]
    UI -.->|WebSockets (Day 3)| WS["KDS Real-time Hub"]
    API --> AUTH["Core: Auth & RBAC"]
    API --> SVC["Domain Services"]
    SVC --> DB[("PostgreSQL 16 / SQLite Dev")]
    SVC --> AUDIT["AuditLog Service"]
```

## Backend Layering

1. **API Layer (`backend/app/api/v1/`)** — HTTP routing, request parsing, response serialization, and dependency-injected RBAC checks (`require_permission`, `require_roles`).
2. **Core (`backend/app/core/`)** — Settings (`pydantic-settings`), SQLAlchemy engine/session factory, `bcrypt` hashing, `PyJWT` token creation/verification, and authentication dependencies.
3. **Schemas (`backend/app/schemas/`)** — Pydantic v2 DTOs enforcing strict input validation and preventing exposure of sensitive fields (like password hashes).
4. **Services (`backend/app/services/`)** — Business logic, transactional operations, and audit logging.
5. **Models (`backend/app/models/`)** — Normalized SQLAlchemy 2.0 ORM models scoped by `restaurant_id` and `outlet_id`.

## Security Principles

- **Server-side RBAC:** Frontend hides unauthorized nav links for UX, but every protected endpoint enforces permissions on the backend.
- **No plaintext secrets:** Passwords are salted and hashed with `bcrypt`; secrets are loaded from environment variables.
- **Stateless JWT auth:** Tokens include `sub` (user ID), `role`, `restaurant_id`, `outlet_id`, and expiration (`exp`). Every authenticated request re-fetches the user to confirm the account is still active.
- **Auditability:** Login events, failed logins, staff creation, and account status changes are recorded in `audit_logs`.
- **Single-restaurant / single-outlet scoping:** All operational entities include `restaurant_id` and `outlet_id` foreign keys so multi-outlet support (P1) can be added cleanly later.

## Frontend Layering

- `src/services/api.ts`: Centralized Axios instance injecting the Bearer token and handling `401` redirects.
- `src/features/auth/AuthContext.tsx`: Hydrates the current user from `/api/v1/auth/me` on app boot.
- `src/components/ProtectedRoute.tsx`: Guards routes requiring authentication or specific permissions.
- `src/layouts/DashboardLayout.tsx`: Reusable responsive SaaS shell with collapsible mobile drawer, role-aware sidebar, and outlet header.
- `src/pages/*`: Distinct pages for Overview, Staff Management, Roles & Permissions, Audit Logs, Login, and upcoming module placeholders.
