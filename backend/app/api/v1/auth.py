from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, verify_password
from app.models.auth import Role, User
from app.schemas.auth import LoginRequest, OutletSummary, RestaurantSummary, TokenResponse, UserResponse
from app.services.audit import record_audit_event, serialize_user

router = APIRouter(tags=["auth"])
settings = get_settings()


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    email_normalized = payload.email.strip().lower()
    user = (
        db.query(User)
        .options(joinedload(User.role).selectinload(Role.permissions), joinedload(User.restaurant), joinedload(User.outlet))
        .filter(User.email == email_normalized)
        .first()
    )
    client_ip = request.client.host if request.client else None

    if user is None or not verify_password(payload.password, user.password_hash):
        record_audit_event(
            db,
            action="auth.login_failed",
            entity_type="user",
            entity_id=user.id if user else None,
            restaurant_id=user.restaurant_id if user else None,
            outlet_id=user.outlet_id if user else None,
            actor_user_id=user.id if user else None,
            metadata={"email": email_normalized},
            ip_address=client_ip,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        record_audit_event(
            db,
            action="auth.login_blocked_inactive",
            entity_type="user",
            entity_id=user.id,
            restaurant_id=user.restaurant_id,
            outlet_id=user.outlet_id,
            actor_user_id=user.id,
            metadata={"email": user.email},
            ip_address=client_ip,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive. Please contact the restaurant owner.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        action="auth.login_succeeded",
        entity_type="user",
        entity_id=user.id,
        restaurant_id=user.restaurant_id,
        outlet_id=user.outlet_id,
        actor_user_id=user.id,
        metadata={"role": user.role.name},
        ip_address=client_ip,
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(
        subject=user.id,
        role=user.role.name,
        restaurant_id=user.restaurant_id,
        outlet_id=user.outlet_id,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in_minutes": settings.access_token_expire_minutes,
        "user": serialize_user(user),
    }


@router.get("/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> dict:
    return serialize_user(current_user)


@router.post("/auth/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    record_audit_event(
        db,
        action="auth.logout",
        entity_type="user",
        entity_id=current_user.id,
        restaurant_id=current_user.restaurant_id,
        outlet_id=current_user.outlet_id,
        actor_user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"message": "Logged out successfully"}


@router.get("/outlet/current")
def get_current_outlet(current_user: User = Depends(get_current_user)) -> dict:
    return {
        "restaurant": RestaurantSummary.model_validate(current_user.restaurant).model_dump(),
        "outlet": OutletSummary.model_validate(current_user.outlet).model_dump(),
    }
