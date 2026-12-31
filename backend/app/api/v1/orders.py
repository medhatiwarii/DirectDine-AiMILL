from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.auth import User
from app.models.menu import MenuItem, Modifier
from app.models.order import Order, OrderItem
from app.models.table import DiningTable
from app.schemas.order import (
    OrderCreateRequest,
    OrderItemInput,
    OrderResponse,
    OrderStatusUpdateRequest,
)
from app.services.audit import record_audit_event
from app.services.inventory import deduct_inventory_for_order
from app.services.kitchen import create_kot_for_order, serialize_kot
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/orders", tags=["orders"])

ACTIVE_ORDER_STATUSES = ("open", "sent_to_kitchen", "preparing", "ready", "served")


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _generate_order_number(db: Session, outlet_id: str) -> str:
    count = db.query(func.count(Order.id)).filter(Order.outlet_id == outlet_id).scalar() or 0
    return f"ORD-{int(count) + 1:04d}"


def _recalculate_order_totals(order: Order) -> None:
    active_items = [item for item in order.items if item.status != "cancelled"]
    subtotal = sum((item.line_subtotal for item in active_items), Decimal("0.00"))
    tax_amount = sum((item.line_tax for item in active_items), Decimal("0.00"))
    order.subtotal = _money(subtotal)
    order.tax_amount = _money(tax_amount)
    order.total_amount = _money(order.subtotal + order.tax_amount)


def _build_order_item(db: Session, order: Order, item_input: OrderItemInput, user: User) -> OrderItem:
    menu_item = (
        db.query(MenuItem)
        .options(selectinload(MenuItem.modifiers))
        .filter(
            MenuItem.id == item_input.menu_item_id,
            MenuItem.restaurant_id == user.restaurant_id,
            MenuItem.outlet_id == user.outlet_id,
            MenuItem.is_active.is_(True),
        )
        .first()
    )
    if menu_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    if menu_item.is_sold_out:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{menu_item.name}' is currently sold out",
        )

    mod_snapshots: list[dict[str, str]] = []
    modifiers_total = Decimal("0.00")
    if item_input.modifier_ids:
        mod_map: dict[str, Modifier] = {m.id: m for m in menu_item.modifiers}
        for mod_id in item_input.modifier_ids:
            mod = mod_map.get(mod_id)
            if mod is None or not mod.is_available:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Modifier '{mod_id}' is invalid or unavailable for '{menu_item.name}'",
                )
            mod_price = _money(mod.price_delta)
            modifiers_total += mod_price
            mod_snapshots.append({"id": mod.id, "name": mod.name, "price_delta": str(mod_price)})

    # Authoritative server-side calculations (never trust client totals)
    unit_price = _money(menu_item.price)
    gst_rate = _money(menu_item.gst_rate)
    modifiers_total = _money(modifiers_total)
    line_subtotal = _money((unit_price + modifiers_total) * Decimal(item_input.quantity))
    line_tax = _money(line_subtotal * (gst_rate / Decimal("100.00")))
    line_total = _money(line_subtotal + line_tax)

    return OrderItem(
        order_id=order.id,
        menu_item_id=menu_item.id,
        item_name_snapshot=menu_item.name,
        unit_price_snapshot=unit_price,
        gst_rate_snapshot=gst_rate,
        modifiers_json=mod_snapshots,
        modifiers_total=modifiers_total,
        quantity=item_input.quantity,
        line_subtotal=line_subtotal,
        line_tax=line_tax,
        line_total=line_total,
        station=menu_item.station,
        notes=item_input.notes.strip() if item_input.notes else None,
        status="pending",
    )


