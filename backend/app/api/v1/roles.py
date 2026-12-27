from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.auth import Permission, Role, User
from app.schemas.auth import PermissionResponse, RoleResponse

router = APIRouter(tags=["roles"])


@router.get("/roles", response_model=list[RoleResponse])
def list_roles(
    _current_user: User = Depends(require_permission("roles:read")),
    db: Session = Depends(get_db),
) -> list[Role]:
    return (
        db.query(Role)
        .options(selectinload(Role.permissions))
        .order_by(Role.display_name.asc())
        .all()
    )


@router.get("/permissions", response_model=list[PermissionResponse])
def list_permissions(
    _current_user: User = Depends(require_permission("roles:read")),
    db: Session = Depends(get_db),
) -> list[Permission]:
    return db.query(Permission).order_by(Permission.module.asc(), Permission.code.asc()).all()
