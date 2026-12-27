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
Requires authentication. Returns Day 1 operational overview metrics (active staff count, roles count, outlet info, recent audit count, and module readiness status).
