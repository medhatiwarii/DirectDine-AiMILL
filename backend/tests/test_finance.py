from decimal import Decimal
from pathlib import Path

from tests.conftest import login_as


def test_prd_settlement_reconciliation_63_discrepancy_and_duplicate_refund(client):
    accountant_headers = login_as(client, "accountant@spiceroute.in")
    waiter_headers = login_as(client, "waiter@spiceroute.in")

    csv_path = Path(__file__).resolve().parents[2] / "database" / "seed" / "sample_settlement_prd.csv"
    csv_bytes = csv_path.read_bytes()

    # Waiter cannot import settlement CSVs
    assert (
        client.post(
            "/api/v1/finance/settlements/import",
            headers=waiter_headers,
            files={"file": ("sample.csv", csv_bytes, "text/csv")},
        ).status_code
        == 403
    )

    # Accountant imports PRD settlement CSV
    res = client.post(
        "/api/v1/finance/settlements/import",
        headers=accountant_headers,
        files={"file": ("sample_settlement_prd.csv", csv_bytes, "text/csv")},
    )
    assert res.status_code == 201
    settlement = res.json()
    assert settlement["status"] == "exceptions_found"
    assert Decimal(settlement["discrepancy_total"]) == Decimal("63.00")
    assert settlement["duplicate_refund_count"] == 1
    assert settlement["exception_count"] == 2

    # Exceptions endpoint returns both ₹63.00 short payout and duplicate refund
    exceptions = client.get("/api/v1/finance/exceptions", headers=accountant_headers).json()
    statuses = {e["status"] for e in exceptions}
    assert "short_payout" in statuses
    assert "duplicate_refund" in statuses

    # Reports endpoint returns structured KPIs for accountant
    rep = client.get("/api/v1/finance/reports/summary", headers=accountant_headers)
    assert rep.status_code == 200
    assert rep.json()["kpis"]["settlement_exceptions"] == 2
