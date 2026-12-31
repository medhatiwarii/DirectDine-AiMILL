from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TableStatus = Literal["available", "occupied", "reserved", "cleaning"]


class DiningTableCreateRequest(BaseModel):
    table_number: str = Field(min_length=1, max_length=16)
    display_name: str = Field(min_length=2, max_length=60)
    section: str = Field(default="Main Hall", min_length=2, max_length=40)
    capacity: int = Field(default=4, ge=1, le=24)
    position_x: int = Field(default=0, ge=0, le=2000)
    position_y: int = Field(default=0, ge=0, le=2000)
    notes: str | None = Field(default=None, max_length=255)


class DiningTableUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=60)
    section: str | None = Field(default=None, min_length=2, max_length=40)
    capacity: int | None = Field(default=None, ge=1, le=24)
    position_x: int | None = Field(default=None, ge=0, le=2000)
    position_y: int | None = Field(default=None, ge=0, le=2000)
    notes: str | None = Field(default=None, max_length=255)


class TableStatusUpdateRequest(BaseModel):
    status: TableStatus
    notes: str | None = Field(default=None, max_length=255)


class ActiveOrderSummary(BaseModel):
    id: str
    order_number: str
    status: str
    item_count: int
    total_amount: str


class DiningTableResponse(BaseModel):
    id: str
    table_number: str
    display_name: str
    section: str
    capacity: int
    status: TableStatus
    position_x: int
    position_y: int
    current_waiter_id: str | None = None
    current_waiter_name: str | None = None
    opened_at: datetime | None = None
    notes: str | None = None
    is_active: bool
    active_order: ActiveOrderSummary | None = None
    created_at: datetime
    updated_at: datetime
