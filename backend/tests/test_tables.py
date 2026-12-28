from tests.conftest import login_as


def test_table_crud_open_and_status_transitions(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    waiter_headers = login_as(client, "waiter@spiceroute.in")
    kitchen_headers = login_as(client, "kitchen@spiceroute.in")

    # Kitchen staff cannot view tables
    assert client.get("/api/v1/tables", headers=kitchen_headers).status_code == 403

    # Waiter cannot create tables (owner/manager only)
    assert (
        client.post(
            "/api/v1/tables",
            headers=waiter_headers,
            json={"table_number": "T99", "display_name": "Table 99", "section": "Patio", "capacity": 4},
        ).status_code
        == 403
    )

    # Owner creates Table 7
    create_res = client.post(
        "/api/v1/tables",
        headers=owner_headers,
        json={"table_number": "t7", "display_name": "Table 7", "section": "Window Side", "capacity": 4},
    )
    assert create_res.status_code == 201
    table = create_res.json()
    assert table["table_number"] == "T7"
    assert table["status"] == "available"

    # Duplicate table rejected
    dup = client.post(
        "/api/v1/tables",
        headers=owner_headers,
        json={"table_number": "T7", "display_name": "Table 7 Dup", "section": "Main Hall", "capacity": 4},
    )
    assert dup.status_code == 409

    # Waiter opens Table 7
    open_res = client.post(f"/api/v1/tables/{table['id']}/open", headers=waiter_headers)
    assert open_res.status_code == 200
    assert open_res.json()["status"] == "occupied"
    assert open_res.json()["current_waiter_name"] == "Ananya Verma"

    # Opening an already occupied table returns 409
    assert client.post(f"/api/v1/tables/{table['id']}/open", headers=waiter_headers).status_code == 409

    # Cannot delete occupied table
    assert client.delete(f"/api/v1/tables/{table['id']}", headers=owner_headers).status_code == 409

    # Transition occupied -> cleaning -> available
    clean_res = client.patch(
        f"/api/v1/tables/{table['id']}/status",
        headers=waiter_headers,
        json={"status": "cleaning"},
    )
    assert clean_res.status_code == 200
    assert clean_res.json()["status"] == "cleaning"
    assert clean_res.json()["current_waiter_id"] is None

    # Cannot open while cleaning
    assert client.post(f"/api/v1/tables/{table['id']}/open", headers=waiter_headers).status_code == 409

    avail_res = client.patch(
        f"/api/v1/tables/{table['id']}/status",
        headers=waiter_headers,
        json={"status": "available"},
    )
    assert avail_res.status_code == 200
    assert avail_res.json()["status"] == "available"

    # Owner deletes table
    assert client.delete(f"/api/v1/tables/{table['id']}", headers=owner_headers).status_code == 200
