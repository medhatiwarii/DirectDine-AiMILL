# DirectDine — API Documentation

Base prefix: `/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`

## Health

### `GET /api/v1/health`
Public liveness and database connectivity check.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "app": "DirectDine",
  "database": "connected"
}
```

## Authentication

### `POST /api/v1/auth/login`
Authenticates a staff member and returns a JWT Bearer token plus user profile and resolved permissions.

**Request:**
```json
{
  "email": "owner@spiceroute.in",
  "password": "DirectDine@123"
}
```

**Response `200 OK`:**
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": {
    "id": "...",
    "full_name": "Aarav Mehta",
    "email": "owner@spiceroute.in",
    "role_name": "owner",
    "role_display_name": "Owner",
    "permissions": ["staff:read", "staff:write", "..."],
    "restaurant_id": "...",
    "outlet_id": "...",
    "is_active": true
  }
}
```

Errors: `401 Unauthorized` (invalid credentials), `403 Forbidden` (inactive account).

### `GET /api/v1/auth/me`
Requires `Authorization: Bearer <token>`. Returns the authenticated user's profile, outlet context, and permissions.

### `POST /api/v1/auth/logout`
Requires `Authorization: Bearer <token>`. Records a logout event in `audit_logs` (client clears token).

## Outlet & Restaurant

### `GET /api/v1/outlet/current`
Requires authentication. Returns the active restaurant and outlet metadata.

## Roles & Permissions

### `GET /api/v1/roles`
Requires `roles:read` permission (Owner, Manager). Returns all 7 roles and their assigned permissions.

### `GET /api/v1/permissions`
Requires `roles:read` permission. Returns the master permissions catalog.

## Staff Management

### `GET /api/v1/users`
Requires `staff:read` permission (Owner, Manager). Lists all staff members scoped to the current restaurant and outlet.

### `POST /api/v1/users`
Requires `staff:write` permission (Owner). Creates a new staff account with a `bcrypt`-hashed password and logs the action.

### `PATCH /api/v1/users/{user_id}/status`
Requires `staff:write` permission (Owner). Activates or deactivates a staff account (prevents self-deactivation).

## Audit Logs

### `GET /api/v1/audit-logs?limit=50`
Requires `audit:read` permission (Owner, Accountant). Returns recent audit events in reverse chronological order.

## Dashboard Summary

### `GET /api/v1/dashboard/summary`
Requires authentication. Returns operational overview metrics and module rollout status.

## Menu Management (`/api/v1/menu`)
- `GET/POST /menu/categories`, `PATCH/DELETE /menu/categories/{id}`
- `GET/POST /menu/items`, `GET/PATCH/DELETE /menu/items/{id}`
- `PATCH /menu/items/{id}/sold-out`
- `GET /menu/items/{id}/versions` (historical price/GST snapshots)
- `POST /menu/items/{id}/modifiers`, `PATCH/DELETE /menu/modifiers/{id}`

## Floor Plan & Tables (`/api/v1/tables`)
- `GET/POST /tables`, `PATCH/DELETE /tables/{id}`
- `POST /tables/{id}/open`
- `PATCH /tables/{id}/status` (`available`, `occupied`, `reserved`, `cleaning`)

## Orders (`/api/v1/orders`)
- `GET/POST /orders`, `GET /orders/{id}`
- `POST /orders/{id}/items`, `DELETE /orders/{id}/items/{item_id}` (Owner/Manager required after sent to kitchen)
- `POST /orders/{id}/send-to-kitchen` (idempotently creates KOT, auto-deducts recipe inventory, broadcasts WebSocket event)
- `PATCH /orders/{id}/status`

## Kitchen Display & WebSockets (`/api/v1/kitchen` & `/api/v1/ws/kitchen`)
- `GET /kitchen/stations`
- `GET /kitchen/kots` (sanitized: **no prices, GST, or guest PII**)
- `POST /kitchen/kots/{id}/accept`, `PATCH /kitchen/kots/{id}/status`
- `WS /api/v1/ws/kitchen?token=<jwt>` (`kot.created`, `kot.updated`)

## POS & GST Billing (`/api/v1/billing`)
- `GET /billing/bills`, `GET /billing/bills/{id}`
- `POST /billing/bills/from-order/{order_id}` (idempotent per order)
- `PATCH /billing/bills/{id}/discount` (requires `billing:discount`, blocked once `paid`)
- `GET /billing/bills/{id}/split-preview?ways=3` (`₹100 / 3 = ["33.34", "33.33", "33.33"]`)
- `POST /billing/bills/{id}/payments` (simulated Cash/UPI/Card, prevents overpayment, locks bill when paid)

## Inventory & Recipes (`/api/v1/inventory`)
- `GET/POST /inventory/ingredients`, `POST /inventory/ingredients/{id}/adjust`
- `GET /inventory/alerts` (low-stock and negative-stock alerts)
- `GET/POST /inventory/recipes`, `DELETE /inventory/recipes/{id}`
- `GET /inventory/movements`

## Public Direct Ordering (`/api/v1/public` — No Auth Required)
- `GET /public/restaurant/{slug}` (public menu + transparent fixed-fee policy: `₹19` flat fee)
- `POST /public/restaurant/{slug}/orders` (authoritative server-side pricing, simulated payment, enters shared KDS queue, auto-deducts inventory)
- `GET /public/orders/{order_number}` (live diner order tracker)

## Finance Reconciliation & Reports (`/api/v1/finance`)
- `POST /finance/settlements/import` (multipart CSV upload, `finance:write`)
- `GET /finance/settlements`, `GET /finance/exceptions`, `GET /finance/refunds` (`finance:read`)
- `GET /finance/reports/summary` (daily sales, sales by channel, popular dishes, payment summary, inventory health — `reports:read`)

## Controlled AI Ordering Assistant
- `POST /public/restaurant/{slug}/ai-parse` (menu-grounded natural-language parser returning strict `AIParsedOrderSchema` with rejected sold-out/unknown dishes and `requires_customer_confirmation: true`)
- `GET /ai/logs` (audit trail of AI parse requests — `audit:read`)
