"""Seed database with demo restaurant, outlet, 7 RBAC roles, permissions, and staff accounts.

Usage (from repository root):
    python -m database.seed.seed
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.orm import Session

from app.core.database import SessionLocal, get_safe_database_target, verify_database_connection
from app.core.security import hash_password
from app.models import AuditLog, Outlet, Permission, Restaurant, Role, User

DEMO_PASSWORD = "DirectDine@123"

PERMISSIONS_CATALOG: list[tuple[str, str, str]] = [
    ("dashboard:read", "dashboard", "View operational dashboard summary"),
    ("staff:read", "staff", "View staff directory"),
    ("staff:write", "staff", "Create and activate/deactivate staff accounts"),
    ("roles:read", "roles", "View roles and permissions matrix"),
    ("audit:read", "audit", "View system audit logs"),
    ("menu:read", "menu", "View menu categories, items, and prices"),
    ("menu:write", "menu", "Create, edit, delete menu items and sold-out flags"),
    ("tables:read", "tables", "View restaurant floor plan and tables"),
    ("tables:write", "tables", "Manage tables and update table status"),
    ("orders:read", "orders", "View dine-in, takeaway, and direct orders"),
    ("orders:write", "orders", "Create and modify active orders"),
    ("kitchen:read", "kitchen", "View Kitchen Display System and KOT queue"),
    ("kitchen:write", "kitchen", "Accept KOTs and update preparation status"),
    ("billing:read", "billing", "View bills, GST breakdowns, and payments"),
    ("billing:write", "billing", "Generate bills, split bills, and record payments"),
    ("billing:discount", "billing", "Apply authorized discounts to bills"),
    ("inventory:read", "inventory", "View ingredients, recipes, and stock alerts"),
    ("inventory:write", "inventory", "Manage ingredients, recipes, and stock adjustments"),
    ("finance:read", "finance", "View settlements, refunds, and financial reports"),
    ("finance:write", "finance", "Import settlement CSVs and reconcile exceptions"),
    ("reports:read", "reports", "View daily sales, channels, and dish analytics"),
]

ROLE_DEFINITIONS: dict[str, dict[str, object]] = {
    "owner": {
        "display_name": "Owner",
        "description": "Full administrative access across restaurant operations, staff, billing, and finance.",
        "permissions": [p[0] for p in PERMISSIONS_CATALOG],
    },
    "manager": {
        "display_name": "Manager",
        "description": "Oversees floor operations, menu, orders, staff directory, inventory, and reports.",
        "permissions": [
            "dashboard:read",
            "staff:read",
            "roles:read",
            "menu:read",
            "menu:write",
            "tables:read",
            "tables:write",
            "orders:read",
            "orders:write",
            "kitchen:read",
            "kitchen:write",
            "billing:read",
            "billing:write",
            "billing:discount",
            "inventory:read",
            "inventory:write",
            "reports:read",
        ],
    },
    "cashier": {
        "display_name": "Cashier",
        "description": "Handles POS billing, GST calculations, split bills, and payment collection.",
        "permissions": [
            "dashboard:read",
            "menu:read",
            "tables:read",
            "orders:read",
            "billing:read",
            "billing:write",
            "billing:discount",
        ],
    },
    "waiter": {
        "display_name": "Waiter",
        "description": "Opens tables, takes dine-in/takeaway orders, and tracks kitchen readiness.",
        "permissions": [
            "dashboard:read",
            "menu:read",
            "tables:read",
            "tables:write",
            "orders:read",
            "orders:write",
        ],
    },
    "kitchen_staff": {
        "display_name": "Kitchen Staff",
        "description": "Operates the Kitchen Display System and updates KOT preparation status.",
        "permissions": [
            "dashboard:read",
            "kitchen:read",
            "kitchen:write",
        ],
    },
    "store_keeper": {
        "display_name": "Store Keeper",
        "description": "Manages raw ingredients, recipes, stock adjustments, and low-stock alerts.",
        "permissions": [
            "dashboard:read",
            "menu:read",
            "inventory:read",
            "inventory:write",
        ],
    },
    "accountant": {
        "display_name": "Accountant",
        "description": "Reconciles settlement CSVs, audits refunds, and monitors sales & tax reports.",
        "permissions": [
            "dashboard:read",
            "audit:read",
            "billing:read",
            "finance:read",
            "finance:write",
            "reports:read",
        ],
    },
}

DEMO_STAFF: list[tuple[str, str, str, str]] = [
    ("Aarav Mehta", "owner@spiceroute.in", "+91-9845011101", "owner"),
    ("Priya Nair", "manager@spiceroute.in", "+91-9845011102", "manager"),
    ("Rohan Kulkarni", "cashier@spiceroute.in", "+91-9845011103", "cashier"),
    ("Ananya Verma", "waiter@spiceroute.in", "+91-9845011104", "waiter"),
    ("Vikram Chef", "kitchen@spiceroute.in", "+91-9845011105", "kitchen_staff"),
    ("Suresh Gowda", "store@spiceroute.in", "+91-9845011106", "store_keeper"),
    ("Neha Iyer", "accountant@spiceroute.in", "+91-9845011107", "accountant"),
]


def seed_database(db: Session) -> dict[str, int]:
    """Idempotently seed foundational restaurant, outlet, roles, permissions, and staff."""
    created_counts = {"restaurants": 0, "outlets": 0, "permissions": 0, "roles": 0, "users": 0}

    restaurant = db.query(Restaurant).filter_by(slug="spice-route-kitchen").first()
    if restaurant is None:
        restaurant = Restaurant(
            name="Spice Route Kitchen",
            slug="spice-route-kitchen",
            gstin="29AABCS1429B1Z5",
            currency="INR",
            phone="+91-80-4123-8800",
            email="hello@spiceroute.in",
            is_active=True,
        )
        db.add(restaurant)
        db.flush()
        created_counts["restaurants"] += 1

    outlet = db.query(Outlet).filter_by(code="SRK-IND-01").first()
    if outlet is None:
        outlet = Outlet(
            restaurant_id=restaurant.id,
            name="Indiranagar Flagship",
            code="SRK-IND-01",
            address="100 Feet Road, HAL 2nd Stage, Indiranagar",
            city="Bengaluru",
            state="Karnataka",
            pincode="560038",
            phone="+91-80-4123-8801",
            is_active=True,
        )
        db.add(outlet)
        db.flush()
        created_counts["outlets"] += 1

    perm_map: dict[str, Permission] = {}
    for code, module, description in PERMISSIONS_CATALOG:
        perm = db.query(Permission).filter_by(code=code).first()
        if perm is None:
            perm = Permission(code=code, module=module, description=description)
            db.add(perm)
            db.flush()
            created_counts["permissions"] += 1
        perm_map[code] = perm

    role_map: dict[str, Role] = {}
    for role_name, definition in ROLE_DEFINITIONS.items():
        role = db.query(Role).filter_by(name=role_name).first()
        if role is None:
            role = Role(
                name=role_name,
                display_name=str(definition["display_name"]),
                description=str(definition["description"]),
                is_system=True,
            )
            db.add(role)
            db.flush()
            created_counts["roles"] += 1
        target_perms = [perm_map[code] for code in definition["permissions"]]  # type: ignore[index]
        existing_codes = {p.code for p in role.permissions}
        if existing_codes != {p.code for p in target_perms}:
            role.permissions = target_perms
        role_map[role_name] = role

    owner_user = None
    for full_name, email, phone, role_name in DEMO_STAFF:
        user = db.query(User).filter_by(email=email).first()
        if user is None:
            user = User(
                restaurant_id=restaurant.id,
                outlet_id=outlet.id,
                role_id=role_map[role_name].id,
                full_name=full_name,
                email=email,
                phone=phone,
                password_hash=hash_password(DEMO_PASSWORD),
                is_active=True,
            )
            db.add(user)
            db.flush()
            created_counts["users"] += 1
        if role_name == "owner":
            owner_user = user

    if any(created_counts.values()):
        db.add(
            AuditLog(
                restaurant_id=restaurant.id,
                outlet_id=outlet.id,
                actor_user_id=owner_user.id if owner_user else None,
                action="system.seeded",
                entity_type="outlet",
                entity_id=outlet.id,
                metadata_json={"created": created_counts},
            )
        )

    db.commit()
    return created_counts


def main() -> None:
    from database.seed.seed_inventory import seed_inventory_data
    from database.seed.seed_kitchen import seed_kitchen_stations
    from database.seed.seed_menu import seed_menu_data
    from database.seed.seed_tables import seed_tables_data

    verify_database_connection()
    target = get_safe_database_target()
    db = SessionLocal()
    try:
        counts = seed_database(db)
        menu_counts = seed_menu_data(db)
        table_counts = seed_tables_data(db)
        kitchen_counts = seed_kitchen_stations(db)
        inventory_counts = seed_inventory_data(db)
        print(
            f"DirectDine seed complete on {target}: "
            f"auth={counts}, menu={menu_counts}, tables={table_counts}, "
            f"kitchen={kitchen_counts}, inventory={inventory_counts}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
