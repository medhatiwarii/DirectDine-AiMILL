from decimal import Decimal

from tests.conftest import login_as


def test_recipe_auto_deduction_low_stock_and_negative_alert(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    store_headers = login_as(client, "store@spiceroute.in")
    waiter_headers = login_as(client, "waiter@spiceroute.in")

    cat_id = client.post("/api/v1/menu/categories", headers=owner_headers, json={"name": "Mains"}).json()["id"]
    dish = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Paneer Butter Masala", "price": "320.00", "gst_rate": "5.00"},
    ).json()

    # Store keeper creates Paneer with 300g stock (reorder level 200g)
    ing = client.post(
        "/api/v1/inventory/ingredients",
        headers=store_headers,
        json={"name": "Paneer", "sku": "ING-PAN", "unit": "g", "current_stock": "300", "reorder_level": "200"},
    ).json()
    client.post(
        "/api/v1/inventory/recipes",
        headers=store_headers,
        json={"menu_item_id": dish["id"], "ingredient_id": ing["id"], "quantity_required": "180"},
    )

    # Order 2 portions (= 360g needed -> pushes 300g to -60g!)
    order = client.post(
        "/api/v1/orders",
        headers=waiter_headers,
        json={"channel": "takeaway", "items": [{"menu_item_id": dish["id"], "quantity": 2}]},
    ).json()

    # Send to kitchen twice -> stock deducted ONCE (idempotent!)
    assert client.post(f"/api/v1/orders/{order['id']}/send-to-kitchen", headers=waiter_headers).status_code == 200
    assert client.post(f"/api/v1/orders/{order['id']}/send-to-kitchen", headers=waiter_headers).status_code == 200

    alerts = client.get("/api/v1/inventory/alerts", headers=store_headers).json()
    assert len(alerts) == 1
    assert Decimal(alerts[0]["current_stock"]) == Decimal("-60.000")
    assert alerts[0]["is_negative_stock"] is True
    assert alerts[0]["is_low_stock"] is True

    # Restock +500g -> back to 440g (no longer negative or low)
    restocked = client.post(
        f"/api/v1/inventory/ingredients/{ing['id']}/adjust",
        headers=store_headers,
        json={"movement_type": "purchase", "quantity_delta": "500", "notes": "Morning dairy delivery"},
    ).json()
    assert Decimal(restocked["current_stock"]) == Decimal("440.000")
    assert restocked["is_negative_stock"] is False

    movements = client.get("/api/v1/inventory/movements", headers=store_headers).json()
    assert any(m["movement_type"] == "order_deduction" for m in movements)
