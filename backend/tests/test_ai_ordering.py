from decimal import Decimal

from tests.conftest import login_as


def test_ai_assistant_grounds_to_menu_rejects_sold_out_and_never_invents(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    cat_id = client.post("/api/v1/menu/categories", headers=owner_headers, json={"name": "Main Course"}).json()["id"]
    pbm = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Paneer Butter Masala", "price": "320.00", "gst_rate": "5.00"},
    ).json()
    client.post(
        f"/api/v1/menu/items/{pbm['id']}/modifiers",
        headers=owner_headers,
        json={"name": "Extra Butter", "group_name": "Add-ons", "price_delta": "30.00"},
    )
    client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={
            "category_id": cat_id,
            "name": "Mango Lassi",
            "price": "150.00",
            "gst_rate": "5.00",
            "is_sold_out": True,
        },
    )

    # 1. Valid order with quantity + modifier
    res1 = client.post(
        "/api/v1/public/restaurant/spice-route-kitchen/ai-parse",
        json={"prompt": "2 Paneer Butter Masala with Extra Butter"},
    )
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["status"] == "ready_for_confirmation"
    assert d1["requires_customer_confirmation"] is True
    assert d1["items"][0]["quantity"] == 2
    assert d1["items"][0]["modifiers"][0]["name"] == "Extra Butter"
    assert Decimal(d1["estimated_subtotal"]) == Decimal("700.00")

    # 2. Mixed prompt: sold-out dish + invented/unknown dish -> rejected cleanly, never hallucinated
    res2 = client.post(
        "/api/v1/public/restaurant/spice-route-kitchen/ai-parse",
        json={"prompt": "one Paneer Butter Masala, 1 Mango Lassi and Sushi Platter"},
    )
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["status"] == "needs_clarification"
    assert len(d2["items"]) == 1
    assert d2["items"][0]["name"] == "Paneer Butter Masala"
    reasons = {r["reason"] for r in d2["rejected"]}
    assert "sold_out" in reasons
    assert "not_on_menu" in reasons
    assert len(d2["clarification_questions"]) >= 2

    # 3. Audit trail persisted
    logs = client.get("/api/v1/ai/logs", headers=owner_headers).json()
    assert len(logs) == 2
