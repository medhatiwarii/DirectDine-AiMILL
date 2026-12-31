"""Add settlements, settlement_lines, and refunds tables for financial reconciliation.

Revision ID: 20261230_0008
Revises: 20261229_0007
Create Date: 2026-12-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261230_0008"
down_revision: Union[str, None] = "20261229_0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "settlements",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("restaurant_id", sa.String(length=36), nullable=False),
        sa.Column("outlet_id", sa.String(length=36), nullable=False),
        sa.Column("source_name", sa.String(length=60), nullable=False),
        sa.Column("file_name", sa.String(length=160), nullable=False),
        sa.Column("expected_total", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("received_total", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("discrepancy_total", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_lines", sa.Integer(), nullable=False),
        sa.Column("exception_count", sa.Integer(), nullable=False),
        sa.Column("duplicate_refund_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("uploaded_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["outlet_id"], ["outlets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_settlements_created_at"), "settlements", ["created_at"], unique=False)
    op.create_index(op.f("ix_settlements_outlet_id"), "settlements", ["outlet_id"], unique=False)
    op.create_index(op.f("ix_settlements_restaurant_id"), "settlements", ["restaurant_id"], unique=False)
    op.create_index(op.f("ix_settlements_status"), "settlements", ["status"], unique=False)

    op.create_table(
        "settlement_lines",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("settlement_id", sa.String(length=36), nullable=False),
        sa.Column("order_reference", sa.String(length=64), nullable=False),
        sa.Column("channel", sa.String(length=32), nullable=False),
        sa.Column("line_type", sa.String(length=20), nullable=False),
        sa.Column("expected_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("received_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("fee_deducted", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("refund_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("refund_reference", sa.String(length=64), nullable=True),
        sa.Column("discrepancy_amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["settlement_id"], ["settlements.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_settlement_lines_order_reference"), "settlement_lines", ["order_reference"], unique=False)
    op.create_index(op.f("ix_settlement_lines_settlement_id"), "settlement_lines", ["settlement_id"], unique=False)
    op.create_index(op.f("ix_settlement_lines_status"), "settlement_lines", ["status"], unique=False)

    op.create_table(
        "refunds",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("restaurant_id", sa.String(length=36), nullable=False),
        sa.Column("outlet_id", sa.String(length=36), nullable=False),
        sa.Column("order_reference", sa.String(length=64), nullable=False),
        sa.Column("refund_reference", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("is_duplicate", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["outlet_id"], ["outlets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_refunds_created_at"), "refunds", ["created_at"], unique=False)
    op.create_index(op.f("ix_refunds_order_reference"), "refunds", ["order_reference"], unique=False)
    op.create_index(op.f("ix_refunds_outlet_id"), "refunds", ["outlet_id"], unique=False)
    op.create_index(op.f("ix_refunds_refund_reference"), "refunds", ["refund_reference"], unique=False)
    op.create_index(op.f("ix_refunds_restaurant_id"), "refunds", ["restaurant_id"], unique=False)
    op.create_index(op.f("ix_refunds_status"), "refunds", ["status"], unique=False)


def downgrade() -> None:
    op.drop_table("refunds")
    op.drop_table("settlement_lines")
    op.drop_table("settlements")
