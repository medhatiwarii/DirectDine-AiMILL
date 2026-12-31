from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import generate_uuid, utc_now


class KitchenStation(Base):
    __tablename__ = "kitchen_stations"
    __table_args__ = (UniqueConstraint("outlet_id", "code", name="uq_kitchen_stations_outlet_code"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    restaurant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("restaurants.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    outlet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("outlets.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class KOT(Base):
    __tablename__ = "kots"
    __table_args__ = (
        UniqueConstraint("outlet_id", "kot_number", name="uq_kots_outlet_number"),
        UniqueConstraint("idempotency_key", name="uq_kots_idempotency_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    restaurant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("restaurants.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    outlet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("outlets.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    kot_number: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    channel: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    table_label: Mapped[str] = mapped_column(String(60), nullable=False)
    # Status: queued, accepted, preparing, ready, completed
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True, nullable=False)
    # Sanitized kitchen items only — NO prices, NO GST, NO customer phone/email
    items_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)

    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    preparing_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ready_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    order: Mapped["Order"] = relationship(foreign_keys=[order_id], lazy="joined")  # noqa: F821
