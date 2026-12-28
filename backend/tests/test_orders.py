from decimal import Decimal

from tests.conftest import login_as


def test_dine_in_and_takeaway_orders_with_authoritative_pricing(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    waiter_headers = login_as(client, "waiter@spiceroute.in")
    kitchen_headers = login_as(client, "kitchen@spiceroute.in")

    # Seed a category, dish (₹300 @ 5% GST), modifier (+₹30), and Table 7
    cat_id = client.post(
        "/api/v1/menu/categories",
        headers=owner_headers,
        json={"name": "Curries", "display_order": 1},
    ).json()["id"]
    item = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={
            "category_id": cat_id,
            "name": "Paneer Tikka Masala",
            "price": "300.00",
            "gst_rate": "5.00",
            "is_veg": True,
        },
    ).json()
    mod = client.post(
        f"/api/v1/menu/items/{item['id']}/modifiers",
        headers=owner_headers,
        json={"name": "Extra Butter", "group_name": "Add-ons", "price_delta": "30.00"},
    ).json()
    table = client.post(
        "/api/v1/tables",
        headers=owner_headers,
        json={"table_number": "T7", "display_name": "Table 7", "section": "Window Side", "capacity": 4},
    ).json()

    # Kitchen staff cannot create orders
    assert (
        client.post(
            "/api/v1/orders",
            headers=kitchen_headers,
            json={"channel": "takeaway"},
        ).status_code
        == 403
    )

    # Dine-in order without table_id rejected
    assert (
        client.post(
            "/api/v1/orders",
            headers=waiter_headers,
            json={"channel": "dine_in"},
        ).status_code
        == 400
    )

    # Waiter creates dine-in order for Table 7 with 2x Paneer Tikka Masala + Extra Butter
    # Authoritative math: (300 + 30) * 2 = 660.00 subtotal, 5% GST = 33.00, total = 693.00
    order_res = client.post(
        "/api/v1/orders",
        headers=waiter_headers,
        json={
            "channel": "dine_in",
            "table_id": table["id"],
            "items": [
                {
                    "menu_item_id": item["id"],
                    "quantity": 2,
                    "modifier_ids": [mod["id"]],
                    "notes": "Medium spice",
                }
            ],
        },
    )
    assert order_res.status_code == 201
    order = order_res.json()
    assert order["order_number"] == "ORD-0001"
    assert Decimal(str(order["subtotal"])) == Decimal("660.00")
    assert Decimal(str(order["tax_amount"])) == Decimal("33.00")
    assert Decimal(str(order["total_amount"])) == Decimal("693.00")

    # Table 7 is now automatically occupied and lists active order ORD-0001
    tables_list = client.get("/api/v1/tables", headers=waiter_headers).json()
    t7 = next(t for t in tables_list if t["id"] == table["id"])
    assert t7["status"] == "occupied"
    assert t7["active_order"]["order_number"] == "ORD-0001"
    assert t7["active_order"]["item_count"] == 2

    # Updating menu price later does NOT alter historical order snapshot
    client.patch(
        f"/api/v1/menu/items/{item['id']}",
        headers=owner_headers,
        json={"price": "380.00"},
    )
    refetched = client.get(f"/api/v1/orders/{order['id']}", headers=waiter_headers).json()
    assert Decimal(str(refetched["items"][0]["unit_price_snapshot"])) == Decimal("300.00")
    assert Decimal(str(refetched["total_amount"])) == Decimal("693.00")

    # Waiter sends order to kitchen
    sent = client.post(f"/api/v1/orders/{order['id']}/send-to-kitchen", headers=waiter_headers)
    assert sent.status_code == 200
    assert sent.json()["status"] == "sent_to_kitchen"

    # Waiter CANNOT remove item after sent_to_kitchen (Owner/Manager only)
    order_item_id = order["items"][0]["id"]
    assert (
        client.delete(
            f"/api/v1/orders/{order['id']}/items/{order_item_id}",
            headers=waiter_headers,
        ).status_code
        == 403
    )

    # Manager CAN remove item after sent_to_kitchen
    manager_headers = login_as(client, "manager@spiceroute.in")
    removed = client.delete(
        f"/api/v1/orders/{order['id']}/items/{order_item_id}",
        headers=manager_headers,
    )
    assert removed.status_code == 200
    assert Decimal(str(removed.json()["total_amount"])) == Decimal("0.00")

    # Takeaway order works without table_id, rejects sold-out items
    client.patch(
        f"/api/v1/menu/items/{item['id']}/sold-out",
        headers=owner_headers,
        json={"is_sold_out": True},
    )
    sold_out_order = client.post(
        "/api/v1/orders",
        headers=waiter_headers,
        json={
            "channel": "takeaway",
            "customer_name": "Ramesh",
            "items": [{"menu_item_id": item["id"], "quantity": 1}],
        },
    )
    assert sold_out_order.status_code == 409
