from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
        db_name = db.execute(text("SELECT current_database()")).scalar_one() if db.get_bind().dialect.name == "postgresql" else "test-in-memory"
        db_dialect = db.get_bind().dialect.name
        db_status = "connected"
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Database connection failed. Confirm PostgreSQL is running and "
                "DATABASE_URL in backend/.env is valid."
            ),
        ) from exc

    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.app_env,
        "database": db_status,
        "database_engine": db_dialect,
        "database_name": str(db_name),
    }
