from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.security import hash_password
from app.models.auth import Role, User
from app.schemas.auth import UserCreateRequest, UserResponse, UserStatusUpdateRequest
from app.services.audit import record_audit_event, serialize_user

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserResponse])
def list_users(
    current_user: User = Depends(require_permission("staff:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    users = (
        db.query(User)
        .options(joinedload(User.role).selectinload(Role.permissions), joinedload(User.restaurant), joinedload(User.outlet))
        .filter(
            User.restaurant_id == current_user.restaurant_id,
            User.outlet_id == current_user.outlet_id,
        )
        .order_by(User.created_at.asc())
        .all()
    )
    return [serialize_user(u) for u in users]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    request: Request,
    current_user: User = Depends(require_permission("staff:write")),
    db: Session = Depends(get_db),
) -> dict:
    email_normalized = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_normalized).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A staff account with this email already exists",
        )

    role = db.query(Role).filter(Role.name == payload.role_name.strip().lower()).first()
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown role '{payload.role_name}'",
        )

    user = User(
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        role_id=role.id,
        full_name=payload.full_name.strip(),
        email=email_normalized,
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db,
        action="staff.created",
        entity_type="user",
        entity_id=user.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"email": user.email, "role": role.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    created = (
        db.query(User)
        .options(joinedload(User.role).selectinload(Role.permissions), joinedload(User.restaurant), joinedload(User.outlet))
        .filter(User.id == user.id)
        .first()
    )
    assert created is not None
    return serialize_user(created)


@router.patch("/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: str,
    payload: UserStatusUpdateRequest,
    request: Request,
    current_user: User = Depends(require_permission("staff:write")),
    db: Session = Depends(get_db),
) -> dict:
    user = (
        db.query(User)
        .options(joinedload(User.role).selectinload(Role.permissions), joinedload(User.restaurant), joinedload(User.outlet))
        .filter(
            User.id == user_id,
            User.restaurant_id == current_user.restaurant_id,
            User.outlet_id == current_user.outlet_id,
        )
        .first()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff account not found")

    if user.id == current_user.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account",
        )

    user.is_active = payload.is_active
    record_audit_event(
        db,
        action="staff.status_updated",
        entity_type="user",
        entity_id=user.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        metadata={"email": user.email, "is_active": user.is_active},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)
