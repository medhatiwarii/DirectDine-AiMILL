"""Add kitchen_stations and kots tables for KOT and real-time KDS.

Revision ID: 20261229_0005
Revises: 20261228_0004
Create Date: 2026-12-29
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261229_0005"
down_revision: Union[str, None] = "20261228_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "kitchen_stations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("restaurant_id", sa.String(length=36), nullable=False),
        sa.Column("outlet_id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["outlet_id"], ["outlets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("outlet_id", "code", name="uq_kitchen_stations_outlet_code"),
    )
    op.create_index(op.f("ix_kitchen_stations_outlet_id"), "kitchen_stations", ["outlet_id"], unique=False)
    op.create_index(op.f("ix_kitchen_stations_restaurant_id"), "kitchen_stations", ["restaurant_id"], unique=False)

    op.create_table(
        "kots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("restaurant_id", sa.String(length=36), nullable=False),
        sa.Column("outlet_id", sa.String(length=36), nullable=False),
        sa.Column("order_id", sa.String(length=36), nullable=False),
        sa.Column("kot_number", sa.String(length=24), nullable=False),
        sa.Column("idempotency_key", sa.String(length=120), nullable=False),
        sa.Column("channel", sa.String(length=24), nullable=False),
        sa.Column("table_label", sa.String(length=60), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("items_json", sa.JSON(), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("preparing_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ready_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["outlet_id"], ["outlets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key", name="uq_kots_idempotency_key"),
        sa.UniqueConstraint("outlet_id", "kot_number", name="uq_kots_outlet_number"),
    )
    op.create_index(op.f("ix_kots_channel"), "kots", ["channel"], unique=False)
    op.create_index(op.f("ix_kots_created_at"), "kots", ["created_at"], unique=False)
    op.create_index(op.f("ix_kots_kot_number"), "kots", ["kot_number"], unique=False)
    op.create_index(op.f("ix_kots_order_id"), "kots", ["order_id"], unique=False)
    op.create_index(op.f("ix_kots_outlet_id"), "kots", ["outlet_id"], unique=False)
    op.create_index(op.f("ix_kots_restaurant_id"), "kots", ["restaurant_id"], unique=False)
    op.create_index(op.f("ix_kots_status"), "kots", ["status"], unique=False)


def downgrade() -> None:
    op.drop_table("kots")
    op.drop_table("kitchen_stations")
