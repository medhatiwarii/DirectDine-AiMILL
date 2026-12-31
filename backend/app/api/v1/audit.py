from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.audit import AuditLog
from app.models.auth import User
from app.schemas.auth import AuditLogResponse
from app.services.audit import serialize_audit_log

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=list[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    logs = (
        db.query(AuditLog)
        .options(joinedload(AuditLog.actor))
        .filter(
            (AuditLog.restaurant_id == current_user.restaurant_id) | (AuditLog.restaurant_id.is_(None))
        )
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [serialize_audit_log(entry) for entry in logs]
