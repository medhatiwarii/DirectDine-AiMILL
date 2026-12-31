from decimal import Decimal

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.auth import User
from app.models.billing import Bill, Payment
from app.models.finance import Refund, Settlement, SettlementLine
from app.models.inventory import Ingredient
from app.models.order import Order, OrderItem
from app.services.audit import record_audit_event
from app.services.billing import money
from app.services.finance import reconcile_settlement_csv, serialize_settlement

router = APIRouter(prefix="/finance", tags=["finance"])


@router.post("/settlements/import", status_code=status.HTTP_201_CREATED)
async def import_settlement_csv(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("finance:write")),
    db: Session = Depends(get_db),
) -> dict:
    raw = await file.read()
    try:
        csv_text = raw.decode("utf-8-sig")
        settlement = reconcile_settlement_csv(
            db,
            csv_text=csv_text,
            file_name=file.filename or "settlement.csv",
            restaurant_id=current_user.restaurant_id,
            outlet_id=current_user.outlet_id,
            uploaded_by_user_id=current_user.id,
        )
    except (UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    record_audit_event(
        db,
        action="finance.settlement_imported",
        entity_type="settlement",
        entity_id=settlement.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={
            "file_name": settlement.file_name,
            "discrepancy_total": str(settlement.discrepancy_total),
            "exceptions": settlement.exception_count,
            "duplicate_refunds": settlement.duplicate_refund_count,
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(settlement)
    return serialize_settlement(settlement)


@router.get("/settlements")
def list_settlements(
    current_user: User = Depends(require_permission("finance:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = (
        db.query(Settlement)
        .options(selectinload(Settlement.lines))
        .filter(Settlement.outlet_id == current_user.outlet_id)
        .order_by(Settlement.created_at.desc())
        .all()
    )
    return [serialize_settlement(s) for s in rows]


@router.get("/exceptions")
def list_exceptions(
    current_user: User = Depends(require_permission("finance:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = (
        db.query(SettlementLine)
        .join(Settlement, SettlementLine.settlement_id == Settlement.id)
        .filter(
            Settlement.outlet_id == current_user.outlet_id,
            SettlementLine.status.in_(("short_payout", "over_payout", "duplicate_refund")),
        )
        .all()
    )
    return [
        {
            "id": ln.id,
            "order_reference": ln.order_reference,
            "channel": ln.channel,
            "line_type": ln.line_type,
            "expected_amount": str(ln.expected_amount),
            "received_amount": str(ln.received_amount),
            "refund_amount": str(ln.refund_amount),
            "refund_reference": ln.refund_reference,
            "discrepancy_amount": str(ln.discrepancy_amount),
            "status": ln.status,
            "notes": ln.notes,
        }
        for ln in rows
    ]


@router.get("/refunds")
def list_refunds(
    current_user: User = Depends(require_permission("finance:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = (
        db.query(Refund)
        .filter(Refund.outlet_id == current_user.outlet_id)
        .order_by(Refund.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "order_reference": r.order_reference,
            "refund_reference": r.refund_reference,
            "amount": str(r.amount),
            "reason": r.reason,
            "is_duplicate": r.is_duplicate,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/reports/summary")
def get_reports_summary(
    current_user: User = Depends(require_permission("reports:read")),
    db: Session = Depends(get_db),
) -> dict:
    # Sales totals across non-cancelled orders
    orders = (
        db.query(Order)
        .filter(
            Order.outlet_id == current_user.outlet_id,
            Order.status != "cancelled",
        )
        .all()
    )
    gross_sales = money(sum((Decimal(o.total_amount) for o in orders), Decimal("0.00")))
    tax_collected = money(sum((Decimal(o.tax_amount) for o in orders), Decimal("0.00")))

    by_channel: dict[str, dict] = {}
    for o in orders:
        entry = by_channel.setdefault(o.channel, {"channel": o.channel, "orders": 0, "revenue": Decimal("0.00")})
        entry["orders"] += 1
        entry["revenue"] = money(entry["revenue"] + Decimal(o.total_amount))

    # Popular dishes
    dish_rows = (
        db.query(
            OrderItem.item_name_snapshot,
            func.sum(OrderItem.quantity).label("qty"),
            func.sum(OrderItem.line_subtotal).label("revenue"),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(
            Order.outlet_id == current_user.outlet_id,
            Order.status != "cancelled",
            OrderItem.status != "cancelled",
        )
        .group_by(OrderItem.item_name_snapshot)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(8)
        .all()
    )

    # Payment summary
    payment_rows = (
        db.query(
            Payment.method,
            func.count(Payment.id).label("txns"),
            func.sum(Payment.amount).label("amount"),
        )
        .filter(Payment.outlet_id == current_user.outlet_id, Payment.status == "confirmed")
        .group_by(Payment.method)
        .all()
    )

    # Inventory health
    ingredients = (
        db.query(Ingredient)
        .filter(Ingredient.outlet_id == current_user.outlet_id, Ingredient.is_active.is_(True))
        .all()
    )
    low_stock_count = sum(1 for i in ingredients if Decimal(i.current_stock) <= Decimal(i.reorder_level))
    negative_stock_count = sum(1 for i in ingredients if Decimal(i.current_stock) < Decimal("0"))

    # Exceptions summary
    exceptions_count = (
        db.query(func.count(SettlementLine.id))
        .join(Settlement, SettlementLine.settlement_id == Settlement.id)
        .filter(
            Settlement.outlet_id == current_user.outlet_id,
            SettlementLine.status.in_(("short_payout", "over_payout", "duplicate_refund")),
        )
        .scalar()
        or 0
    )

    paid_bills = (
        db.query(func.count(Bill.id))
        .filter(Bill.outlet_id == current_user.outlet_id, Bill.status == "paid")
        .scalar()
        or 0
    )

    return {
        "kpis": {
            "total_orders": len(orders),
            "paid_bills": int(paid_bills),
            "gross_sales": str(gross_sales),
            "tax_collected": str(tax_collected),
            "settlement_exceptions": int(exceptions_count),
        },
        "sales_by_channel": [
            {"channel": c["channel"], "orders": c["orders"], "revenue": str(c["revenue"])}
            for c in by_channel.values()
        ],
        "popular_dishes": [
            {"name": r[0], "quantity": int(r[1] or 0), "revenue": str(money(Decimal(r[2] or 0)))}
            for r in dish_rows
        ],
        "payment_summary": [
            {"method": r[0], "transactions": int(r[1] or 0), "amount": str(money(Decimal(r[2] or 0)))}
            for r in payment_rows
        ],
        "inventory_summary": {
            "total_ingredients": len(ingredients),
            "low_stock_count": low_stock_count,
            "negative_stock_count": negative_stock_count,
        },
    }
