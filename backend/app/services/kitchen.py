"""KOT generation service with idempotency and strict kitchen data sanitization."""
from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.kitchen import KOT
from app.models.order import Order


def serialize_kot(kot: KOT) -> dict:
    """Return a sanitized KOT payload — strictly excludes prices, GST, and customer PII."""
    return {
        "id": kot.id,
        "kot_number": kot.kot_number,
        "order_id": kot.order_id,
        "order_number": kot.order.order_number if kot.order else "",
        "channel": kot.channel,
        "table_label": kot.table_label,
        "status": kot.status,
        "items": kot.items_json or [],
        "notes": kot.notes,
        "accepted_at": kot.accepted_at.isoformat() if kot.accepted_at else None,
        "preparing_at": kot.preparing_at.isoformat() if kot.preparing_at else None,
        "ready_at": kot.ready_at.isoformat() if kot.ready_at else None,
        "completed_at": kot.completed_at.isoformat() if kot.completed_at else None,
        "created_at": kot.created_at.isoformat() if kot.created_at else None,
        "updated_at": kot.updated_at.isoformat() if kot.updated_at else None,
    }


def create_kot_for_order(db: Session, order: Order, *, idempotency_key: str | None = None) -> tuple[KOT, bool]:
    """Create a KOT for an order idempotently. Returns (kot, created_bool)."""
    active_items = [it for it in order.items if it.status != "cancelled"]
    item_ids_sig = ",".join(sorted(it.id for it in active_items))
    key = idempotency_key or f"order:{order.id}:{len(active_items)}:{hash(item_ids_sig) & 0xFFFFFFFF}"

    existing = db.query(KOT).filter(KOT.idempotency_key == key).first()
    if existing is not None:
        return existing, False

    count = db.query(func.count(KOT.id)).filter(KOT.outlet_id == order.outlet_id).scalar() or 0
    kot_number = f"KOT-{int(count) + 1:04d}"

    if order.channel == "dine_in" and order.table is not None:
        table_label = f"{order.table.table_number} · {order.table.display_name}"
    elif order.channel == "direct_online":
        table_label = "Direct Online"
    else:
        table_label = "Takeaway"

    sanitized_items = [
        {
            "order_item_id": it.id,
            "name": it.item_name_snapshot,
            "quantity": it.quantity,
            "modifiers": [m.get("name", "") for m in (it.modifiers_json or []) if m.get("name")],
            "notes": it.notes,
            "station": it.station,
            "status": it.status,
        }
        for it in active_items
    ]

    kot = KOT(
        restaurant_id=order.restaurant_id,
        outlet_id=order.outlet_id,
        order_id=order.id,
        kot_number=kot_number,
        idempotency_key=key,
        channel=order.channel,
        table_label=table_label,
        status="queued",
        items_json=sanitized_items,
        notes=order.notes,
    )
    db.add(kot)
    db.flush()
    return kot, True
