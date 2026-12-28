from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.database import get_db
from app.core.deps import require_permission, require_roles
from app.models.auth import User
from app.models.order import Order
from app.models.table import DiningTable
from app.schemas.table import (
    DiningTableCreateRequest,
    DiningTableResponse,
    DiningTableUpdateRequest,
    TableStatusUpdateRequest,
)
from app.services.audit import record_audit_event

router = APIRouter(prefix="/tables", tags=["tables"])


ACTIVE_ORDER_STATUSES = ("open", "sent_to_kitchen", "preparing", "ready", "served")


def _serialize_table(table: DiningTable, active_order: Order | None = None) -> dict:
    order_summary = None
    if active_order is not None:
        item_count = sum(it.quantity for it in active_order.items if it.status != "cancelled")
        order_summary = {
            "id": active_order.id,
            "order_number": active_order.order_number,
            "status": active_order.status,
            "item_count": item_count,
            "total_amount": str(active_order.total_amount),
        }
    return {
        "id": table.id,
        "table_number": table.table_number,
        "display_name": table.display_name,
        "section": table.section,
        "capacity": table.capacity,
        "status": table.status,
        "position_x": table.position_x,
        "position_y": table.position_y,
        "current_waiter_id": table.current_waiter_id,
        "current_waiter_name": table.current_waiter.full_name if table.current_waiter else None,
        "opened_at": table.opened_at,
        "notes": table.notes,
        "is_active": table.is_active,
        "active_order": order_summary,
        "created_at": table.created_at,
        "updated_at": table.updated_at,
    }


def _get_table_or_404(db: Session, table_id: str, user: User) -> DiningTable:
    table = (
        db.query(DiningTable)
        .options(joinedload(DiningTable.current_waiter))
        .filter(
            DiningTable.id == table_id,
            DiningTable.restaurant_id == user.restaurant_id,
            DiningTable.outlet_id == user.outlet_id,
            DiningTable.is_active.is_(True),
        )
        .first()
    )
    if table is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Table not found")
    return table


@router.get("", response_model=list[DiningTableResponse])
def list_tables(
    section: str | None = Query(default=None),
    table_status: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_permission("tables:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = (
        db.query(DiningTable)
        .options(joinedload(DiningTable.current_waiter))
        .filter(
            DiningTable.restaurant_id == current_user.restaurant_id,
            DiningTable.outlet_id == current_user.outlet_id,
            DiningTable.is_active.is_(True),
        )
    )
    if section:
        query = query.filter(func.lower(DiningTable.section) == section.strip().lower())
    if table_status:
        query = query.filter(DiningTable.status == table_status.strip().lower())

    tables = query.order_by(DiningTable.section.asc(), DiningTable.table_number.asc()).all()
    active_orders = (
        db.query(Order)
        .options(selectinload(Order.items))
        .filter(
            Order.outlet_id == current_user.outlet_id,
            Order.table_id.isnot(None),
            Order.status.in_(ACTIVE_ORDER_STATUSES),
        )
        .all()
    )
    order_by_table: dict[str, Order] = {o.table_id: o for o in active_orders if o.table_id}
    return [_serialize_table(t, order_by_table.get(t.id)) for t in tables]


@router.post("", response_model=DiningTableResponse, status_code=status.HTTP_201_CREATED)
def create_table(
    payload: DiningTableCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> dict:
    table_num = payload.table_number.strip().upper()
    existing = (
        db.query(DiningTable)
        .filter(
            DiningTable.outlet_id == current_user.outlet_id,
            func.upper(DiningTable.table_number) == table_num,
        )
        .first()
    )
    if existing is not None and existing.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Table '{table_num}' already exists",
        )

    if existing is not None and not existing.is_active:
        existing.is_active = True
        existing.display_name = payload.display_name.strip()
        existing.section = payload.section.strip()
        existing.capacity = payload.capacity
        existing.status = "available"
        existing.notes = payload.notes.strip() if payload.notes else None
        table = existing
    else:
        table = DiningTable(
            restaurant_id=current_user.restaurant_id,
            outlet_id=current_user.outlet_id,
            table_number=table_num,
            display_name=payload.display_name.strip(),
            section=payload.section.strip(),
            capacity=payload.capacity,
            status="available",
            position_x=payload.position_x,
            position_y=payload.position_y,
            notes=payload.notes.strip() if payload.notes else None,
            is_active=True,
        )
        db.add(table)
    db.flush()

    record_audit_event(
        db,
        action="table.created",
        entity_type="dining_table",
        entity_id=table.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"table_number": table.table_number, "section": table.section, "capacity": table.capacity},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_table(_get_table_or_404(db, table.id, current_user))


@router.patch("/{table_id}", response_model=DiningTableResponse)
def update_table(
    table_id: str,
    payload: DiningTableUpdateRequest,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> dict:
    table = _get_table_or_404(db, table_id, current_user)
    if payload.display_name is not None:
        table.display_name = payload.display_name.strip()
    if payload.section is not None:
        table.section = payload.section.strip()
    if payload.capacity is not None:
        table.capacity = payload.capacity
    if payload.position_x is not None:
        table.position_x = payload.position_x
    if payload.position_y is not None:
        table.position_y = payload.position_y
    if payload.notes is not None:
        table.notes = payload.notes.strip() or None
    db.commit()
    return _serialize_table(_get_table_or_404(db, table.id, current_user))


@router.post("/{table_id}/open", response_model=DiningTableResponse)
def open_table(
    table_id: str,
    request: Request,
    current_user: User = Depends(require_permission("tables:write")),
    db: Session = Depends(get_db),
) -> dict:
    table = _get_table_or_404(db, table_id, current_user)
    if table.status == "occupied":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{table.display_name} is already occupied",
        )
    if table.status == "cleaning":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{table.display_name} is still being cleaned. Mark it available first.",
        )

    table.status = "occupied"
    table.current_waiter_id = current_user.id
    table.opened_at = datetime.now(timezone.utc)

    record_audit_event(
        db,
        action="table.opened",
        entity_type="dining_table",
        entity_id=table.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"table_number": table.table_number},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_table(_get_table_or_404(db, table.id, current_user))


@router.patch("/{table_id}/status", response_model=DiningTableResponse)
def update_table_status(
    table_id: str,
    payload: TableStatusUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permission("tables:write")),
    db: Session = Depends(get_db),
) -> dict:
    table = _get_table_or_404(db, table_id, current_user)
    prev_status = table.status
    table.status = payload.status
    if payload.notes is not None:
        table.notes = payload.notes.strip() or None

    if payload.status == "occupied":
        if table.opened_at is None:
            table.opened_at = datetime.now(timezone.utc)
        if table.current_waiter_id is None:
            table.current_waiter_id = current_user.id
    elif payload.status in ("available", "cleaning"):
        table.opened_at = None
        table.current_waiter_id = None

    record_audit_event(
        db,
        action="table.status_updated",
        entity_type="dining_table",
        entity_id=table.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"table_number": table.table_number, "from": prev_status, "to": table.status},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_table(_get_table_or_404(db, table.id, current_user))


@router.delete("/{table_id}", status_code=status.HTTP_200_OK)
def delete_table(
    table_id: str,
    current_user: User = Depends(require_roles("owner", "manager")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    table = _get_table_or_404(db, table_id, current_user)
    if table.status == "occupied":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot remove an occupied table",
        )
    table.is_active = False
    db.commit()
    return {"message": f"{table.display_name} removed from floor plan"}
