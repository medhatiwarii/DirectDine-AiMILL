"""Idempotent seed data for kitchen stations."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import KitchenStation, Outlet, Restaurant

SEED_STATIONS: list[tuple[str, str]] = [
    ("main_kitchen", "Main Kitchen"),
    ("tandoor", "Tandoor"),
    ("bar", "Beverages & Bar"),
    ("dessert", "Dessert Counter"),
]


def seed_kitchen_stations(db: Session) -> dict[str, int]:
    counts = {"stations": 0}
    restaurant = db.query(Restaurant).filter_by(slug="spice-route-kitchen").first()
    outlet = db.query(Outlet).filter_by(code="SRK-IND-01").first()
    if not restaurant or not outlet:
        return counts

    for code, name in SEED_STATIONS:
        existing = db.query(KitchenStation).filter_by(outlet_id=outlet.id, code=code).first()
        if existing is None:
            db.add(
                KitchenStation(
                    restaurant_id=restaurant.id,
                    outlet_id=outlet.id,
                    code=code,
                    name=name,
                    is_active=True,
                )
            )
            counts["stations"] += 1
    db.commit()
    return counts
