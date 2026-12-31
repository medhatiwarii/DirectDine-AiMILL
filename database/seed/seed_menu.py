"""Idempotent seed data for Day 2 operational foundation (menu, modifiers, and floor tables)."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import MenuCategory, MenuItem, MenuItemVersion, Modifier, Outlet, Restaurant, User

SEED_MENU: list[dict] = [
    {
        "name": "Starters",
        "description": "Tandoor appetizers and crispy small plates",
        "display_order": 1,
        "items": [
            {
                "name": "Paneer Tikka",
                "description": "Charcoal-grilled cottage cheese marinated in spiced yogurt",
                "price": Decimal("280.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "tandoor",
                "modifiers": [("Extra Mint Chutney", "Add-ons", Decimal("25.00")), ("Less Spicy", "Spice Level", Decimal("0.00"))],
            },
            {
                "name": "Chicken Malai Kebab",
                "description": "Creamy cashew-cardamom skewered chicken from the tandoor",
                "price": Decimal("340.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": False,
                "station": "tandoor",
                "modifiers": [("Extra Cheese Glaze", "Add-ons", Decimal("40.00"))],
            },
            {
                "name": "Crispy Corn Pepper",
                "description": "Golden sweet corn tossed with crushed pepper and scallions",
                "price": Decimal("220.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "main_kitchen",
                "modifiers": [("Jain Style", "Preferences", Decimal("0.00"))],
            },
        ],
    },
    {
        "name": "Main Course",
        "description": "Slow-simmered Indian curries and house classics",
        "display_order": 2,
        "items": [
            {
                "name": "Paneer Butter Masala",
                "description": "Rich tomato-cashew butter gravy with soft paneer cubes",
                "price": Decimal("320.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "main_kitchen",
                "modifiers": [("Extra Butter", "Add-ons", Decimal("30.00")), ("Medium Spicy", "Spice Level", Decimal("0.00"))],
            },
            {
                "name": "Butter Chicken",
                "description": "Tandoor-roasted chicken folded into velvety makhani sauce",
                "price": Decimal("390.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": False,
                "station": "main_kitchen",
                "modifiers": [("Boneless", "Preferences", Decimal("30.00")), ("Extra Gravy", "Add-ons", Decimal("45.00"))],
            },
            {
                "name": "Dal Makhani",
                "description": "Black lentils simmered overnight with cream and butter",
                "price": Decimal("270.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "main_kitchen",
                "modifiers": [("Extra Ghee Tadka", "Add-ons", Decimal("35.00"))],
            },
        ],
    },
    {
        "name": "Breads & Rice",
        "description": "Fresh tandoor flatbreads and aromatic biryanis",
        "display_order": 3,
        "items": [
            {
                "name": "Butter Naan",
                "description": "Leavened clay-oven flatbread brushed with cultured butter",
                "price": Decimal("65.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "tandoor",
                "modifiers": [("Garlic Topping", "Add-ons", Decimal("20.00"))],
            },
            {
                "name": "Hyderabadi Dum Biryani",
                "description": "Fragrant basmati rice layered with saffron and house masala",
                "price": Decimal("340.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "main_kitchen",
                "modifiers": [("Extra Raita", "Add-ons", Decimal("30.00")), ("Spicy Masala", "Spice Level", Decimal("0.00"))],
            },
            {
                "name": "Chicken Dum Biryani",
                "description": "Slow-cooked spiced chicken layered with aged basmati",
                "price": Decimal("410.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": False,
                "station": "main_kitchen",
                "modifiers": [("Boiled Egg Add-on", "Add-ons", Decimal("25.00")), ("Extra Mirchi Ka Salan", "Add-ons", Decimal("30.00"))],
            },
        ],
    },
    {
        "name": "Beverages & Desserts",
        "description": "Coolers, chai, coffee, and classic Indian sweets",
        "display_order": 4,
        "items": [
            {
                "name": "Fresh Lime Soda",
                "description": "Sparkling citrus refresher served sweet, salted, or mixed",
                "price": Decimal("110.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "bar",
                "modifiers": [("Sweet", "Preference", Decimal("0.00")), ("Salted", "Preference", Decimal("0.00")), ("Mixed", "Preference", Decimal("0.00"))],
            },
            {
                "name": "Mango Lassi",
                "description": "Thick Alphonso mango and chilled yogurt blend",
                "price": Decimal("150.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "bar",
                "modifiers": [("Dry Fruit Garnish", "Add-ons", Decimal("35.00"))],
            },
            {
                "name": "Gulab Jamun",
                "description": "Warm milk-solid dumplings steeped in cardamom rose syrup",
                "price": Decimal("140.00"),
                "gst_rate": Decimal("5.00"),
                "is_veg": True,
                "station": "dessert",
                "modifiers": [("Vanilla Ice Cream Scoop", "Add-ons", Decimal("60.00"))],
            },
        ],
    },
]


def seed_menu_data(db: Session) -> dict[str, int]:
    """Idempotently seed Spice Route Kitchen's menu, modifiers, and v1 price history."""
    counts = {"categories": 0, "items": 0, "modifiers": 0}
    restaurant = db.query(Restaurant).filter_by(slug="spice-route-kitchen").first()
    outlet = db.query(Outlet).filter_by(code="SRK-IND-01").first()
    owner = db.query(User).filter_by(email="owner@spiceroute.in").first()
    if not restaurant or not outlet:
        return counts

    for cat_def in SEED_MENU:
        cat = (
            db.query(MenuCategory)
            .filter_by(outlet_id=outlet.id, name=cat_def["name"])
            .first()
        )
        if cat is None:
            cat = MenuCategory(
                restaurant_id=restaurant.id,
                outlet_id=outlet.id,
                name=cat_def["name"],
                description=cat_def["description"],
                display_order=cat_def["display_order"],
                is_active=True,
            )
            db.add(cat)
            db.flush()
            counts["categories"] += 1

        for item_def in cat_def["items"]:
            item = (
                db.query(MenuItem)
                .filter_by(outlet_id=outlet.id, name=item_def["name"])
                .first()
            )
            if item is None:
                item = MenuItem(
                    restaurant_id=restaurant.id,
                    outlet_id=outlet.id,
                    category_id=cat.id,
                    name=item_def["name"],
                    description=item_def["description"],
                    price=item_def["price"],
                    gst_rate=item_def["gst_rate"],
                    is_veg=item_def["is_veg"],
                    is_sold_out=False,
                    is_active=True,
                    station=item_def["station"],
                    current_version=1,
                )
                db.add(item)
                db.flush()
                counts["items"] += 1

                db.add(
                    MenuItemVersion(
                        menu_item_id=item.id,
                        version_number=1,
                        name_snapshot=item.name,
                        price_snapshot=item.price,
                        gst_rate_snapshot=item.gst_rate,
                        changed_by_user_id=owner.id if owner else None,
                        change_reason="Initial seeded menu",
                    )
                )

            existing_mod_names = {m.name for m in item.modifiers}
            for mod_name, mod_group, mod_price in item_def["modifiers"]:
                if mod_name not in existing_mod_names:
                    db.add(
                        Modifier(
                            menu_item_id=item.id,
                            name=mod_name,
                            group_name=mod_group,
                            price_delta=mod_price,
                            is_available=True,
                        )
                    )
                    counts["modifiers"] += 1

    db.commit()
    return counts
