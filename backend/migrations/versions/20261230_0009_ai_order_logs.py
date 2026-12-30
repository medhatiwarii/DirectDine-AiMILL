"""Add ai_order_logs table for controlled AI ordering assistant audit trail.

Revision ID: 20261230_0009
Revises: 20261230_0008
Create Date: 2026-12-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261230_0009"
down_revision: Union[str, None] = "20261230_0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_order_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("restaurant_id", sa.String(length=36), nullable=False),
        sa.Column("outlet_id", sa.String(length=36), nullable=False),
        sa.Column("raw_prompt", sa.String(length=1000), nullable=False),
        sa.Column("parsed_json", sa.JSON(), nullable=False),
        sa.Column("needs_clarification", sa.Boolean(), nullable=False),
        sa.Column("rejected_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["outlet_id"], ["outlets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_order_logs_created_at"), "ai_order_logs", ["created_at"], unique=False)
    op.create_index(op.f("ix_ai_order_logs_outlet_id"), "ai_order_logs", ["outlet_id"], unique=False)
    op.create_index(op.f("ix_ai_order_logs_restaurant_id"), "ai_order_logs", ["restaurant_id"], unique=False)


def downgrade() -> None:
    op.drop_table("ai_order_logs")
