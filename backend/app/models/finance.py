from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import generate_uuid, utc_now


class Settlement(Base):
    __tablename__ = "settlements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    restaurant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("restaurants.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    outlet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("outlets.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    source_name: Mapped[str] = mapped_column(String(60), default="csv_import", nullable=False)
    file_name: Mapped[str] = mapped_column(String(160), nullable=False)
    expected_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    received_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    discrepancy_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total_lines: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    exception_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_refund_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Status: reconciled, exceptions_found
    status: Mapped[str] = mapped_column(String(24), default="reconciled", index=True, nullable=False)
    uploaded_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)

    lines: Mapped[list["SettlementLine"]] = relationship(
        back_populates="settlement", cascade="all, delete-orphan", lazy="selectin"
    )


class SettlementLine(Base):
    __tablename__ = "settlement_lines"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    settlement_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("settlements.id", ondelete="CASCADE"), index=True, nullable=False
    )
    order_reference: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    channel: Mapped[str] = mapped_column(String(32), default="direct_online", nullable=False)
    line_type: Mapped[str] = mapped_column(String(20), default="payout", nullable=False)
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    received_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    fee_deducted: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    refund_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)
    discrepancy_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    # Status: matched, short_payout, over_payout, refund_recorded, duplicate_refund
    status: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    settlement: Mapped["Settlement"] = relationship(back_populates="lines")


class Refund(Base):
    __tablename__ = "refunds"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    restaurant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("restaurants.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    outlet_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("outlets.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    order_reference: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    refund_reference: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Status: recorded, flagged_duplicate, resolved
    status: Mapped[str] = mapped_column(String(24), default="recorded", index=True, nullable=False)
    created_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)
