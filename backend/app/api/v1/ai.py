from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload

from app.ai.parser import AIParsedOrderSchema, parse_natural_language_order
from app.core.database import get_db
from app.core.deps import require_permission
from app.models.ai_log import AIOrderLog
from app.models.auth import User
from app.models.menu import MenuItem
from app.models.restaurant import Outlet, Restaurant

router = APIRouter(tags=["ai-ordering"])


class AIParseRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=1000)


@router.post("/public/restaurant/{slug}/ai-parse", response_model=AIParsedOrderSchema)
def parse_public_ai_order(
    slug: str,
    payload: AIParseRequest,
    db: Session = Depends(get_db),
) -> AIParsedOrderSchema:
    restaurant = db.query(Restaurant).filter(Restaurant.slug == slug, Restaurant.is_active.is_(True)).first()
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    outlet = db.query(Outlet).filter(Outlet.restaurant_id == restaurant.id, Outlet.is_active.is_(True)).first()
    if outlet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active outlet found")

    menu_items = (
        db.query(MenuItem)
        .options(selectinload(MenuItem.modifiers))
        .filter(MenuItem.outlet_id == outlet.id, MenuItem.is_active.is_(True))
        .all()
    )

    try:
        parsed = parse_natural_language_order(payload.prompt, menu_items)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not safely parse order request against menu schema",
        ) from exc

    db.add(
        AIOrderLog(
            restaurant_id=restaurant.id,
            outlet_id=outlet.id,
            raw_prompt=payload.prompt.strip(),
            parsed_json=parsed.model_dump(),
            needs_clarification=parsed.status != "ready_for_confirmation",
            rejected_count=len(parsed.rejected),
        )
    )
    db.commit()
    return parsed


@router.get("/ai/logs")
def list_ai_logs(
    current_user: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = (
        db.query(AIOrderLog)
        .filter(AIOrderLog.outlet_id == current_user.outlet_id)
        .order_by(AIOrderLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "raw_prompt": r.raw_prompt,
            "parsed_json": r.parsed_json,
            "needs_clarification": r.needs_clarification,
            "rejected_count": r.rejected_count,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
