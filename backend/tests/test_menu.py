from decimal import Decimal

from tests.conftest import login_as


def test_menu_crud_versioning_and_rbac(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    waiter_headers = login_as(client, "waiter@spiceroute.in")
    kitchen_headers = login_as(client, "kitchen@spiceroute.in")

    # Kitchen staff does not have menu:read
    assert client.get("/api/v1/menu/categories", headers=kitchen_headers).status_code == 403

    # Waiter cannot create categories (menu:write required)
    assert (
        client.post(
            "/api/v1/menu/categories",
            headers=waiter_headers,
            json={"name": "Unauthorized Cat", "display_order": 1},
        ).status_code
        == 403
    )

    # Owner creates a category
    cat_res = client.post(
        "/api/v1/menu/categories",
        headers=owner_headers,
        json={"name": "Main Course", "description": "Curries & gravies", "display_order": 1},
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.json()["id"]

    # Duplicate category returns 409
    assert (
        client.post(
            "/api/v1/menu/categories",
            headers=owner_headers,
            json={"name": "main course"},
        ).status_code
        == 409
    )

    # Owner creates a menu item (creates version 1)
    item_res = client.post(
        "/api/v1/menu/items",
        headers=owner_headers,
        json={
            "category_id": cat_id,
            "name": "Paneer Butter Masala",
            "description": "Cottage cheese in rich tomato-cashew gravy",
            "price": "320.00",
            "gst_rate": "5.00",
            "is_veg": True,
            "station": "main_kitchen",
        },
    )
    assert item_res.status_code == 201
    item = item_res.json()
    assert item["current_version"] == 1
    assert Decimal(str(item["price"])) == Decimal("320.00")

    # Cannot delete category while it has active items
    assert client.delete(f"/api/v1/menu/categories/{cat_id}", headers=owner_headers).status_code == 409

    # Waiter can read menu items
    waiter_items = client.get("/api/v1/menu/items", headers=waiter_headers)
    assert waiter_items.status_code == 200
    assert any(i["id"] == item["id"] for i in waiter_items.json())

    # Owner updates price -> creates version 2
    upd_res = client.patch(
        f"/api/v1/menu/items/{item['id']}",
        headers=owner_headers,
        json={"price": "340.00", "change_reason": "Seasonal dairy revision"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["current_version"] == 2
    assert Decimal(str(upd_res.json()["price"])) == Decimal("340.00")

    # Version history preserves both v2 and v1
    versions = client.get(f"/api/v1/menu/items/{item['id']}/versions", headers=owner_headers).json()
    assert len(versions) == 2
    assert versions[0]["version_number"] == 2
    assert Decimal(str(versions[0]["price_snapshot"])) == Decimal("340.00")
    assert versions[1]["version_number"] == 1
    assert Decimal(str(versions[1]["price_snapshot"])) == Decimal("320.00")

    # Sold-out toggle
    sold_res = client.patch(
        f"/api/v1/menu/items/{item['id']}/sold-out",
        headers=owner_headers,
        json={"is_sold_out": True},
    )
    assert sold_res.status_code == 200
    assert sold_res.json()["is_sold_out"] is True
    assert client.get("/api/v1/menu/items?only_available=true", headers=waiter_headers).json() == []

    # Modifiers CRUD
    mod_res = client.post(
        f"/api/v1/menu/items/{item['id']}/modifiers",
        headers=owner_headers,
        json={"name": "Extra Butter", "group_name": "Add-ons", "price_delta": "30.00"},
    )
    assert mod_res.status_code == 201
    mod_id = mod_res.json()["id"]
    assert client.delete(f"/api/v1/menu/modifiers/{mod_id}", headers=owner_headers).status_code == 200

    # Archive item -> now category can be deleted
    assert client.delete(f"/api/v1/menu/items/{item['id']}", headers=owner_headers).status_code == 200
    assert client.delete(f"/api/v1/menu/categories/{cat_id}", headers=owner_headers).status_code == 200
