"""End-to-end Day 6 regression test covering all three PRD case studies in one restaurant shift."""
from decimal import Decimal
from pathlib import Path

from app.services.billing import calculate_equal_splits
from tests.conftest import login_as


def test_full_shift_e2e_all_three_prd_case_studies(client):
    owner_h = login_as(client, "owner@spiceroute.in")
    waiter_h = login_as(client, "waiter@spiceroute.in")
    kitchen_h = login_as(client, "kitchen@spiceroute.in")
    cashier_h = login_as(client, "cashier@spiceroute.in")
    store_h = login_as(client, "store@spiceroute.in")
    acct_h = login_as(client, "accountant@spiceroute.in")

    # Setup menu, Table 7, and inventory recipes
    cat_id = client.post("/api/v1/menu/categories", headers=owner_h, json={"name": "Main Course"}).json()["id"]
    pbm = client.post(
        "/api/v1/menu/items",
        headers=owner_h,
        json={"category_id": cat_id, "name": "Paneer Butter Masala", "price": "320.00", "gst_rate": "5.00"},
    ).json()
    bc = client.post(
        "/api/v1/menu/items",
        headers=owner_h,
        json={"category_id": cat_id, "name": "Butter Chicken", "price": "390.00", "gst_rate": "5.00", "is_veg": False},
    ).json()
    naan = client.post(
        "/api/v1/menu/items",
        headers=owner_h,
        json={"category_id": cat_id, "name": "Butter Naan", "price": "65.00", "gst_rate": "5.00"},
    ).json()
    fls = client.post(
        "/api/v1/menu/items",
        headers=owner_h,
        json={"category_id": cat_id, "name": "Fresh Lime Soda", "price": "110.00", "gst_rate": "5.00"},
    ).json()
    biryani = client.post(
        "/api/v1/menu/items",
        headers=owner_h,
        json={"category_id": cat_id, "name": "Hyderabadi Dum Biryani", "price": "340.00", "gst_rate": "5.00"},
    ).json()

    paneer = client.post(
        "/api/v1/inventory/ingredients",
        headers=store_h,
        json={"name": "Paneer", "sku": "ING-PAN", "unit": "g", "current_stock": "1000", "reorder_level": "500"},
    ).json()
    client.post(
        "/api/v1/inventory/recipes",
        headers=store_h,
        json={"menu_item_id": pbm["id"], "ingredient_id": paneer["id"], "quantity_required": "180"},
    )
    t7 = client.post(
        "/api/v1/tables",
        headers=owner_h,
        json={"table_number": "T7", "display_name": "Table 7", "section": "Window Side", "capacity": 4},
    ).json()

    # === Case Study 1: Table 7 Dine-In Order -> KOT -> KDS Ready -> Bill ₹1,743.00 -> Paid ===
    order = client.post(
        "/api/v1/orders",
        headers=waiter_h,
        json={
            "channel": "dine_in",
            "table_id": t7["id"],
            "items": [
                {"menu_item_id": pbm["id"], "quantity": 2},
                {"menu_item_id": bc["id"], "quantity": 2},
                {"menu_item_id": naan["id"], "quantity": 2},
                {"menu_item_id": fls["id"], "quantity": 1},
            ],
        },
    ).json()
    assert client.post(f"/api/v1/orders/{order['id']}/send-to-kitchen", headers=waiter_h).status_code == 200

    kots = client.get("/api/v1/kitchen/kots", headers=kitchen_h).json()
    assert len(kots) == 1
    assert client.post(f"/api/v1/kitchen/kots/{kots[0]['id']}/accept", headers=kitchen_h).status_code == 200
    assert (
        client.patch(
            f"/api/v1/kitchen/kots/{kots[0]['id']}/status",
            headers=kitchen_h,
            json={"status": "ready"},
        ).status_code
        == 200
    )

    bill = client.post(f"/api/v1/billing/bills/from-order/{order['id']}", headers=cashier_h).json()
    assert Decimal(bill["total_amount"]) == Decimal("1743.00")
    assert Decimal(bill["cgst_amount"]) == Decimal("41.50")
    assert Decimal(bill["sgst_amount"]) == Decimal("41.50")
    assert calculate_equal_splits(Decimal("100.00"), 3) == [
        Decimal("33.34"),
        Decimal("33.33"),
        Decimal("33.33"),
    ]

    paid_bill = client.post(
        f"/api/v1/billing/bills/{bill['id']}/payments",
        headers=cashier_h,
        json={"method": "upi", "amount": "1743.00", "reference": "SIM-E2E-1743"},
    ).json()
    assert paid_bill["status"] == "paid"

    # === Case Study 2: Direct Online Order = ₹761.00 entering the SAME KDS queue ===
    ai_parse = client.post(
        "/api/v1/public/restaurant/spice-route-kitchen/ai-parse",
        json={"prompt": "1 Paneer Butter Masala and 1 Hyderabadi Dum Biryani"},
    ).json()
    assert ai_parse["status"] == "ready_for_confirmation"
    assert ai_parse["requires_customer_confirmation"] is True

    direct = client.post(
        "/api/v1/public/restaurant/spice-route-kitchen/orders",
        json={
            "customer_name": "E2E Diner",
            "customer_phone": "+91-9000011111",
            "delivery_address": "100 Feet Road, Indiranagar",
            "fulfillment": "delivery",
            "payment_method": "upi",
            "items": [
                {"menu_item_id": pbm["id"], "quantity": 1},
                {"menu_item_id": biryani["id"], "quantity": 1},
            ],
        },
    ).json()
    assert Decimal(direct["total_amount"]) == Decimal("761.00")

    all_kots = client.get("/api/v1/kitchen/kots", headers=kitchen_h).json()
    assert {k["channel"] for k in all_kots} == {"dine_in", "direct_online"}
    assert "9000011111" not in str(all_kots)

    # Inventory deducted for BOTH dine-in (2x180=360g) + direct (1x180=180g) = 540g -> 460g remaining (low stock!)
    ing_after = client.get("/api/v1/inventory/ingredients", headers=store_h).json()[0]
    assert Decimal(ing_after["current_stock"]) == Decimal("460.000")
    assert ing_after["is_low_stock"] is True

    # === Case Study 3: Settlement CSV Discrepancy ₹63.00 + Duplicate Refund ===
    csv_path = Path(__file__).resolve().parents[2] / "database" / "seed" / "sample_settlement_prd.csv"
    settlement = client.post(
        "/api/v1/finance/settlements/import",
        headers=acct_h,
        files={"file": ("sample_settlement_prd.csv", csv_path.read_bytes(), "text/csv")},
    ).json()
    assert Decimal(settlement["discrepancy_total"]) == Decimal("63.00")
    assert settlement["duplicate_refund_count"] == 1

    # === Daily Reports aggregate both channels cleanly ===
    report = client.get("/api/v1/finance/reports/summary", headers=acct_h).json()
    assert report["kpis"]["total_orders"] == 2
    assert report["kpis"]["paid_bills"] == 2
    assert Decimal(report["kpis"]["gross_sales"]) == Decimal("2504.00")  # 1743.00 + 761.00
    assert report["kpis"]["settlement_exceptions"] == 2
    assert report["inventory_summary"]["low_stock_count"] == 1
