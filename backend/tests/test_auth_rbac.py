from sqlalchemy.orm import Session

from database.seed.seed import DEMO_PASSWORD, seed_database
from tests.conftest import login_as


def test_health_check(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"


def test_login_success_and_me(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@spiceroute.in", "password": DEMO_PASSWORD},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["token_type"] == "bearer"
    assert data["user"]["role_name"] == "owner"
    assert "password_hash" not in data["user"]
    assert "staff:write" in data["user"]["permissions"]

    headers = {"Authorization": f"Bearer {data['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "owner@spiceroute.in"
    assert me.json()["outlet_code"] == "SRK-IND-01"


def test_login_invalid_password(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@spiceroute.in", "password": "WrongPassword!"},
    )
    assert res.status_code == 401
    assert "Invalid email or password" in res.json()["detail"]


def test_unauthenticated_access_rejected(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/users").status_code == 401
    assert client.get("/api/v1/roles").status_code == 401
    assert client.get("/api/v1/audit-logs").status_code == 401
    assert client.get("/api/v1/dashboard/summary").status_code == 401


def test_rbac_enforcement_across_roles(client):
    waiter_headers = login_as(client, "waiter@spiceroute.in")
    manager_headers = login_as(client, "manager@spiceroute.in")
    accountant_headers = login_as(client, "accountant@spiceroute.in")
    owner_headers = login_as(client, "owner@spiceroute.in")

    # Waiter cannot access staff management, roles, or audit logs
    assert client.get("/api/v1/users", headers=waiter_headers).status_code == 403
    assert client.get("/api/v1/roles", headers=waiter_headers).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=waiter_headers).status_code == 403
    # Waiter CAN read dashboard summary (without audit events leaked)
    waiter_summary = client.get("/api/v1/dashboard/summary", headers=waiter_headers)
    assert waiter_summary.status_code == 200
    assert waiter_summary.json()["recent_events"] == []

    # Manager can read staff & roles, but cannot create staff or view audit logs
    assert client.get("/api/v1/users", headers=manager_headers).status_code == 200
    assert client.get("/api/v1/roles", headers=manager_headers).status_code == 200
    assert client.get("/api/v1/audit-logs", headers=manager_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/users",
            headers=manager_headers,
            json={
                "full_name": "Unauthorized Add",
                "email": "nope@spiceroute.in",
                "password": "StrongPassword@1",
                "role_name": "waiter",
            },
        ).status_code
        == 403
    )

    # Accountant can read audit logs, cannot list/create users
    assert client.get("/api/v1/audit-logs", headers=accountant_headers).status_code == 200
    assert client.get("/api/v1/users", headers=accountant_headers).status_code == 403

    # Owner can access all of them
    assert client.get("/api/v1/users", headers=owner_headers).status_code == 200
    assert len(client.get("/api/v1/roles", headers=owner_headers).json()) == 7
    assert client.get("/api/v1/audit-logs", headers=owner_headers).status_code == 200


def test_owner_create_staff_and_deactivate_blocks_login(client):
    owner_headers = login_as(client, "owner@spiceroute.in")

    create_res = client.post(
        "/api/v1/users",
        headers=owner_headers,
        json={
            "full_name": "Kavya Rao",
            "email": "kavya.waiter@spiceroute.in",
            "phone": "+91-9845099999",
            "password": "StaffPassword@1",
            "role_name": "waiter",
        },
    )
    assert create_res.status_code == 201
    new_user = create_res.json()
    assert new_user["role_name"] == "waiter"
    assert new_user["is_active"] is True

    # Duplicate email rejected
    dup_res = client.post(
        "/api/v1/users",
        headers=owner_headers,
        json={
            "full_name": "Kavya Duplicate",
            "email": "kavya.waiter@spiceroute.in",
            "password": "StaffPassword@1",
            "role_name": "waiter",
        },
    )
    assert dup_res.status_code == 409

    # New staff can log in
    new_headers = login_as(client, "kavya.waiter@spiceroute.in", "StaffPassword@1")
    assert client.get("/api/v1/auth/me", headers=new_headers).status_code == 200

    # Owner cannot deactivate themselves
    me = client.get("/api/v1/auth/me", headers=owner_headers).json()
    self_deact = client.patch(
        f"/api/v1/users/{me['id']}/status",
        headers=owner_headers,
        json={"is_active": False},
    )
    assert self_deact.status_code == 400

    # Owner deactivates Kavya -> active token AND fresh login are both blocked
    deact = client.patch(
        f"/api/v1/users/{new_user['id']}/status",
        headers=owner_headers,
        json={"is_active": False},
    )
    assert deact.status_code == 200
    assert deact.json()["is_active"] is False

    assert client.get("/api/v1/auth/me", headers=new_headers).status_code == 403
    blocked_login = client.post(
        "/api/v1/auth/login",
        json={"email": "kavya.waiter@spiceroute.in", "password": "StaffPassword@1"},
    )
    assert blocked_login.status_code == 403

    # Audit trail records creation and deactivation
    logs = client.get("/api/v1/audit-logs?limit=20", headers=owner_headers).json()
    actions = {entry["action"] for entry in logs}
    assert "staff.created" in actions
    assert "staff.status_updated" in actions
    assert "auth.login_blocked_inactive" in actions


def test_seed_is_idempotent(db_session: Session):
    counts_second_run = seed_database(db_session)
    assert all(v == 0 for v in counts_second_run.values())


def test_logout_creates_audit_log(client):
    owner_headers = login_as(client, "owner@spiceroute.in")
    res = client.post("/api/v1/auth/logout", headers=owner_headers)
    assert res.status_code == 200
    logs = client.get("/api/v1/audit-logs?limit=10", headers=owner_headers).json()
    assert any(entry["action"] == "auth.logout" for entry in logs)
