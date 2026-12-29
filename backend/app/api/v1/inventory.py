from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.auth import User
from app.models.inventory import Ingredient, Recipe, StockMovement
from app.models.menu import MenuItem
from app.services.audit import record_audit_event

router = APIRouter(prefix="/inventory", tags=["inventory"])


class IngredientCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    sku: str = Field(min_length=2, max_length=40)
    unit: Literal["g", "kg", "ml", "l", "pcs"] = "g"
    current_stock: Decimal = Field(default=Decimal("0.000"))
    reorder_level: Decimal = Field(default=Decimal("500.000"), ge=Decimal("0.000"))
    unit_cost: Decimal = Field(default=Decimal("0.0000"), ge=Decimal("0.0000"))


class StockAdjustRequest(BaseModel):
    movement_type: Literal["purchase", "wastage", "adjustment"]
    quantity_delta: Decimal
    notes: str | None = Field(default=None, max_length=255)


class RecipeCreateRequest(BaseModel):
    menu_item_id: str
    ingredient_id: str
    quantity_required: Decimal = Field(gt=Decimal("0.000"))


def _serialize_ingredient(ing: Ingredient) -> dict:
    stock = Decimal(ing.current_stock)
    reorder = Decimal(ing.reorder_level)
    return {
        "id": ing.id,
        "name": ing.name,
        "sku": ing.sku,
        "unit": ing.unit,
        "current_stock": str(stock),
        "reorder_level": str(reorder),
        "unit_cost": str(ing.unit_cost),
        "is_low_stock": stock <= reorder,
        "is_negative_stock": stock < Decimal("0"),
    }


