from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.auth import User


def serialize_user(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role_id": user.role.id,
        "role_name": user.role.name,
        "role_display_name": user.role.display_name,
        "permissions": user.permission_codes,
        "restaurant_id": user.restaurant_id,
        "restaurant_name": user.restaurant.name,
        "outlet_id": user.outlet_id,
        "outlet_name": user.outlet.name,
        "outlet_code": user.outlet.code,
        "is_active": user.is_active,
        "last_login_at": user.last_login_at,
        "created_at": user.created_at,
    }


def serialize_audit_log(log: AuditLog) -> dict[str, Any]:
    return {
        "id": log.id,
        "action": log.action,
        "entity_type": log.entity_type,
        "entity_id": log.entity_id,
        "actor_user_id": log.actor_user_id,
        "actor_name": log.actor.full_name if log.actor else None,
        "actor_email": log.actor.email if log.actor else None,
        "metadata_json": log.metadata_json,
        "ip_address": log.ip_address,
        "created_at": log.created_at,
    }


def record_audit_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    restaurant_id: str | None = None,
    outlet_id: str | None = None,
    actor_user_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        restaurant_id=restaurant_id,
        outlet_id=outlet_id,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_json=metadata,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry
