from decimal import Decimal

from tests.conftest import login_as


def test_prd_direct_order_equals_761_enters_shared_kds_and_deducts_inventory(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    store_headers = login_as(client, "store@spiceroute.in")
    kitchen_headers = login_as(client, "kitchen@spiceroute.in")

    cat_id = client.post("/api/v1/menu/categories", headers=owner_headers, json={"name": "Main Course"}).json()["id"]
    pbm = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Paneer Butter Masala", "price": "320.00", "gst_rate": "5.00"},
    ).json()
    biryani = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Hyderabadi Dum Biryani", "price": "340.00", "gst_rate": "5.00"},
    ).json()

    paneer = client.post(
        "/api/v1/inventory/ingredients",
        headers=store_headers,
        json={"name": "Paneer", "sku": "ING-PAN", "unit": "g", "current_stock": "1000", "reorder_level": "200"},
    ).json()
    client.post(
        "/api/v1/inventory/recipes",
        headers=store_headers,
        json={"menu_item_id": pbm["id"], "ingredient_id": paneer["id"], "quantity_required": "180"},
    )

    # Public page loads without authentication
    pub = client.get("/api/v1/public/restaurant/spice-route-kitchen")
    assert pub.status_code == 200
    assert pub.json()["pricing_policy"]["platform_fee"] == "19.00"

    # Place direct order (server ignores any client-tampered price!)
    # 320 + 340 = 660 subtotal + 33 GST (16.50 CGST + 16.50 SGST) + 19 fixed fee + 49 delivery = ₹761.00!
    res = client.post(
        "/api/v1/public/restaurant/spice-route-kitchen/orders",
        json={
            "customer_name": "Aditi Sharma",
            "customer_phone": "+91-9880012345",
            "delivery_address": "12th Main, Indiranagar, Bengaluru",
            "fulfillment": "delivery",
            "payment_method": "upi",
            "items": [
                {"menu_item_id": pbm["id"], "quantity": 1, "unit_price": "1.00"},
                {"menu_item_id": biryani["id"], "quantity": 1},
            ],
        },
    )
    assert res.status_code == 201
    order = res.json()
    assert Decimal(order["subtotal"]) == Decimal("660.00")
    assert Decimal(order["cgst_amount"]) == Decimal("16.50")
    assert Decimal(order["sgst_amount"]) == Decimal("16.50")
    assert Decimal(order["platform_fee"]) == Decimal("19.00")
    assert Decimal(order["delivery_fee"]) == Decimal("49.00")
    assert Decimal(order["total_amount"]) == Decimal("761.00")
    assert order["payment_status"] == "paid_simulated"

    # Enters the EXACT SAME kitchen queue (KDS) without exposing guest phone/name!
    kots = client.get("/api/v1/kitchen/kots", headers=kitchen_headers).json()
    assert len(kots) == 1
    assert kots[0]["channel"] == "direct_online"
    assert "9880012345" not in str(kots[0])
    assert "Aditi Sharma" not in str(kots[0])

    # Inventory auto-deducted: 1000 - 180 = 820g
    ings = client.get("/api/v1/inventory/ingredients", headers=store_headers).json()
    assert Decimal(ings[0]["current_stock"]) == Decimal("820.000")

    # Public order tracker returns live status
    track = client.get(f"/api/v1/public/orders/{order['order_number']}").json()
    assert track["kitchen_status"] == "queued"
    assert Decimal(track["total_amount"]) == Decimal("761.00")