def _serialize_order(order: Order) -> dict:
    return {
        "id": order.id,
        "order_number": order.order_number,
        "channel": order.channel,
        "status": order.status,
        "table_id": order.table_id,
        "table_number": order.table.table_number if order.table else None,
        "table_display_name": order.table.display_name if order.table else None,
        "created_by_name": order.created_by.full_name if order.created_by else None,
        "customer_name": order.customer_name,
        "customer_phone": order.customer_phone,
        "notes": order.notes,
        "subtotal": order.subtotal,
        "tax_amount": order.tax_amount,
        "total_amount": order.total_amount,
        "items": [
            {
                "id": it.id,
                "menu_item_id": it.menu_item_id,
                "item_name_snapshot": it.item_name_snapshot,
                "unit_price_snapshot": it.unit_price_snapshot,
                "gst_rate_snapshot": it.gst_rate_snapshot,
                "modifiers": it.modifiers_json or [],
                "modifiers_total": it.modifiers_total,
                "quantity": it.quantity,
                "line_subtotal": it.line_subtotal,
                "line_tax": it.line_tax,
                "line_total": it.line_total,
                "station": it.station,
                "notes": it.notes,
                "status": it.status,
                "created_at": it.created_at,
            }
            for it in order.items
            if it.status != "cancelled"
        ],
        "created_at": order.created_at,
        "updated_at": order.updated_at,
    }


