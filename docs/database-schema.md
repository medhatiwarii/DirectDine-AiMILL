# DirectDine — Database Schema Documentation

## Day 1 Entities (Implemented & Migrated)

All tables use portable SQLAlchemy 2.0 types compatible with both **PostgreSQL 16** and **SQLite** (local fallback). String UUIDs (`VARCHAR(36)`) are used for primary keys so ID generation works identically across engines.

```mermaid
erDiagram
    restaurants ||--o{ outlets : has
    restaurants ||--o{ users : employs
    outlets ||--o{ users : assigns
    roles ||--o{ users : grants
    roles ||--o{ role_permissions : maps
    permissions ||--o{ role_permissions : includes
    users ||--o{ audit_logs : triggers
    restaurants ||--o{ audit_logs : scopes

    restaurants {
        string id PK
        string name
        string slug UK
        string gstin
        string currency
        string phone
        string email
        boolean is_active
        datetime created_at
    }

    outlets {
        string id PK
        string restaurant_id FK
        string name
        string code UK
        string address
        string city
        string state
        string pincode
        string phone
        boolean is_active
        datetime created_at
    }

    roles {
        string id PK
        string name UK
        string display_name
        string description
        boolean is_system
    }

    permissions {
        string id PK
        string code UK
        string module
        string description
    }

    role_permissions {
        string role_id PK,FK
        string permission_id PK,FK
    }

    users {
        string id PK
        string restaurant_id FK
        string outlet_id FK
        string role_id FK
        string full_name
        string email UK
        string phone
        string password_hash
        boolean is_active
        datetime last_login_at
        datetime created_at
        datetime updated_at
    }

    audit_logs {
        string id PK
        string restaurant_id FK
        string outlet_id FK
        string actor_user_id FK
        string action
        string entity_type
        string entity_id
        json metadata_json
        string ip_address
        datetime created_at
    }
```

## Implemented Entities (Days 1–5 — 27 PostgreSQL Tables)

Migration head: **`20261230_0009`**

- **Day 1 (`20261227_0001`):** `restaurants`, `outlets`, `roles`, `permissions`, `role_permissions`, `users`, `audit_logs`
- **Day 2 (`20261228_0002`–`0004`):** `menu_categories`, `menu_items`, `menu_item_versions`, `modifiers`, `dining_tables`, `orders`, `order_items`
- **Day 3 (`20261229_0005`–`0006`):** `kitchen_stations`, `kots`, `bills`, `bill_items`, `payments`
- **Day 4 (`20261229_0007`):** `ingredients`, `recipes`, `stock_movements`
- **Day 5 (`20261230_0008`–`0009`):** `settlements`, `settlement_lines`, `refunds`, `ai_order_logs`
