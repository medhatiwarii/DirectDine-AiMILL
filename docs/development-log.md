# DirectDine — Development Log

## Day 3 & Day 4 — 2026-12-29 — Kitchen, POS Billing, Inventory & Direct Ordering

### Day 3 (`v0.3.0-kitchen-pos`)
- **Kitchen Display & KOT (`feature/kitchen-display`, commit `679449b`):**
  - Migration `20261229_0005`: `kitchen_stations`, `kots`.
  - Idempotent KOT creation linked to `POST /api/v1/orders/{id}/send-to-kitchen`.
  - Real-time WebSocket broadcast hub (`WS /api/v1/ws/kitchen`) pushing `kot.created` and `kot.updated` events per outlet.
  - Strict sanitization: kitchen payloads never include prices, GST, or guest phone/name.
  - `KitchenDisplayPage` UI with live status columns (`Queued`, `Accepted`, `Preparing`, `Ready`).
- **POS & GST Billing (`feature/pos-billing`, commit `4e0c151`):**
  - Migration `20261229_0006`: `bills`, `bill_items`, `payments`.
  - Exact `Decimal` CGST/SGST calculation, authorized discounts (`billing:discount`), and finalized-bill locking (`409` on edits after paid).
  - Paisa-accurate equal split helper verified: **`₹100.00 / 3 = [₹33.34, ₹33.33, ₹33.33]`**.
  - PRD Table 7 validation verified: `2× Paneer Butter Masala + 2× Butter Chicken + 2× Butter Naan + 1× Fresh Lime Soda` = `₹1,660.00 + ₹41.50 CGST + ₹41.50 SGST = ₹1,743.00`.
  - Simulated Cash / UPI / Card payments clearly labeled as simulated.

### Day 4 (`v0.4.0-direct-ordering`)
- **Recipe-Based Inventory (`feature/inventory`, commit `2bd8464`):**
  - Migration `20261229_0007`: `ingredients`, `recipes`, `stock_movements`.
  - Idempotent automatic stock deduction on order confirmation (`send-to-kitchen` and direct online checkout).
  - Explicit `is_low_stock` and `is_negative_stock` alert flags so negative stock never goes unnoticed.
  - Seeded 11 realistic ingredients and 24 recipe links (`database/seed/seed_inventory.py`).
- **Direct Ordering Network (`feature/direct-ordering`):**
  - Public unauthenticated storefront `/order/spice-route-kitchen` backed by `/api/v1/public/restaurant/{slug}`.
  - Transparent fixed-fee policy (`₹19.00` flat fee + `₹49.00` delivery fee vs 25–30% aggregator commission).
  - Server-side authoritative pricing ignores any tampered client totals.
  - Direct orders enter the **exact same kitchen queue (KDS)** with `channel="direct_online"` and auto-deduct recipe inventory.
  - PRD Direct Order validation verified: `1× Paneer Butter Masala (₹320) + 1× Hyderabadi Dum Biryani (₹340) = ₹660 + ₹33 GST (₹16.50 CGST + ₹16.50 SGST) + ₹19 fixed fee + ₹49 delivery = ₹761.00`.

### Pending Work for Day 5
- Settlement CSV import, expected vs received reconciliation (`₹63.00` discrepancy + duplicate refund detection).
- Daily sales, sales by channel, popular dishes, payment & inventory summary reports.
- Controlled AI ordering assistant with strict menu grounding, schema validation, and explicit confirmation.

---

## Day 2 — 2026-12-28 — Menu, Floor Plan & Order Management (`v0.2.0-menu-orders`)
- Menu Management (`feature/menu-management`, commit `ecca87e`): migration `20261228_0002`, 4 categories, 12 dishes, 19 modifiers, price versioning.
- Table Management (`feature/table-management`, commit `8512a58`): migration `20261228_0003`, 10 tables including `T7`.
- Order Management (`feature/order-management`, commit `6ec3497`): migration `20261228_0004`, dine-in/takeaway orders with server-side totals.

## Day 1 — 2026-12-27 — Foundation, Auth & PostgreSQL 19 (`v0.1.0-foundation`)
- Monorepo scaffold, JWT auth, 7 RBAC roles, 21 permissions, audit logging, PostgreSQL 19 (`psycopg` v3) integration (`0c45e54`).