def _get_order_or_404(db: Session, order_id: str, user: User) -> Order:
    order = (
        db.query(Order)
        .options(
            joinedload(Order.table),
            joinedload(Order.created_by),
            selectinload(Order.items),
        )
        .filter(
            Order.id == order_id,
            Order.restaurant_id == user.restaurant_id,
            Order.outlet_id == user.outlet_id,
        )
        .first()
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.get("", response_model=list[OrderResponse])
def list_orders(
    order_status: str | None = Query(default=None, alias="status"),
    channel: str | None = Query(default=None),
    table_id: str | None = Query(default=None),
    active_only: bool = Query(default=False),
    current_user: User = Depends(require_permission("orders:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = (
        db.query(Order)
        .options(
            joinedload(Order.table),
            joinedload(Order.created_by),
            selectinload(Order.items),
        )
        .filter(
            Order.restaurant_id == current_user.restaurant_id,
            Order.outlet_id == current_user.outlet_id,
        )
    )
    if order_status:
        query = query.filter(Order.status == order_status.strip().lower())
    if channel:
        query = query.filter(Order.channel == channel.strip().lower())
    if table_id:
        query = query.filter(Order.table_id == table_id)
    if active_only:
        query = query.filter(Order.status.in_(ACTIVE_ORDER_STATUSES))

    orders = query.order_by(Order.created_at.desc()).all()
    return [_serialize_order(o) for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: str,
    current_user: User = Depends(require_permission("orders:read")),
    db: Session = Depends(get_db),
) -> dict:
    return _serialize_order(_get_order_or_404(db, order_id, current_user))


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreateRequest,
    request: Request,
    current_user: User = Depends(require_permission("orders:write")),
    db: Session = Depends(get_db),
) -> dict:
    table: DiningTable | None = None
    if payload.channel == "dine_in":
        if not payload.table_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Dine-in orders must be assigned to a table",
            )
        table = (
            db.query(DiningTable)
            .filter(
                DiningTable.id == payload.table_id,
                DiningTable.restaurant_id == current_user.restaurant_id,
                DiningTable.outlet_id == current_user.outlet_id,
                DiningTable.is_active.is_(True),
            )
            .first()
        )
        if table is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Table not found")
        if table.status == "cleaning":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{table.display_name} is still being cleaned",
            )
        existing_active = (
            db.query(Order)
            .filter(
                Order.table_id == table.id,
                Order.status.in_(ACTIVE_ORDER_STATUSES),
            )
            .first()
        )
        if existing_active is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{table.display_name} already has active order {existing_active.order_number}",
            )
        table.status = "occupied"
        if table.current_waiter_id is None:
            table.current_waiter_id = current_user.id
        if table.opened_at is None:
            table.opened_at = datetime.now(timezone.utc)

    order = Order(
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        order_number=_generate_order_number(db, current_user.outlet_id),
        channel=payload.channel,
        status="open",
        table_id=table.id if table else None,
        created_by_user_id=current_user.id,
        customer_name=payload.customer_name.strip() if payload.customer_name else None,
        customer_phone=payload.customer_phone.strip() if payload.customer_phone else None,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(order)
    db.flush()

    for item_input in payload.items:
        order_item = _build_order_item(db, order, item_input, current_user)
        order.items.append(order_item)

    _recalculate_order_totals(order)

    record_audit_event(
        db,
        action="order.created",
        entity_type="order",
        entity_id=order.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={
            "order_number": order.order_number,
            "channel": order.channel,
            "table_number": table.table_number if table else None,
            "total_amount": str(order.total_amount),
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_order(_get_order_or_404(db, order.id, current_user))


@router.post("/{order_id}/items", response_model=OrderResponse)
def add_order_item(
    order_id: str,
    payload: OrderItemInput,
    request: Request,
    current_user: User = Depends(require_permission("orders:write")),
    db: Session = Depends(get_db),
) -> dict:
    order = _get_order_or_404(db, order_id, current_user)
    if order.status in ("billed", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot modify a {order.status} order",
        )

    order_item = _build_order_item(db, order, payload, current_user)
    order.items.append(order_item)
    db.flush()
    _recalculate_order_totals(order)

    record_audit_event(
        db,
        action="order.item_added",
        entity_type="order",
        entity_id=order.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={
            "order_number": order.order_number,
            "item": order_item.item_name_snapshot,
            "quantity": order_item.quantity,
            "line_total": str(order_item.line_total),
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_order(_get_order_or_404(db, order.id, current_user))


@router.delete("/{order_id}/items/{order_item_id}", response_model=OrderResponse)
def remove_order_item(
    order_id: str,
    order_item_id: str,
    request: Request,
    current_user: User = Depends(require_permission("orders:write")),
    db: Session = Depends(get_db),
) -> dict:
    order = _get_order_or_404(db, order_id, current_user)
    if order.status in ("billed", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot modify a {order.status} order",
        )

    # Authorization rule: removing items after sending to kitchen requires Owner or Manager
    if order.status != "open" and current_user.role.name not in ("owner", "manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an Owner or Manager can remove items after an order has been sent to the kitchen",
        )

    target = next((it for it in order.items if it.id == order_item_id and it.status != "cancelled"), None)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order item not found")

    item_name = target.item_name_snapshot
    if order.status == "open":
        db.delete(target)
        order.items = [it for it in order.items if it.id != target.id]
    else:
        target.status = "cancelled"

    db.flush()
    _recalculate_order_totals(order)

    record_audit_event(
        db,
        action="order.item_removed",
        entity_type="order",
        entity_id=order.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"order_number": order.order_number, "item": item_name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_order(_get_order_or_404(db, order.id, current_user))


@router.post("/{order_id}/send-to-kitchen", response_model=OrderResponse)
async def send_order_to_kitchen(
    order_id: str,
    request: Request,
    current_user: User = Depends(require_permission("orders:write")),
    db: Session = Depends(get_db),
) -> dict:
    order = _get_order_or_404(db, order_id, current_user)
    active_items = [it for it in order.items if it.status != "cancelled"]
    if not active_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Add at least one item before sending to the kitchen",
        )
    if order.status in ("billed", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot send a {order.status} order to the kitchen",
        )

    order.status = "sent_to_kitchen"
    kot, created = create_kot_for_order(db, order)
    stock_events = deduct_inventory_for_order(db, order, actor_user_id=current_user.id)
    record_audit_event(
        db,
        action="order.sent_to_kitchen",
        entity_type="order",
        entity_id=order.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={
            "order_number": order.order_number,
            "kot_number": kot.kot_number,
            "kot_created": created,
            "item_count": len(active_items),
            "inventory_deducted": len(stock_events),
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(kot)
    if created:
        await ws_manager.broadcast(current_user.outlet_id, "kot.created", serialize_kot(kot))
    return _serialize_order(_get_order_or_404(db, order.id, current_user))


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: str,
    payload: OrderStatusUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permission("orders:write")),
    db: Session = Depends(get_db),
) -> dict:
    order = _get_order_or_404(db, order_id, current_user)
    if payload.status == "cancelled" and order.status != "open" and current_user.role.name not in ("owner", "manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an Owner or Manager can cancel an order after it has been sent to the kitchen",
        )

    prev = order.status
    order.status = payload.status
    if payload.status in ("cancelled", "billed") and order.table_id:
        table = db.query(DiningTable).filter(DiningTable.id == order.table_id).first()
        if table is not None and table.status == "occupied":
            table.status = "cleaning" if payload.status == "billed" else "available"
            table.current_waiter_id = None
            table.opened_at = None

    record_audit_event(
        db,
        action="order.status_updated",
        entity_type="order",
        entity_id=order.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"order_number": order.order_number, "from": prev, "to": order.status},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_order(_get_order_or_404(db, order.id, current_user))
