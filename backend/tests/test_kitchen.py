from tests.conftest import login_as


def test_kot_generation_idempotency_sanitization_and_kds_flow(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    waiter_headers = login_as(client, "waiter@spiceroute.in")
    kitchen_headers = login_as(client, "kitchen@spiceroute.in")

    cat_id = client.post("/api/v1/menu/categories", headers=owner_headers, json={"name": "Mains"}).json()["id"]
    dish = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Butter Chicken", "price": "390.00", "gst_rate": "5.00", "is_veg": False},
    ).json()
    table = client.post(
        "/api/v1/tables",
        headers=owner_headers,
        json={"table_number": "T7", "display_name": "Table 7", "section": "Window Side", "capacity": 4},
    ).json()

    order = client.post(
        "/api/v1/orders",
        headers=waiter_headers,
        json={
            "channel": "dine_in",
            "table_id": table["id"],
            "customer_name": "Confidential Guest",
            "customer_phone": "+91-9999999999",
            "items": [{"menu_item_id": dish["id"], "quantity": 2, "notes": "Extra spicy"}],
        },
    ).json()

    # Send to kitchen twice -> idempotency prevents duplicate KOTs!
    assert client.post(f"/api/v1/orders/{order['id']}/send-to-kitchen", headers=waiter_headers).status_code == 200
    assert client.post(f"/api/v1/orders/{order['id']}/send-to-kitchen", headers=waiter_headers).status_code == 200

    # Waiter cannot access kitchen write endpoint
    kots = client.get("/api/v1/kitchen/kots", headers=kitchen_headers).json()
    assert len(kots) == 1
    kot = kots[0]
    assert kot["kot_number"] == "KOT-0001"
    assert kot["status"] == "queued"

    # Security check: NO billing info or customer PII exposed to kitchen users
    raw_kot = str(kot)
    assert "9999999999" not in raw_kot
    assert "Confidential Guest" not in raw_kot
    assert "390.00" not in raw_kot
    assert "total_amount" not in kot

    assert client.post(f"/api/v1/kitchen/kots/{kot['id']}/accept", headers=waiter_headers).status_code == 403

    # Kitchen lifecycle: accepted -> preparing -> ready -> completed
    assert client.post(f"/api/v1/kitchen/kots/{kot['id']}/accept", headers=kitchen_headers).json()["status"] == "accepted"
    assert client.patch(f"/api/v1/kitchen/kots/{kot['id']}/status", headers=kitchen_headers, json={"status": "preparing"}).json()["status"] == "preparing"
    ready = client.patch(f"/api/v1/kitchen/kots/{kot['id']}/status", headers=kitchen_headers, json={"status": "ready"}).json()
    assert ready["status"] == "ready"
    assert ready["ready_at"] is not None

    # Linked order reflects kitchen ready status
    order_after = client.get(f"/api/v1/orders/{order['id']}", headers=waiter_headers).json()
    assert order_after["status"] == "ready"