@router.get("/ingredients")
def list_ingredients(
    current_user: User = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    ings = (
        db.query(Ingredient)
        .filter(
            Ingredient.restaurant_id == current_user.restaurant_id,
            Ingredient.outlet_id == current_user.outlet_id,
            Ingredient.is_active.is_(True),
        )
        .order_by(Ingredient.name.asc())
        .all()
    )
    return [_serialize_ingredient(i) for i in ings]


@router.post("/ingredients", status_code=status.HTTP_201_CREATED)
def create_ingredient(
    payload: IngredientCreateRequest,
    request: Request,
    current_user: User = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
) -> dict:
    sku_clean = payload.sku.strip().upper()
    if (
        db.query(Ingredient)
        .filter(Ingredient.outlet_id == current_user.outlet_id, func.upper(Ingredient.sku) == sku_clean)
        .first()
        is not None
    ):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"SKU '{sku_clean}' already exists")

    ing = Ingredient(
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        name=payload.name.strip(),
        sku=sku_clean,
        unit=payload.unit,
        current_stock=payload.current_stock,
        reorder_level=payload.reorder_level,
        unit_cost=payload.unit_cost,
        is_active=True,
    )
    db.add(ing)
    db.flush()

    if payload.current_stock != Decimal("0"):
        db.add(
            StockMovement(
                restaurant_id=current_user.restaurant_id,
                outlet_id=current_user.outlet_id,
                ingredient_id=ing.id,
                movement_type="purchase",
                quantity_delta=payload.current_stock,
                balance_after=ing.current_stock,
                reference_type="opening_stock",
                notes="Initial stock balance",
                created_by_user_id=current_user.id,
            )
        )

    record_audit_event(
        db,
        action="inventory.ingredient_created",
        entity_type="ingredient",
        entity_id=ing.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"name": ing.name, "sku": ing.sku, "stock": str(ing.current_stock)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(ing)
    return _serialize_ingredient(ing)


@router.post("/ingredients/{ingredient_id}/adjust")
def adjust_stock(
    ingredient_id: str,
    payload: StockAdjustRequest,
    request: Request,
    current_user: User = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
) -> dict:
    ing = (
        db.query(Ingredient)
        .filter(
            Ingredient.id == ingredient_id,
            Ingredient.outlet_id == current_user.outlet_id,
            Ingredient.is_active.is_(True),
        )
        .first()
    )
    if ing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found")

    delta = payload.quantity_delta
    if payload.movement_type == "purchase" and delta < 0:
        delta = abs(delta)
    elif payload.movement_type == "wastage" and delta > 0:
        delta = -delta

    ing.current_stock = Decimal(ing.current_stock) + delta
    db.add(
        StockMovement(
            restaurant_id=current_user.restaurant_id,
            outlet_id=current_user.outlet_id,
            ingredient_id=ing.id,
            movement_type=payload.movement_type,
            quantity_delta=delta,
            balance_after=ing.current_stock,
            reference_type="manual_adjustment",
            notes=payload.notes.strip() if payload.notes else None,
            created_by_user_id=current_user.id,
        )
    )
    record_audit_event(
        db,
        action="inventory.stock_adjusted",
        entity_type="ingredient",
        entity_id=ing.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"sku": ing.sku, "type": payload.movement_type, "delta": str(delta), "balance": str(ing.current_stock)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(ing)
    return _serialize_ingredient(ing)


@router.get("/alerts")
def list_alerts(
    current_user: User = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    ings = (
        db.query(Ingredient)
        .filter(
            Ingredient.outlet_id == current_user.outlet_id,
            Ingredient.is_active.is_(True),
            Ingredient.current_stock <= Ingredient.reorder_level,
        )
        .order_by(Ingredient.current_stock.asc())
        .all()
    )
    return [_serialize_ingredient(i) for i in ings]


@router.get("/recipes")
def list_recipes(
    menu_item_id: str | None = Query(default=None),
    current_user: User = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = (
        db.query(Recipe)
        .options(joinedload(Recipe.menu_item), joinedload(Recipe.ingredient))
        .join(MenuItem, Recipe.menu_item_id == MenuItem.id)
        .filter(MenuItem.outlet_id == current_user.outlet_id)
    )
    if menu_item_id:
        query = query.filter(Recipe.menu_item_id == menu_item_id)
    rows = query.order_by(MenuItem.name.asc()).all()
    return [
        {
            "id": r.id,
            "menu_item_id": r.menu_item_id,
            "menu_item_name": r.menu_item.name,
            "ingredient_id": r.ingredient_id,
            "ingredient_name": r.ingredient.name,
            "ingredient_unit": r.ingredient.unit,
            "quantity_required": str(r.quantity_required),
        }
        for r in rows
    ]


@router.post("/recipes", status_code=status.HTTP_201_CREATED)
def upsert_recipe(
    payload: RecipeCreateRequest,
    current_user: User = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
) -> dict:
    item = db.query(MenuItem).filter(MenuItem.id == payload.menu_item_id, MenuItem.outlet_id == current_user.outlet_id).first()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    ing = db.query(Ingredient).filter(Ingredient.id == payload.ingredient_id, Ingredient.outlet_id == current_user.outlet_id).first()
    if ing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ingredient not found")

    existing = (
        db.query(Recipe)
        .filter(Recipe.menu_item_id == item.id, Recipe.ingredient_id == ing.id)
        .first()
    )
    if existing is not None:
        existing.quantity_required = payload.quantity_required
        rec = existing
    else:
        rec = Recipe(menu_item_id=item.id, ingredient_id=ing.id, quantity_required=payload.quantity_required)
        db.add(rec)
    db.commit()
    db.refresh(rec)
    return {
        "id": rec.id,
        "menu_item_id": item.id,
        "menu_item_name": item.name,
        "ingredient_id": ing.id,
        "ingredient_name": ing.name,
        "ingredient_unit": ing.unit,
        "quantity_required": str(rec.quantity_required),
    }


@router.delete("/recipes/{recipe_id}", status_code=status.HTTP_200_OK)
def delete_recipe(
    recipe_id: str,
    current_user: User = Depends(require_permission("inventory:write")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    rec = (
        db.query(Recipe)
        .join(MenuItem)
        .filter(Recipe.id == recipe_id, MenuItem.outlet_id == current_user.outlet_id)
        .first()
    )
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe link not found")
    db.delete(rec)
    db.commit()
    return {"message": "Recipe entry deleted"}


@router.get("/movements")
def list_movements(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_permission("inventory:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = (
        db.query(StockMovement)
        .options(joinedload(StockMovement.ingredient))
        .filter(StockMovement.outlet_id == current_user.outlet_id)
        .order_by(StockMovement.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": m.id,
            "ingredient_name": m.ingredient.name,
            "ingredient_unit": m.ingredient.unit,
            "movement_type": m.movement_type,
            "quantity_delta": str(m.quantity_delta),
            "balance_after": str(m.balance_after),
            "reference_type": m.reference_type,
            "notes": m.notes,
            "created_at": m.created_at.isoformat(),
        }
        for m in rows
    ]
