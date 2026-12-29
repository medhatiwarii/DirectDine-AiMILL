from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.auth import User
from app.models.billing import Bill, Payment
from app.models.order import Order
from app.models.table import DiningTable
from app.services.audit import record_audit_event
from app.services.billing import (
    calculate_equal_splits,
    create_bill_for_order,
    money,
    recalculate_bill_totals,
    serialize_bill,
)

router = APIRouter(prefix="/billing", tags=["billing"])


class DiscountRequest(BaseModel):
    discount_type: Literal["none", "percent", "flat"]
    discount_value: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    reason: str | None = Field(default=None, max_length=255)


class PaymentCreateRequest(BaseModel):
    method: Literal["cash", "upi", "card_simulated"]
    amount: Decimal = Field(gt=Decimal("0.00"))
    reference: str | None = Field(default=None, max_length=120)


def _get_bill_or_404(db: Session, bill_id: str, user: User) -> Bill:
    bill = (
        db.query(Bill)
        .options(
            joinedload(Bill.order).joinedload(Order.table),
            selectinload(Bill.items),
            selectinload(Bill.payments),
        )
        .filter(
            Bill.id == bill_id,
            Bill.restaurant_id == user.restaurant_id,
            Bill.outlet_id == user.outlet_id,
        )
        .first()
    )
    if bill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found")
    return bill


@router.get("/bills")
def list_bills(
    bill_status: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_permission("billing:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = (
        db.query(Bill)
        .options(
            joinedload(Bill.order).joinedload(Order.table),
            selectinload(Bill.items),
            selectinload(Bill.payments),
        )
        .filter(
            Bill.restaurant_id == current_user.restaurant_id,
            Bill.outlet_id == current_user.outlet_id,
        )
    )
    if bill_status:
        query = query.filter(Bill.status == bill_status.strip().lower())
    bills = query.order_by(Bill.created_at.desc()).all()
    return [serialize_bill(b) for b in bills]


@router.get("/bills/{bill_id}")
def get_bill(
    bill_id: str,
    current_user: User = Depends(require_permission("billing:read")),
    db: Session = Depends(get_db),
) -> dict:
    return serialize_bill(_get_bill_or_404(db, bill_id, current_user))


@router.post("/bills/from-order/{order_id}", status_code=status.HTTP_201_CREATED)
def generate_bill_from_order(
    order_id: str,
    request: Request,
    current_user: User = Depends(require_permission("billing:write")),
    db: Session = Depends(get_db),
) -> dict:
    order = (
        db.query(Order)
        .options(joinedload(Order.table), selectinload(Order.items))
        .filter(
            Order.id == order_id,
            Order.restaurant_id == current_user.restaurant_id,
            Order.outlet_id == current_user.outlet_id,
        )
        .first()
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status == "cancelled":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot bill a cancelled order")
    if not [it for it in order.items if it.status != "cancelled"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Order has no active items to bill")

    bill, created = create_bill_for_order(db, order, created_by_user_id=current_user.id)
    if created:
        record_audit_event(
            db,
            action="bill.created",
            entity_type="bill",
            entity_id=bill.id,
            restaurant_id=current_user.restaurant_id,
            outlet_id=current_user.outlet_id,
            actor_user_id=current_user.id,
            metadata={"bill_number": bill.bill_number, "order_number": order.order_number, "total": str(bill.total_amount)},
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
    return serialize_bill(_get_bill_or_404(db, bill.id, current_user))


@router.patch("/bills/{bill_id}/discount")
def apply_discount(
    bill_id: str,
    payload: DiscountRequest,
    request: Request,
    current_user: User = Depends(require_permission("billing:discount")),
    db: Session = Depends(get_db),
) -> dict:
    bill = _get_bill_or_404(db, bill_id, current_user)
    if bill.status in ("paid", "void"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Finalized bills are locked and cannot be modified",
        )
    if payload.discount_type == "percent" and payload.discount_value > Decimal("100.00"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Percentage discount cannot exceed 100%")

    bill.discount_type = payload.discount_type
    bill.discount_value = money(payload.discount_value) if payload.discount_type != "none" else Decimal("0.00")
    bill.discount_reason = payload.reason.strip() if payload.reason else None
    recalculate_bill_totals(bill)

    if bill.paid_amount >= bill.total_amount and bill.total_amount > 0:
        bill.status = "paid"
        bill.finalized_at = datetime.now(timezone.utc)

    record_audit_event(
        db,
        action="bill.discount_applied",
        entity_type="bill",
        entity_id=bill.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={
            "bill_number": bill.bill_number,
            "discount_type": bill.discount_type,
            "discount_amount": str(bill.discount_amount),
            "new_total": str(bill.total_amount),
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return serialize_bill(_get_bill_or_404(db, bill.id, current_user))


@router.get("/bills/{bill_id}/split-preview")
def split_preview(
    bill_id: str,
    ways: int = Query(default=2, ge=2, le=20),
    current_user: User = Depends(require_permission("billing:read")),
    db: Session = Depends(get_db),
) -> dict:
    bill = _get_bill_or_404(db, bill_id, current_user)
    target_amount = bill.balance_due if bill.balance_due > 0 else bill.total_amount
    shares = calculate_equal_splits(target_amount, ways)
    return {
        "bill_id": bill.id,
        "bill_number": bill.bill_number,
        "amount": str(target_amount),
        "ways": ways,
        "shares": [str(s) for s in shares],
    }


@router.post("/bills/{bill_id}/payments", status_code=status.HTTP_201_CREATED)
def record_payment(
    bill_id: str,
    payload: PaymentCreateRequest,
    request: Request,
    current_user: User = Depends(require_permission("billing:write")),
    db: Session = Depends(get_db),
) -> dict:
    bill = _get_bill_or_404(db, bill_id, current_user)
    if bill.status == "paid":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This bill is already fully paid and locked")
    if bill.status == "void":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cannot record payment on a void bill")

    pay_amount = money(payload.amount)
    if pay_amount > bill.balance_due:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment amount (₹{pay_amount}) exceeds remaining balance (₹{bill.balance_due})",
        )

    payment = Payment(
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        bill_id=bill.id,
        method=payload.method,
        amount=pay_amount,
        reference=payload.reference.strip() if payload.reference else f"SIM-{payload.method.upper()}",
        status="confirmed",
        is_simulated=True,
        received_by_user_id=current_user.id,
    )
    db.add(payment)
    bill.payments.append(payment)
    db.flush()

    recalculate_bill_totals(bill)
    if bill.balance_due == Decimal("0.00"):
        bill.status = "paid"
        bill.finalized_at = datetime.now(timezone.utc)
        if bill.order is not None:
            bill.order.status = "billed"
            if bill.order.table_id:
                table = db.query(DiningTable).filter(DiningTable.id == bill.order.table_id).first()
                if table is not None and table.status == "occupied":
                    table.status = "cleaning"
                    table.current_waiter_id = None
                    table.opened_at = None
    else:
        bill.status = "partially_paid"

    record_audit_event(
        db,
        action="payment.recorded",
        entity_type="bill",
        entity_id=bill.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={
            "bill_number": bill.bill_number,
            "method": payment.method,
            "amount": str(payment.amount),
            "bill_status": bill.status,
            "is_simulated": True,
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return serialize_bill(_get_bill_or_404(db, bill.id, current_user))
