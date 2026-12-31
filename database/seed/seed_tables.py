"""Idempotent seed data for restaurant floor plan tables (including Table 7 for PRD validation)."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import DiningTable, Outlet, Restaurant

SEED_TABLES: list[tuple[str, str, str, int, int, int]] = [
    ("T1", "Table 1", "Main Hall", 2, 0, 0),
    ("T2", "Table 2", "Main Hall", 4, 1, 0),
    ("T3", "Table 3", "Main Hall", 4, 2, 0),
    ("T4", "Table 4", "Main Hall", 6, 3, 0),
    ("T5", "Table 5", "Window Side", 2, 0, 1),
    ("T6", "Table 6", "Window Side", 4, 1, 1),
    ("T7", "Table 7", "Window Side", 4, 2, 1),
    ("T8", "Table 8", "Garden Patio", 4, 0, 2),
    ("T9", "Table 9", "Garden Patio", 6, 1, 2),
    ("T10", "Table 10", "Private Dining", 8, 2, 2),
]


def seed_tables_data(db: Session) -> dict[str, int]:
    """Idempotently seed Spice Route Kitchen floor plan tables."""
    counts = {"tables": 0}
    restaurant = db.query(Restaurant).filter_by(slug="spice-route-kitchen").first()
    outlet = db.query(Outlet).filter_by(code="SRK-IND-01").first()
    if not restaurant or not outlet:
        return counts

    for number, display_name, section, capacity, px, py in SEED_TABLES:
        existing = db.query(DiningTable).filter_by(outlet_id=outlet.id, table_number=number).first()
        if existing is None:
            db.add(
                DiningTable(
                    restaurant_id=restaurant.id,
                    outlet_id=outlet.id,
                    table_number=number,
                    display_name=display_name,
                    section=section,
                    capacity=capacity,
                    status="available",
                    position_x=px,
                    position_y=py,
                    is_active=True,
                )
            )
            counts["tables"] += 1

    db.commit()
    return counts
