"""CSV settlement reconciliation and duplicate refund detection engine."""
from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app.models.finance import Refund, Settlement, SettlementLine
from app.services.billing import money


def _parse_dec(raw: str | None) -> Decimal:
    text = (raw or "").strip()
    if not text:
        return Decimal("0.00")
    try:
        return money(Decimal(text))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal amount '{raw}' in settlement CSV") from exc


def reconcile_settlement_csv(
    db: Session,
    *,
    csv_text: str,
    file_name: str,
    restaurant_id: str,
    outlet_id: str,
    uploaded_by_user_id: str | None,
    source_name: str = "csv_import",
) -> Settlement:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    required_cols = {"order_reference", "expected_amount", "received_amount"}
    if not reader.fieldnames or not required_cols.issubset({c.strip().lower() for c in reader.fieldnames}):
        raise ValueError(
            "CSV must include header columns: order_reference, expected_amount, received_amount "
            "(optional: channel, line_type, fee_deducted, refund_amount, refund_reference, notes)"
        )

    settlement = Settlement(
        restaurant_id=restaurant_id,
        outlet_id=outlet_id,
        source_name=source_name,
        file_name=file_name,
        uploaded_by_user_id=uploaded_by_user_id,
    )
    db.add(settlement)
    db.flush()

    existing_refund_keys: set[tuple[str, str]] = {
        (r.order_reference, str(money(r.amount)))
        for r in db.query(Refund).filter(Refund.outlet_id == outlet_id).all()
    }
    existing_refund_refs: set[str] = {
        r.refund_reference
        for r in db.query(Refund).filter(Refund.outlet_id == outlet_id).all()
    }

    expected_total = Decimal("0.00")
    received_total = Decimal("0.00")
    discrepancy_total = Decimal("0.00")
    exception_count = 0
    duplicate_refund_count = 0
    line_count = 0

    for raw_row in reader:
        row = {k.strip().lower(): (v.strip() if isinstance(v, str) else "") for k, v in raw_row.items() if k}
        order_ref = row.get("order_reference", "")
        if not order_ref:
            continue
        line_count += 1

        channel = row.get("channel") or "direct_online"
        line_type = (row.get("line_type") or "payout").lower()
        expected = _parse_dec(row.get("expected_amount"))
        received = _parse_dec(row.get("received_amount"))
        fee_deducted = _parse_dec(row.get("fee_deducted"))
        refund_amount = _parse_dec(row.get("refund_amount"))
        refund_ref = row.get("refund_reference") or ""
        notes = row.get("notes") or None

        discrepancy = Decimal("0.00")
        line_status = "matched"

        if line_type == "refund" or refund_amount > Decimal("0.00"):
            line_type = "refund"
            ref_key = (order_ref, str(money(refund_amount)))
            is_dup = (refund_ref and refund_ref in existing_refund_refs) or (ref_key in existing_refund_keys)

            if is_dup:
                line_status = "duplicate_refund"
                discrepancy = money(refund_amount)
                exception_count += 1
                duplicate_refund_count += 1
                notes = notes or f"Duplicate refund detected ({refund_ref or order_ref})"
            else:
                line_status = "refund_recorded"
                if refund_ref:
                    existing_refund_refs.add(refund_ref)
                existing_refund_keys.add(ref_key)

            db.add(
                Refund(
                    restaurant_id=restaurant_id,
                    outlet_id=outlet_id,
                    order_reference=order_ref,
                    refund_reference=refund_ref or f"REF-{order_ref}-{line_count}",
                    amount=refund_amount,
                    reason=notes or "Settlement CSV refund",
                    is_duplicate=is_dup,
                    status="flagged_duplicate" if is_dup else "recorded",
                    created_by_user_id=uploaded_by_user_id,
                )
            )
        else:
            expected_total += expected
            received_total += received
            discrepancy = money(expected - received)
            if discrepancy > Decimal("0.00"):
                line_status = "short_payout"
                exception_count += 1
                discrepancy_total += discrepancy
                notes = notes or f"Short payout of ₹{discrepancy}"
            elif discrepancy < Decimal("0.00"):
                line_status = "over_payout"
                exception_count += 1
                discrepancy_total += abs(discrepancy)
                notes = notes or f"Over payout of ₹{abs(discrepancy)}"

        db.add(
            SettlementLine(
                settlement_id=settlement.id,
                order_reference=order_ref,
                channel=channel,
                line_type=line_type,
                expected_amount=expected,
                received_amount=received,
                fee_deducted=fee_deducted,
                refund_amount=refund_amount,
                refund_reference=refund_ref or None,
                discrepancy_amount=discrepancy,
                status=line_status,
                notes=notes,
            )
        )

    settlement.expected_total = money(expected_total)
    settlement.received_total = money(received_total)
    settlement.discrepancy_total = money(discrepancy_total)
    settlement.total_lines = line_count
    settlement.exception_count = exception_count
    settlement.duplicate_refund_count = duplicate_refund_count
    settlement.status = "exceptions_found" if exception_count > 0 else "reconciled"
    db.flush()
    return settlement


def serialize_settlement(settlement: Settlement, *, include_lines: bool = True) -> dict:
    payload = {
        "id": settlement.id,
        "source_name": settlement.source_name,
        "file_name": settlement.file_name,
        "expected_total": str(settlement.expected_total),
        "received_total": str(settlement.received_total),
        "discrepancy_total": str(settlement.discrepancy_total),
        "total_lines": settlement.total_lines,
        "exception_count": settlement.exception_count,
        "duplicate_refund_count": settlement.duplicate_refund_count,
        "status": settlement.status,
        "created_at": settlement.created_at.isoformat() if settlement.created_at else None,
    }
    if include_lines:
        payload["lines"] = [
            {
                "id": ln.id,
                "order_reference": ln.order_reference,
                "channel": ln.channel,
                "line_type": ln.line_type,
                "expected_amount": str(ln.expected_amount),
                "received_amount": str(ln.received_amount),
                "fee_deducted": str(ln.fee_deducted),
                "refund_amount": str(ln.refund_amount),
                "refund_reference": ln.refund_reference,
                "discrepancy_amount": str(ln.discrepancy_amount),
                "status": ln.status,
                "notes": ln.notes,
            }
            for ln in settlement.lines
        ]
    return payload
