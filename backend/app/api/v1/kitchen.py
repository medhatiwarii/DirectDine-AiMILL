from datetime import datetime, timezone
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.core.database import SessionLocal, get_db
from app.core.deps import require_permission
from app.core.security import decode_access_token
from app.models.auth import Role, User
from app.models.kitchen import KOT, KitchenStation
from app.models.order import Order
from app.services.audit import record_audit_event
from app.services.kitchen import serialize_kot
from app.services.ws_manager import ws_manager

router = APIRouter(tags=["kitchen"])


class KOTStatusRequest(BaseModel):
    status: Literal["accepted", "preparing", "ready", "completed"]


@router.get("/kitchen/stations")
def list_stations(
    current_user: User = Depends(require_permission("kitchen:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    stations = (
        db.query(KitchenStation)
        .filter(
            KitchenStation.outlet_id == current_user.outlet_id,
            KitchenStation.is_active.is_(True),
        )
        .order_by(KitchenStation.name.asc())
        .all()
    )
    return [{"id": s.id, "code": s.code, "name": s.name} for s in stations]


@router.get("/kitchen/kots")
def list_kots(
    kot_status: str | None = Query(default=None, alias="status"),
    station: str | None = Query(default=None),
    include_completed: bool = Query(default=False),
    current_user: User = Depends(require_permission("kitchen:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = (
        db.query(KOT)
        .options(joinedload(KOT.order))
        .filter(
            KOT.restaurant_id == current_user.restaurant_id,
            KOT.outlet_id == current_user.outlet_id,
        )
    )
    if kot_status:
        query = query.filter(KOT.status == kot_status.strip().lower())
    elif not include_completed:
        query = query.filter(KOT.status != "completed")

    kots = query.order_by(KOT.created_at.asc()).all()
    results = []
    for kot in kots:
        payload = serialize_kot(kot)
        if station and station != "all":
            filtered_items = [it for it in payload["items"] if it.get("station") == station]
            if not filtered_items:
                continue
            payload["items"] = filtered_items
        results.append(payload)
    return results


@router.post("/kitchen/kots/{kot_id}/accept")
async def accept_kot(
    kot_id: str,
    request: Request,
    current_user: User = Depends(require_permission("kitchen:write")),
    db: Session = Depends(get_db),
) -> dict:
    return await _transition_kot(db, kot_id, "accepted", current_user, request)


@router.patch("/kitchen/kots/{kot_id}/status")
async def update_kot_status(
    kot_id: str,
    payload: KOTStatusRequest,
    request: Request,
    current_user: User = Depends(require_permission("kitchen:write")),
    db: Session = Depends(get_db),
) -> dict:
    return await _transition_kot(db, kot_id, payload.status, current_user, request)


async def _transition_kot(
    db: Session,
    kot_id: str,
    next_status: str,
    current_user: User,
    request: Request,
) -> dict:
    kot = (
        db.query(KOT)
        .options(joinedload(KOT.order))
        .filter(
            KOT.id == kot_id,
            KOT.restaurant_id == current_user.restaurant_id,
            KOT.outlet_id == current_user.outlet_id,
        )
        .first()
    )
    if kot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="KOT not found")

    now = datetime.now(timezone.utc)
    prev = kot.status
    kot.status = next_status
    if next_status == "accepted" and kot.accepted_at is None:
        kot.accepted_at = now
    elif next_status == "preparing":
        if kot.accepted_at is None:
            kot.accepted_at = now
        kot.preparing_at = now
    elif next_status == "ready":
        kot.ready_at = now
    elif next_status == "completed":
        kot.completed_at = now

    # Sync item snapshot statuses inside KOT
    updated_items = []
    for it in (kot.items_json or []):
        copy_it = dict(it)
        if next_status in ("preparing", "ready"):
            copy_it["status"] = next_status
        elif next_status == "completed":
            copy_it["status"] = "served"
        updated_items.append(copy_it)
    kot.items_json = updated_items

    # Sync linked Order status
    order: Order | None = kot.order
    if order is not None and order.status not in ("billed", "cancelled"):
        if next_status == "preparing":
            order.status = "preparing"
        elif next_status == "ready":
            order.status = "ready"
        elif next_status == "completed" and order.status == "ready":
            order.status = "served"
        for o_item in order.items:
            if o_item.status != "cancelled":
                if next_status in ("preparing", "ready"):
                    o_item.status = next_status
                elif next_status == "completed":
                    o_item.status = "served"

    record_audit_event(
        db,
        action="kot.status_updated",
        entity_type="kot",
        entity_id=kot.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"kot_number": kot.kot_number, "from": prev, "to": next_status},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(kot)

    payload = serialize_kot(kot)
    await ws_manager.broadcast(current_user.outlet_id, "kot.updated", payload)
    return payload


@router.websocket("/ws/kitchen")
async def kitchen_websocket(websocket: WebSocket, token: str = Query(default="")) -> None:
    if not token:
        await websocket.close(code=1008)
        return

    db = SessionLocal()
    try:
        try:
            decoded = decode_access_token(token)
            user_id = decoded.get("sub")
        except jwt.InvalidTokenError:
            await websocket.close(code=1008)
            return

        user = (
            db.query(User)
            .options(joinedload(User.role).selectinload(Role.permissions))
            .filter(User.id == user_id, User.is_active.is_(True))
            .first()
        )
        if user is None or not (
            "kitchen:read" in user.permission_codes or "orders:read" in user.permission_codes
        ):
            await websocket.close(code=1008)
            return
        outlet_id = user.outlet_id
    finally:
        db.close()

    await ws_manager.connect(outlet_id, websocket)
    try:
        await websocket.send_json({"event": "connected", "data": {"outlet_id": outlet_id}})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(outlet_id, websocket)
    except Exception:
        ws_manager.disconnect(outlet_id, websocket)
