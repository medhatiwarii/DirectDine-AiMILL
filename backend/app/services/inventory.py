"""Recipe-based automatic stock deduction service (idempotent per order)."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session, joinedload

from app.models.inventory import Ingredient, Recipe, StockMovement
from app.models.order import Order


def deduct_inventory_for_order(
    db: Session,
    order: Order,
    *,
    actor_user_id: str | None = None,
) -> list[dict]:
    """Deduct recipe ingredients for an order idempotently.

    Returns a list of warnings/events (including negative_stock and low_stock flags)
    so negative stock never goes unnoticed.
    """
    existing = (
        db.query(StockMovement)
        .filter(
            StockMovement.reference_type == "order",
            StockMovement.reference_id == order.id,
        )
        .first()
    )
    if existing is not None:
        return []

    events: list[dict] = []
    # Aggregate required quantities across all non-cancelled order items
    required_by_ingredient: dict[str, Decimal] = {}
    for item in order.items:
        if item.status == "cancelled" or not item.menu_item_id:
            continue
        recipes = (
            db.query(Recipe)
            .options(joinedload(Recipe.ingredient))
            .filter(Recipe.menu_item_id == item.menu_item_id)
            .all()
        )
        for rec in recipes:
            qty_needed = Decimal(rec.quantity_required) * Decimal(item.quantity)
            required_by_ingredient[rec.ingredient_id] = (
                required_by_ingredient.get(rec.ingredient_id, Decimal("0.000")) + qty_needed
            )

    for ingredient_id, qty_needed in required_by_ingredient.items():
        ing = db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
        if ing is None:
            continue
        delta = -qty_needed
        ing.current_stock = Decimal(ing.current_stock) + delta
        db.add(
            StockMovement(
                restaurant_id=order.restaurant_id,
                outlet_id=order.outlet_id,
                ingredient_id=ing.id,
                movement_type="order_deduction",
                quantity_delta=delta,
                balance_after=ing.current_stock,
                reference_type="order",
                reference_id=order.id,
                notes=f"Auto-deducted for {order.order_number} ({order.channel})",
                created_by_user_id=actor_user_id,
            )
        )
        events.append(
            {
                "ingredient_id": ing.id,
                "name": ing.name,
                "deducted": str(qty_needed),
                "balance_after": str(ing.current_stock),
                "low_stock": Decimal(ing.current_stock) <= Decimal(ing.reorder_level),
                "negative_stock": Decimal(ing.current_stock) < Decimal("0"),
            }
        )

    db.flush()
    return events
