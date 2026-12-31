from decimal import Decimal

from app.services.billing import calculate_equal_splits
from tests.conftest import login_as


def test_split_payment_three_way_rounding():
    shares = calculate_equal_splits(Decimal("100.00"), 3)
    assert shares == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]
    assert sum(shares) == Decimal("100.00")


def test_prd_table_7_bill_equals_1743_and_locks_after_payment(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    waiter_headers = login_as(client, "waiter@spiceroute.in")
    cashier_headers = login_as(client, "cashier@spiceroute.in")

    cat_id = client.post("/api/v1/menu/categories", headers=owner_headers, json={"name": "Mains"}).json()["id"]
    pbm = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Paneer Butter Masala", "price": "320.00", "gst_rate": "5.00"},
    ).json()
    bc = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Butter Chicken", "price": "390.00", "gst_rate": "5.00", "is_veg": False},
    ).json()
    naan = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Butter Naan", "price": "65.00", "gst_rate": "5.00"},
    ).json()
    fls = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={"category_id": cat_id, "name": "Fresh Lime Soda", "price": "110.00", "gst_rate": "5.00"},
    ).json()
    t7 = client.post(
        "/api/v1/tables",
        headers=owner_headers,
        json={"table_number": "T7", "display_name": "Table 7", "section": "Window Side", "capacity": 4},
    ).json()

    # 2*320 + 2*390 + 2*65 + 1*110 = 1660.00 subtotal + 5% GST (83.00 = 41.50 CGST + 41.50 SGST) = 1743.00
    order = client.post(
        "/api/v1/orders",
        headers=waiter_headers,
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

    # Generate bill (idempotent)
    bill_res = client.post(f"/api/v1/billing/bills/from-order/{order['id']}", headers=cashier_headers)
    assert bill_res.status_code == 201
    bill = bill_res.json()
    assert Decimal(bill["subtotal"]) == Decimal("1660.00")
    assert Decimal(bill["cgst_amount"]) == Decimal("41.50")
    assert Decimal(bill["sgst_amount"]) == Decimal("41.50")
    assert Decimal(bill["total_amount"]) == Decimal("1743.00")
    assert bill["status"] == "open"

    # Waiter cannot record payments
    assert (
        client.post(
            f"/api/v1/billing/bills/{bill['id']}/payments",
            headers=waiter_headers,
            json={"method": "cash", "amount": "100.00"},
        ).status_code
        == 403
    )

    # Split payment preview for 3 diners
    split = client.get(f"/api/v1/billing/bills/{bill['id']}/split-preview?ways=3", headers=cashier_headers).json()
    assert split["shares"] == ["581.00", "581.00", "581.00"]

    # Partial payment keeps bill open (partially_paid)
    p1 = client.post(
        f"/api/v1/billing/bills/{bill['id']}/payments",
        headers=cashier_headers,
        json={"method": "cash", "amount": "1000.00"},
    ).json()
    assert p1["status"] == "partially_paid"
    assert Decimal(p1["balance_due"]) == Decimal("743.00")

    # Overpayment rejected
    assert (
        client.post(
            f"/api/v1/billing/bills/{bill['id']}/payments",
            headers=cashier_headers,
            json={"method": "upi", "amount": "800.00"},
        ).status_code
        == 400
    )

    # Final UPI payment closes bill and frees Table 7 to cleaning
    p2 = client.post(
        f"/api/v1/billing/bills/{bill['id']}/payments",
        headers=cashier_headers,
        json={"method": "upi", "amount": "743.00", "reference": "SIM-UPI-743"},
    ).json()
    assert p2["status"] == "paid"
    assert Decimal(p2["balance_due"]) == Decimal("0.00")

    # Locked bill rejects further discount modifications
    assert (
        client.patch(
            f"/api/v1/billing/bills/{bill['id']}/discount",
            headers=cashier_headers,
            json={"discount_type": "flat", "discount_value": "50.00"},
        ).status_code
        == 409
    )

    t7_after = next(t for t in client.get("/api/v1/tables", headers=waiter_headers).json() if t["id"] == t7["id"])
    assert t7_after["status"] == "cleaning"
