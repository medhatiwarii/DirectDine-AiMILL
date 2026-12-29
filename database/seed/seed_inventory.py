"""Idempotent seed data for ingredients and dish recipes."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Ingredient, MenuItem, Outlet, Recipe, Restaurant

SEED_INGREDIENTS: list[tuple[str, str, str, Decimal, Decimal, Decimal]] = [
    ("Paneer", "ING-PAN", "g", Decimal("4000.000"), Decimal("800.000"), Decimal("0.4500")),
    ("Chicken Breast", "ING-CHK", "g", Decimal("5000.000"), Decimal("1000.000"), Decimal("0.3800")),
    ("Basmati Rice", "ING-RICE", "g", Decimal("8000.000"), Decimal("1500.000"), Decimal("0.1400")),
    ("Tomato Puree", "ING-TOM", "ml", Decimal("6000.000"), Decimal("1000.000"), Decimal("0.1200")),
    ("Butter", "ING-BUT", "g", Decimal("2500.000"), Decimal("500.000"), Decimal("0.6000")),
    ("Fresh Cream", "ING-CRM", "ml", Decimal("2000.000"), Decimal("400.000"), Decimal("0.3000")),
    ("Maida Flour", "ING-FLR", "g", Decimal("5000.000"), Decimal("1000.000"), Decimal("0.0600")),
    ("Black Lentils (Urad)", "ING-DAL", "g", Decimal("3000.000"), Decimal("600.000"), Decimal("0.1800")),
    ("Fresh Limes", "ING-LIM", "pcs", Decimal("60.000"), Decimal("15.000"), Decimal("5.0000")),
    ("Alphonso Mango Pulp", "ING-MNG", "ml", Decimal("1800.000"), Decimal("400.000"), Decimal("0.3500")),
    ("Khoya", "ING-KHY", "g", Decimal("1000.000"), Decimal("250.000"), Decimal("0.5500")),
]

SEED_RECIPES: dict[str, list[tuple[str, Decimal]]] = {
    "Paneer Butter Masala": [("ING-PAN", Decimal("180")), ("ING-TOM", Decimal("150")), ("ING-BUT", Decimal("30")), ("ING-CRM", Decimal("40"))],
    "Paneer Tikka": [("ING-PAN", Decimal("160")), ("ING-BUT", Decimal("15"))],
    "Butter Chicken": [("ING-CHK", Decimal("200")), ("ING-TOM", Decimal("160")), ("ING-BUT", Decimal("35")), ("ING-CRM", Decimal("45"))],
    "Dal Makhani": [("ING-DAL", Decimal("120")), ("ING-BUT", Decimal("30")), ("ING-CRM", Decimal("35"))],
    "Butter Naan": [("ING-FLR", Decimal("100")), ("ING-BUT", Decimal("12"))],
    "Hyderabadi Dum Biryani": [("ING-RICE", Decimal("200")), ("ING-BUT", Decimal("20"))],
    "Chicken Dum Biryani": [("ING-RICE", Decimal("200")), ("ING-CHK", Decimal("180")), ("ING-BUT", Decimal("20"))],
    "Fresh Lime Soda": [("ING-LIM", Decimal("1"))],
    "Mango Lassi": [("ING-MNG", Decimal("120")), ("ING-CRM", Decimal("20"))],
    "Gulab Jamun": [("ING-KHY", Decimal("80"))],
}


def seed_inventory_data(db: Session) -> dict[str, int]:
    counts = {"ingredients": 0, "recipes": 0}
    restaurant = db.query(Restaurant).filter_by(slug="spice-route-kitchen").first()
    outlet = db.query(Outlet).filter_by(code="SRK-IND-01").first()
    if not restaurant or not outlet:
        return counts

    ing_map: dict[str, Ingredient] = {}
    for name, sku, unit, stock, reorder, cost in SEED_INGREDIENTS:
        ing = db.query(Ingredient).filter_by(outlet_id=outlet.id, sku=sku).first()
        if ing is None:
            ing = Ingredient(
                restaurant_id=restaurant.id,
                outlet_id=outlet.id,
                name=name,
                sku=sku,
                unit=unit,
                current_stock=stock,
                reorder_level=reorder,
                unit_cost=cost,
                is_active=True,
            )
            db.add(ing)
            db.flush()
            counts["ingredients"] += 1
        ing_map[sku] = ing

    for dish_name, links in SEED_RECIPES.items():
        dish = db.query(MenuItem).filter_by(outlet_id=outlet.id, name=dish_name).first()
        if dish is None:
            continue
        for sku, qty in links:
            ing = ing_map.get(sku)
            if ing is None:
                continue
            existing = db.query(Recipe).filter_by(menu_item_id=dish.id, ingredient_id=ing.id).first()
            if existing is None:
                db.add(Recipe(menu_item_id=dish.id, ingredient_id=ing.id, quantity_required=qty))
                counts["recipes"] += 1

    db.commit()
    return counts
