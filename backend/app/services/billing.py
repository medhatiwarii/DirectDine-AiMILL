"""Deterministic INR billing, GST (CGST/SGST), and paisa-accurate split calculation helpers."""
from __future__ import annotations

from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.billing import Bill, BillItem
from app.models.order import Order

PENNY = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return Decimal(value).quantize(PENNY, rounding=ROUND_HALF_UP)


def calculate_equal_splits(total_amount: Decimal, ways: int) -> list[Decimal]:
    """Split an INR total across `ways` diners with zero lost paisa.

    Example: 100.00 across 3 -> [33.34, 33.33, 33.33].
    """
    if ways < 1:
        raise ValueError("Split ways must be at least 1")
    total = money(total_amount)
    base_share = (total / Decimal(ways)).quantize(PENNY, rounding=ROUND_DOWN)
    remainder_paise = int(((total - (base_share * ways)) * 100).to_integral_value())

    shares: list[Decimal] = []
    for idx in range(ways):
        share = base_share + (PENNY if idx < remainder_paise else Decimal("0.00"))
        shares.append(money(share))
    return shares


def recalculate_bill_totals(bill: Bill) -> None:
    """Recompute subtotal, discount, CGST/SGST, total, paid amount, and balance due."""
    subtotal = money(sum((it.line_subtotal for it in bill.items), Decimal("0.00")))

    if bill.discount_type == "percent":
        discount = money(subtotal * (Decimal(bill.discount_value) / Decimal("100.00")))
    elif bill.discount_type == "flat":
        discount = money(Decimal(bill.discount_value))
    else:
        discount = Decimal("0.00")

    discount = min(max(discount, Decimal("0.00")), subtotal)
    taxable_amount = money(subtotal - discount)

    # Distribute discount proportionally across items for accurate GST computation
    cgst_total = Decimal("0.00")
    sgst_total = Decimal("0.00")
    discount_ratio = (taxable_amount / subtotal) if subtotal > 0 else Decimal("1.00")

    for it in bill.items:
        discounted_line = money(it.line_subtotal * discount_ratio)
        line_tax = money(discounted_line * (Decimal(it.gst_rate) / Decimal("100.00")))
        half_tax = money(line_tax / Decimal("2"))
        other_half = money(line_tax - half_tax)
        it.cgst_amount = half_tax
        it.sgst_amount = other_half
        it.line_total = money(discounted_line + line_tax)
        cgst_total += half_tax
        sgst_total += other_half

    bill.subtotal = subtotal
    bill.discount_amount = discount
    bill.taxable_amount = taxable_amount
    bill.cgst_amount = money(cgst_total)
    bill.sgst_amount = money(sgst_total)
    bill.tax_amount = money(bill.cgst_amount + bill.sgst_amount)
    bill.total_amount = money(
        bill.taxable_amount + bill.tax_amount + money(bill.platform_fee) + money(bill.delivery_fee)
    )

    confirmed_paid = sum(
        (money(p.amount) for p in bill.payments if p.status == "confirmed"),
        Decimal("0.00"),
    )
    bill.paid_amount = money(confirmed_paid)
    bill.balance_due = max(money(bill.total_amount - bill.paid_amount), Decimal("0.00"))


def create_bill_for_order(
    db: Session,
    order: Order,
    *,
    created_by_user_id: str | None = None,
    platform_fee: Decimal = Decimal("0.00"),
    delivery_fee: Decimal = Decimal("0.00"),
) -> tuple[Bill, bool]:
    """Generate a GST bill for an order (idempotent per order)."""
    existing = db.query(Bill).filter(Bill.order_id == order.id).first()
    if existing is not None:
        return existing, False

    count = db.query(func.count(Bill.id)).filter(Bill.outlet_id == order.outlet_id).scalar() or 0
    bill_number = f"INV-{int(count) + 1:04d}"

    bill = Bill(
        restaurant_id=order.restaurant_id,
        outlet_id=order.outlet_id,
        order_id=order.id,
        bill_number=bill_number,
        status="open",
        platform_fee=money(platform_fee),
        delivery_fee=money(delivery_fee),
        created_by_user_id=created_by_user_id,
    )
    db.add(bill)
    db.flush()

    for oi in order.items:
        if oi.status == "cancelled":
            continue
        bill_item = BillItem(
            bill_id=bill.id,
            order_item_id=oi.id,
            name=oi.item_name_snapshot,
            quantity=oi.quantity,
            unit_price=money(oi.unit_price_snapshot),
            modifiers_total=money(oi.modifiers_total),
            line_subtotal=money(oi.line_subtotal),
            gst_rate=money(oi.gst_rate_snapshot),
            cgst_amount=Decimal("0.00"),
            sgst_amount=Decimal("0.00"),
            line_total=money(oi.line_total),
        )
        bill.items.append(bill_item)

    recalculate_bill_totals(bill)
    db.flush()
    return bill, True


def serialize_bill(bill: Bill) -> dict:
    order = bill.order
    return {
        "id": bill.id,
        "bill_number": bill.bill_number,
        "order_id": bill.order_id,
        "order_number": order.order_number if order else "",
        "channel": order.channel if order else "",
        "table_label": (
            f"{order.table.table_number} · {order.table.display_name}"
            if order and order.table
            else ("Direct Online" if order and order.channel == "direct_online" else "Takeaway")
        ),
        "status": bill.status,
        "subtotal": str(bill.subtotal),
        "discount_type": bill.discount_type,
        "discount_value": str(bill.discount_value),
        "discount_amount": str(bill.discount_amount),
        "discount_reason": bill.discount_reason,
        "taxable_amount": str(bill.taxable_amount),
        "cgst_amount": str(bill.cgst_amount),
        "sgst_amount": str(bill.sgst_amount),
        "tax_amount": str(bill.tax_amount),
        "platform_fee": str(bill.platform_fee),
        "delivery_fee": str(bill.delivery_fee),
        "total_amount": str(bill.total_amount),
        "paid_amount": str(bill.paid_amount),
        "balance_due": str(bill.balance_due),
        "finalized_at": bill.finalized_at.isoformat() if bill.finalized_at else None,
        "created_at": bill.created_at.isoformat() if bill.created_at else None,
        "items": [
            {
                "id": it.id,
                "name": it.name,
                "quantity": it.quantity,
                "unit_price": str(it.unit_price),
                "modifiers_total": str(it.modifiers_total),
                "line_subtotal": str(it.line_subtotal),
                "gst_rate": str(it.gst_rate),
                "cgst_amount": str(it.cgst_amount),
                "sgst_amount": str(it.sgst_amount),
                "line_total": str(it.line_total),
            }
            for it in bill.items
        ],
        "payments": [
            {
                "id": p.id,
                "method": p.method,
                "amount": str(p.amount),
                "reference": p.reference,
                "status": p.status,
                "is_simulated": p.is_simulated,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
            }
            for p in bill.payments
        ],
    }
