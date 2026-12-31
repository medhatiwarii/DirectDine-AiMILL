from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.database import get_db
from app.models.billing import Bill, Payment
from app.models.kitchen import KOT
from app.models.menu import MenuCategory, MenuItem, Modifier
from app.models.order import Order, OrderItem
from app.models.restaurant import Outlet, Restaurant
from app.services.audit import record_audit_event
from app.services.billing import create_bill_for_order, money
from app.services.inventory import deduct_inventory_for_order
from app.services.kitchen import create_kot_for_order, serialize_kot
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/public", tags=["direct-ordering"])

# Transparent fixed-fee model (instead of 25-30% aggregator commission)
DIRECT_PLATFORM_FEE = Decimal("19.00")
DIRECT_DELIVERY_FEE = Decimal("49.00")


class DirectOrderItemInput(BaseModel):
    menu_item_id: str
    quantity: int = Field(ge=1, le=25)
    modifier_ids: list[str] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=200)


class DirectOrderRequest(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    customer_phone: str = Field(min_length=8, max_length=20)
    delivery_address: str | None = Field(default=None, max_length=300)
    fulfillment: Literal["delivery", "pickup"] = "delivery"
    payment_method: Literal["upi", "card_simulated"] = "upi"
    items: list[DirectOrderItemInput] = Field(min_length=1)


def _get_restaurant_and_outlet(db: Session, slug: str) -> tuple[Restaurant, Outlet]:
    restaurant = (
        db.query(Restaurant)
        .filter(Restaurant.slug == slug, Restaurant.is_active.is_(True))
        .first()
    )
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    outlet = (
        db.query(Outlet)
        .filter(Outlet.restaurant_id == restaurant.id, Outlet.is_active.is_(True))
        .first()
    )
    if outlet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active outlet available")
    return restaurant, outlet


@router.get("/restaurant/{slug}")
def get_public_restaurant(slug: str, db: Session = Depends(get_db)) -> dict:
    restaurant, outlet = _get_restaurant_and_outlet(db, slug)
    categories = (
        db.query(MenuCategory)
        .filter(MenuCategory.outlet_id == outlet.id, MenuCategory.is_active.is_(True))
        .order_by(MenuCategory.display_order.asc(), MenuCategory.name.asc())
        .all()
    )
    items = (
        db.query(MenuItem)
        .options(selectinload(MenuItem.modifiers), joinedload(MenuItem.category))
        .filter(MenuItem.outlet_id == outlet.id, MenuItem.is_active.is_(True))
        .order_by(MenuItem.name.asc())
        .all()
    )
    return {
        "restaurant": {
            "name": restaurant.name,
            "slug": restaurant.slug,
            "currency": restaurant.currency,
            "phone": restaurant.phone,
            "email": restaurant.email,
        },
        "outlet": {
            "name": outlet.name,
            "address": outlet.address,
            "city": outlet.city,
            "state": outlet.state,
            "pincode": outlet.pincode,
        },
        "pricing_policy": {
            "model": "transparent_fixed_fee",
            "platform_fee": str(DIRECT_PLATFORM_FEE),
            "delivery_fee": str(DIRECT_DELIVERY_FEE),
            "comparison_note": "Flat ₹19 DirectDine fee instead of 25–30% aggregator commission",
        },
        "categories": [{"id": c.id, "name": c.name, "description": c.description} for c in categories],
        "items": [
            {
                "id": it.id,
                "category_id": it.category_id,
                "category_name": it.category.name,
                "name": it.name,
                "description": it.description,
                "price": str(it.price),
                "gst_rate": str(it.gst_rate),
                "is_veg": it.is_veg,
                "is_sold_out": it.is_sold_out,
                "modifiers": [
                    {
                        "id": m.id,
                        "name": m.name,
                        "group_name": m.group_name,
                        "price_delta": str(m.price_delta),
                    }
                    for m in it.modifiers
                    if m.is_available
                ],
            }
            for it in items
        ],
    }


@router.post("/restaurant/{slug}/orders", status_code=status.HTTP_201_CREATED)
async def place_direct_order(
    slug: str,
    payload: DirectOrderRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    restaurant, outlet = _get_restaurant_and_outlet(db, slug)
    if payload.fulfillment == "delivery" and not (payload.delivery_address and payload.delivery_address.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Delivery address is required for delivery orders",
        )

    order_count = db.query(func.count(Order.id)).filter(Order.outlet_id == outlet.id).scalar() or 0
    order_number = f"DIR-{int(order_count) + 1:04d}"

    order = Order(
        restaurant_id=restaurant.id,
        outlet_id=outlet.id,
        order_number=order_number,
        channel="direct_online",
        status="sent_to_kitchen",
        table_id=None,
        created_by_user_id=None,
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone.strip(),
        notes=(
            f"Delivery: {payload.delivery_address.strip()}"
            if payload.fulfillment == "delivery" and payload.delivery_address
            else "Direct Pickup"
        ),
    )
    db.add(order)
    db.flush()

    subtotal = Decimal("0.00")
    tax_total = Decimal("0.00")

    for line in payload.items:
        menu_item = (
            db.query(MenuItem)
            .options(selectinload(MenuItem.modifiers))
            .filter(
                MenuItem.id == line.menu_item_id,
                MenuItem.outlet_id == outlet.id,
                MenuItem.is_active.is_(True),
            )
            .first()
        )
        if menu_item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more dishes are unavailable")
        if menu_item.is_sold_out:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"'{menu_item.name}' is currently sold out",
            )

        mod_snaps: list[dict[str, str]] = []
        mods_total = Decimal("0.00")
        if line.modifier_ids:
            mod_map = {m.id: m for m in menu_item.modifiers if m.is_available}
            for mid in line.modifier_ids:
                mod = mod_map.get(mid)
                if mod is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid modifier for '{menu_item.name}'",
                    )
                mp = money(mod.price_delta)
                mods_total += mp
                mod_snaps.append({"id": mod.id, "name": mod.name, "price_delta": str(mp)})

        # Authoritative server-side pricing
        unit_price = money(menu_item.price)
        gst_rate = money(menu_item.gst_rate)
        mods_total = money(mods_total)
        line_subtotal = money((unit_price + mods_total) * Decimal(line.quantity))
        line_tax = money(line_subtotal * (gst_rate / Decimal("100.00")))
        line_total = money(line_subtotal + line_tax)

        order.items.append(
            OrderItem(
                order_id=order.id,
                menu_item_id=menu_item.id,
                item_name_snapshot=menu_item.name,
                unit_price_snapshot=unit_price,
                gst_rate_snapshot=gst_rate,
                modifiers_json=mod_snaps,
                modifiers_total=mods_total,
                quantity=line.quantity,
                line_subtotal=line_subtotal,
                line_tax=line_tax,
                line_total=line_total,
                station=menu_item.station,
                notes=line.notes.strip() if line.notes else None,
                status="pending",
            )
        )
        subtotal += line_subtotal
        tax_total += line_tax

    platform_fee = DIRECT_PLATFORM_FEE
    delivery_fee = DIRECT_DELIVERY_FEE if payload.fulfillment == "delivery" else Decimal("0.00")

    order.subtotal = money(subtotal)
    order.tax_amount = money(tax_total)
    order.total_amount = money(order.subtotal + order.tax_amount + platform_fee + delivery_fee)
    db.flush()

    # Create GST bill + simulated online payment
    bill, _ = create_bill_for_order(
        db,
        order,
        platform_fee=platform_fee,
        delivery_fee=delivery_fee,
    )
    payment = Payment(
        restaurant_id=restaurant.id,
        outlet_id=outlet.id,
        bill_id=bill.id,
        method=payload.payment_method,
        amount=bill.total_amount,
        reference=f"SIM-DIRECT-{order.order_number}",
        status="confirmed",
        is_simulated=True,
    )
    db.add(payment)
    bill.payments.append(payment)
    bill.paid_amount = bill.total_amount
    bill.balance_due = Decimal("0.00")
    bill.status = "paid"
    bill.finalized_at = datetime.now(timezone.utc)

    # Same kitchen queue (KDS) + automatic recipe inventory deduction!
    kot, kot_created = create_kot_for_order(db, order)
    stock_events = deduct_inventory_for_order(db, order)

    record_audit_event(
        db,
        action="direct_order.placed",
        entity_type="order",
        entity_id=order.id,
        restaurant_id=restaurant.id,
        outlet_id=outlet.id,
        metadata={
            "order_number": order.order_number,
            "kot_number": kot.kot_number,
            "total": str(bill.total_amount),
            "platform_fee": str(platform_fee),
            "inventory_deducted": len(stock_events),
            "is_simulated_payment": True,
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(kot)
    if kot_created:
        await ws_manager.broadcast(outlet.id, "kot.created", serialize_kot(kot))

    return {
        "order_number": order.order_number,
        "bill_number": bill.bill_number,
        "kot_number": kot.kot_number,
        "status": order.status,
        "fulfillment": payload.fulfillment,
        "payment_status": "paid_simulated",
        "subtotal": str(bill.subtotal),
        "cgst_amount": str(bill.cgst_amount),
        "sgst_amount": str(bill.sgst_amount),
        "tax_amount": str(bill.tax_amount),
        "platform_fee": str(bill.platform_fee),
        "delivery_fee": str(bill.delivery_fee),
        "total_amount": str(bill.total_amount),
        "items": [
            {
                "name": it.item_name_snapshot,
                "quantity": it.quantity,
                "line_subtotal": str(it.line_subtotal),
            }
            for it in order.items
        ],
    }


@router.get("/orders/{order_number}")
def track_direct_order(order_number: str, db: Session = Depends(get_db)) -> dict:
    order = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(Order.order_number == order_number.strip().upper(), Order.channel == "direct_online")
        .first()
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")

    kot = db.query(KOT).filter(KOT.order_id == order.id).first()
    bill = db.query(Bill).filter(Bill.order_id == order.id).first()
    return {
        "order_number": order.order_number,
        "status": order.status,
        "kitchen_status": kot.status if kot else "queued",
        "kot_number": kot.kot_number if kot else None,
        "total_amount": str(bill.total_amount if bill else order.total_amount),
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "items": [
            {"name": it.item_name_snapshot, "quantity": it.quantity}
            for it in order.items
        ],
    }
