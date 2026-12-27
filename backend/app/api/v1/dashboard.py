from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_permission
from app.models.audit import AuditLog
from app.models.auth import Permission, Role, User
from app.schemas.auth import DashboardSummaryResponse
from app.services.audit import serialize_audit_log

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

ROADMAP_MODULES = [
    {
        "key": "auth",
        "title": "Auth, RBAC & Audit Logs",
        "phase": "Day 1",
        "status": "live",
        "description": "JWT staff login, 7 roles, backend permissions enforcement, and audit history.",
    },
    {
        "key": "menu",
        "title": "Menu & Item Versioning",
        "phase": "Day 2",
        "status": "planned",
        "description": "Categories, modifiers, GST configuration, sold-out flags, and historical pricing.",
    },
    {
        "key": "tables",
        "title": "Floor Plan & Tables",
        "phase": "Day 2",
        "status": "planned",
        "description": "Live table status map, table opening, and waiter assignments.",
    },
    {
        "key": "orders",
        "title": "Dine-in & Takeaway Orders",
        "phase": "Day 2",
        "status": "planned",
        "description": "Order capture with modifiers and persistence feeding the shared kitchen queue.",
    },
    {
        "key": "kitchen",
        "title": "KOT & Kitchen Display (KDS)",
        "phase": "Day 3",
        "status": "planned",
        "description": "Real-time WebSocket kitchen queue with accept, preparing, and ready states.",
    },
    {
        "key": "billing",
        "title": "POS, GST & Split Billing",
        "phase": "Day 3",
        "status": "planned",
        "description": "CGST/SGST bills, authorized discounts, split payments, and simulated Cash/UPI.",
    },
    {
        "key": "inventory",
        "title": "Recipe-Based Inventory",
        "phase": "Day 4",
        "status": "planned",
        "description": "Ingredients, recipes, auto-deduction on order confirmation, and low-stock alerts.",
    },
    {
        "key": "direct-ordering",
        "title": "Direct Online Ordering",
        "phase": "Day 4",
        "status": "planned",
        "description": "Public restaurant page with fixed-fee ordering entering the same kitchen queue.",
    },
    {
        "key": "finance",
        "title": "Finance Reconciliation & AI",
        "phase": "Day 5",
        "status": "planned",
        "description": "CSV settlement reconciliation, duplicate refund checks, reports, and AI assistant.",
    },
]


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(require_permission("dashboard:read")),
    db: Session = Depends(get_db),
) -> dict:
    total_staff = (
        db.query(User)
        .filter(
            User.restaurant_id == current_user.restaurant_id,
            User.outlet_id == current_user.outlet_id,
        )
        .count()
    )
    active_staff = (
        db.query(User)
        .filter(
            User.restaurant_id == current_user.restaurant_id,
            User.outlet_id == current_user.outlet_id,
            User.is_active.is_(True),
        )
        .count()
    )
    roles_count = db.query(Role).count()
    permissions_count = db.query(Permission).count()
    audit_events_count = (
        db.query(AuditLog)
        .filter(AuditLog.restaurant_id == current_user.restaurant_id)
        .count()
    )

    recent_events = []
    if "audit:read" in current_user.permission_codes:
        logs = (
            db.query(AuditLog)
            .options(joinedload(AuditLog.actor))
            .filter(AuditLog.restaurant_id == current_user.restaurant_id)
            .order_by(AuditLog.created_at.desc())
            .limit(8)
            .all()
        )
        recent_events = [serialize_audit_log(entry) for entry in logs]

    return {
        "restaurant": current_user.restaurant,
        "outlet": current_user.outlet,
        "metrics": {
            "total_staff": total_staff,
            "active_staff": active_staff,
            "roles_count": roles_count,
            "permissions_count": permissions_count,
            "audit_events_count": audit_events_count,
        },
        "recent_events": recent_events,
        "modules": ROADMAP_MODULES,
    }
