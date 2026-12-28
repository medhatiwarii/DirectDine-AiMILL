from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.auth import User
from app.models.menu import MenuCategory, MenuItem, MenuItemVersion, Modifier
from app.schemas.menu import (
    MenuCategoryCreateRequest,
    MenuCategoryResponse,
    MenuCategoryUpdateRequest,
    MenuItemCreateRequest,
    MenuItemResponse,
    MenuItemUpdateRequest,
    MenuItemVersionResponse,
    ModifierCreateRequest,
    ModifierResponse,
    ModifierUpdateRequest,
    SoldOutToggleRequest,
)
from app.services.audit import record_audit_event

router = APIRouter(prefix="/menu", tags=["menu"])


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _serialize_item(item: MenuItem) -> dict:
    return {
        "id": item.id,
        "category_id": item.category_id,
        "category_name": item.category.name,
        "name": item.name,
        "description": item.description,
        "price": item.price,
        "gst_rate": item.gst_rate,
        "is_veg": item.is_veg,
        "is_sold_out": item.is_sold_out,
        "is_active": item.is_active,
        "station": item.station,
        "current_version": item.current_version,
        "modifiers": item.modifiers,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def _get_item_or_404(db: Session, item_id: str, user: User) -> MenuItem:
    item = (
        db.query(MenuItem)
        .options(joinedload(MenuItem.category), selectinload(MenuItem.modifiers))
        .filter(
            MenuItem.id == item_id,
            MenuItem.restaurant_id == user.restaurant_id,
            MenuItem.outlet_id == user.outlet_id,
            MenuItem.is_active.is_(True),
        )
        .first()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return item


# --- Categories ---


@router.get("/categories", response_model=list[MenuCategoryResponse])
def list_categories(
    include_inactive: bool = False,
    current_user: User = Depends(require_permission("menu:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(MenuCategory).filter(
        MenuCategory.restaurant_id == current_user.restaurant_id,
        MenuCategory.outlet_id == current_user.outlet_id,
    )
    if not include_inactive:
        query = query.filter(MenuCategory.is_active.is_(True))
    categories = query.order_by(MenuCategory.display_order.asc(), MenuCategory.name.asc()).all()

    counts = dict(
        db.query(MenuItem.category_id, func.count(MenuItem.id))
        .filter(
            MenuItem.outlet_id == current_user.outlet_id,
            MenuItem.is_active.is_(True),
        )
        .group_by(MenuItem.category_id)
        .all()
    )

    return [
        {
            "id": cat.id,
            "name": cat.name,
            "description": cat.description,
            "display_order": cat.display_order,
            "is_active": cat.is_active,
            "item_count": int(counts.get(cat.id, 0)),
            "created_at": cat.created_at,
            "updated_at": cat.updated_at,
        }
        for cat in categories
    ]


@router.post("/categories", response_model=MenuCategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: MenuCategoryCreateRequest,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict:
    name_clean = payload.name.strip()
    existing = (
        db.query(MenuCategory)
        .filter(
            MenuCategory.outlet_id == current_user.outlet_id,
            func.lower(MenuCategory.name) == name_clean.lower(),
        )
        .first()
    )
    if existing is not None:
        if not existing.is_active:
            existing.is_active = True
            existing.description = payload.description.strip() if payload.description else None
            existing.display_order = payload.display_order
            record_audit_event(
                db,
                action="menu.category_restored",
                entity_type="menu_category",
                entity_id=existing.id,
                restaurant_id=current_user.restaurant_id,
                outlet_id=current_user.outlet_id,
                actor_user_id=current_user.id,
                metadata={"name": existing.name},
                ip_address=request.client.host if request.client else None,
            )
            db.commit()
            db.refresh(existing)
            return {
                "id": existing.id,
                "name": existing.name,
                "description": existing.description,
                "display_order": existing.display_order,
                "is_active": existing.is_active,
                "item_count": 0,
                "created_at": existing.created_at,
                "updated_at": existing.updated_at,
            }
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Category '{name_clean}' already exists",
        )

    cat = MenuCategory(
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        name=name_clean,
        description=payload.description.strip() if payload.description else None,
        display_order=payload.display_order,
        is_active=True,
    )
    db.add(cat)
    db.flush()

    record_audit_event(
        db,
        action="menu.category_created",
        entity_type="menu_category",
        entity_id=cat.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"name": cat.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(cat)
    return {
        "id": cat.id,
        "name": cat.name,
        "description": cat.description,
        "display_order": cat.display_order,
        "is_active": cat.is_active,
        "item_count": 0,
        "created_at": cat.created_at,
        "updated_at": cat.updated_at,
    }


@router.patch("/categories/{category_id}", response_model=MenuCategoryResponse)
def update_category(
    category_id: str,
    payload: MenuCategoryUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict:
    cat = (
        db.query(MenuCategory)
        .filter(
            MenuCategory.id == category_id,
            MenuCategory.restaurant_id == current_user.restaurant_id,
            MenuCategory.outlet_id == current_user.outlet_id,
        )
        .first()
    )
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    if payload.name is not None:
        new_name = payload.name.strip()
        dup = (
            db.query(MenuCategory)
            .filter(
                MenuCategory.outlet_id == current_user.outlet_id,
                func.lower(MenuCategory.name) == new_name.lower(),
                MenuCategory.id != cat.id,
            )
            .first()
        )
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Category '{new_name}' already exists",
            )
        cat.name = new_name
    if payload.description is not None:
        cat.description = payload.description.strip() or None
    if payload.display_order is not None:
        cat.display_order = payload.display_order
    if payload.is_active is not None:
        cat.is_active = payload.is_active

    record_audit_event(
        db,
        action="menu.category_updated",
        entity_type="menu_category",
        entity_id=cat.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"name": cat.name, "is_active": cat.is_active},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(cat)

    item_count = (
        db.query(func.count(MenuItem.id))
        .filter(MenuItem.category_id == cat.id, MenuItem.is_active.is_(True))
        .scalar()
        or 0
    )
    return {
        "id": cat.id,
        "name": cat.name,
        "description": cat.description,
        "display_order": cat.display_order,
        "is_active": cat.is_active,
        "item_count": int(item_count),
        "created_at": cat.created_at,
        "updated_at": cat.updated_at,
    }


@router.delete("/categories/{category_id}", status_code=status.HTTP_200_OK)
def delete_category(
    category_id: str,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    cat = (
        db.query(MenuCategory)
        .filter(
            MenuCategory.id == category_id,
            MenuCategory.restaurant_id == current_user.restaurant_id,
            MenuCategory.outlet_id == current_user.outlet_id,
        )
        .first()
    )
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

    active_items = (
        db.query(func.count(MenuItem.id))
        .filter(MenuItem.category_id == cat.id, MenuItem.is_active.is_(True))
        .scalar()
        or 0
    )
    if active_items > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete '{cat.name}' while it has {active_items} active menu item(s). Move or remove items first.",
        )

    cat.is_active = False
    record_audit_event(
        db,
        action="menu.category_deleted",
        entity_type="menu_category",
        entity_id=cat.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"name": cat.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"message": f"Category '{cat.name}' removed"}


# --- Menu Items ---


@router.get("/items", response_model=list[MenuItemResponse])
def list_items(
    category_id: str | None = Query(default=None),
    search: str | None = Query(default=None),
    is_veg: bool | None = Query(default=None),
    only_available: bool = Query(default=False),
    current_user: User = Depends(require_permission("menu:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = (
        db.query(MenuItem)
        .options(joinedload(MenuItem.category), selectinload(MenuItem.modifiers))
        .filter(
            MenuItem.restaurant_id == current_user.restaurant_id,
            MenuItem.outlet_id == current_user.outlet_id,
            MenuItem.is_active.is_(True),
        )
    )
    if category_id:
        query = query.filter(MenuItem.category_id == category_id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(MenuItem.name.ilike(pattern) | MenuItem.description.ilike(pattern))
    if is_veg is not None:
        query = query.filter(MenuItem.is_veg.is_(is_veg))
    if only_available:
        query = query.filter(MenuItem.is_sold_out.is_(False))

    items = query.order_by(MenuItem.name.asc()).all()
    return [_serialize_item(item) for item in items]


@router.get("/items/{item_id}", response_model=MenuItemResponse)
def get_item(
    item_id: str,
    current_user: User = Depends(require_permission("menu:read")),
    db: Session = Depends(get_db),
) -> dict:
    return _serialize_item(_get_item_or_404(db, item_id, current_user))


@router.post("/items", response_model=MenuItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(
    payload: MenuItemCreateRequest,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict:
    category = (
        db.query(MenuCategory)
        .filter(
            MenuCategory.id == payload.category_id,
            MenuCategory.restaurant_id == current_user.restaurant_id,
            MenuCategory.outlet_id == current_user.outlet_id,
            MenuCategory.is_active.is_(True),
        )
        .first()
    )
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected menu category not found")

    item = MenuItem(
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        category_id=category.id,
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
        price=_money(payload.price),
        gst_rate=_money(payload.gst_rate),
        is_veg=payload.is_veg,
        is_sold_out=payload.is_sold_out,
        is_active=True,
        station=payload.station.strip().lower(),
        current_version=1,
    )
    db.add(item)
    db.flush()

    db.add(
        MenuItemVersion(
            menu_item_id=item.id,
            version_number=1,
            name_snapshot=item.name,
            price_snapshot=item.price,
            gst_rate_snapshot=item.gst_rate,
            changed_by_user_id=current_user.id,
            change_reason="Initial menu item creation",
        )
    )

    record_audit_event(
        db,
        action="menu.item_created",
        entity_type="menu_item",
        entity_id=item.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"name": item.name, "price": str(item.price), "gst_rate": str(item.gst_rate)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_item(_get_item_or_404(db, item.id, current_user))


@router.patch("/items/{item_id}", response_model=MenuItemResponse)
def update_item(
    item_id: str,
    payload: MenuItemUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict:
    item = _get_item_or_404(db, item_id, current_user)
    version_bump = False
    previous_price = item.price
    previous_gst = item.gst_rate

    if payload.category_id is not None and payload.category_id != item.category_id:
        cat = (
            db.query(MenuCategory)
            .filter(
                MenuCategory.id == payload.category_id,
                MenuCategory.outlet_id == current_user.outlet_id,
                MenuCategory.is_active.is_(True),
            )
            .first()
        )
        if cat is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu category not found")
        item.category_id = cat.id

    if payload.name is not None and payload.name.strip() != item.name:
        item.name = payload.name.strip()
        version_bump = True
    if payload.description is not None:
        item.description = payload.description.strip() or None
    if payload.price is not None:
        new_price = _money(payload.price)
        if new_price != item.price:
            item.price = new_price
            version_bump = True
    if payload.gst_rate is not None:
        new_gst = _money(payload.gst_rate)
        if new_gst != item.gst_rate:
            item.gst_rate = new_gst
            version_bump = True
    if payload.is_veg is not None:
        item.is_veg = payload.is_veg
    if payload.is_sold_out is not None:
        item.is_sold_out = payload.is_sold_out
    if payload.station is not None:
        item.station = payload.station.strip().lower()

    if version_bump:
        item.current_version += 1
        db.add(
            MenuItemVersion(
                menu_item_id=item.id,
                version_number=item.current_version,
                name_snapshot=item.name,
                price_snapshot=item.price,
                gst_rate_snapshot=item.gst_rate,
                changed_by_user_id=current_user.id,
                change_reason=payload.change_reason or "Menu item updated",
            )
        )

    record_audit_event(
        db,
        action="menu.item_updated",
        entity_type="menu_item",
        entity_id=item.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={
            "name": item.name,
            "version": item.current_version,
            "previous_price": str(previous_price),
            "new_price": str(item.price),
            "previous_gst": str(previous_gst),
            "new_gst": str(item.gst_rate),
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_item(_get_item_or_404(db, item.id, current_user))


@router.patch("/items/{item_id}/sold-out", response_model=MenuItemResponse)
def toggle_sold_out(
    item_id: str,
    payload: SoldOutToggleRequest,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict:
    item = _get_item_or_404(db, item_id, current_user)
    item.is_sold_out = payload.is_sold_out
    record_audit_event(
        db,
        action="menu.item_sold_out_toggled",
        entity_type="menu_item",
        entity_id=item.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"name": item.name, "is_sold_out": item.is_sold_out},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return _serialize_item(_get_item_or_404(db, item.id, current_user))


@router.delete("/items/{item_id}", status_code=status.HTTP_200_OK)
def delete_item(
    item_id: str,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    item = _get_item_or_404(db, item_id, current_user)
    item.is_active = False
    record_audit_event(
        db,
        action="menu.item_deleted",
        entity_type="menu_item",
        entity_id=item.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"name": item.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"message": f"Menu item '{item.name}' archived"}


@router.get("/items/{item_id}/versions", response_model=list[MenuItemVersionResponse])
def get_item_versions(
    item_id: str,
    current_user: User = Depends(require_permission("menu:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    item = _get_item_or_404(db, item_id, current_user)
    versions = (
        db.query(MenuItemVersion)
        .options(joinedload(MenuItemVersion.changed_by))
        .filter(MenuItemVersion.menu_item_id == item.id)
        .order_by(MenuItemVersion.version_number.desc())
        .all()
    )
    return [
        {
            "id": v.id,
            "menu_item_id": v.menu_item_id,
            "version_number": v.version_number,
            "name_snapshot": v.name_snapshot,
            "price_snapshot": v.price_snapshot,
            "gst_rate_snapshot": v.gst_rate_snapshot,
            "changed_by_name": v.changed_by.full_name if v.changed_by else None,
            "change_reason": v.change_reason,
            "created_at": v.created_at,
        }
        for v in versions
    ]


# --- Modifiers ---


@router.post("/items/{item_id}/modifiers", response_model=ModifierResponse, status_code=status.HTTP_201_CREATED)
def add_modifier(
    item_id: str,
    payload: ModifierCreateRequest,
    request: Request,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> Modifier:
    item = _get_item_or_404(db, item_id, current_user)
    modifier = Modifier(
        menu_item_id=item.id,
        name=payload.name.strip(),
        group_name=payload.group_name.strip(),
        price_delta=_money(payload.price_delta),
        is_available=payload.is_available,
    )
    db.add(modifier)
    db.flush()

    record_audit_event(
        db,
        action="menu.modifier_added",
        entity_type="modifier",
        entity_id=modifier.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"item": item.name, "modifier": modifier.name, "price_delta": str(modifier.price_delta)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(modifier)
    return modifier


@router.patch("/modifiers/{modifier_id}", response_model=ModifierResponse)
def update_modifier(
    modifier_id: str,
    payload: ModifierUpdateRequest,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> Modifier:
    modifier = (
        db.query(Modifier)
        .join(MenuItem)
        .filter(
            Modifier.id == modifier_id,
            MenuItem.outlet_id == current_user.outlet_id,
            MenuItem.restaurant_id == current_user.restaurant_id,
        )
        .first()
    )
    if modifier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Modifier not found")

    if payload.name is not None:
        modifier.name = payload.name.strip()
    if payload.group_name is not None:
        modifier.group_name = payload.group_name.strip()
    if payload.price_delta is not None:
        modifier.price_delta = _money(payload.price_delta)
    if payload.is_available is not None:
        modifier.is_available = payload.is_available

    db.commit()
    db.refresh(modifier)
    return modifier


@router.delete("/modifiers/{modifier_id}", status_code=status.HTTP_200_OK)
def delete_modifier(
    modifier_id: str,
    current_user: User = Depends(require_permission("menu:write")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    modifier = (
        db.query(Modifier)
        .join(MenuItem)
        .filter(
            Modifier.id == modifier_id,
            MenuItem.outlet_id == current_user.outlet_id,
            MenuItem.restaurant_id == current_user.restaurant_id,
        )
        .first()
    )
    if modifier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Modifier not found")
    name = modifier.name
    db.delete(modifier)
    db.commit()
    return {"message": f"Modifier '{name}' deleted"}
