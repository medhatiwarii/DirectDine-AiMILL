from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

OrderChannel = Literal["dine_in", "takeaway", "direct_online"]
OrderStatus = Literal[
    "open",
    "sent_to_kitchen",
    "preparing",
    "ready",
    "served",
    "billed",
    "cancelled",
]


class OrderItemInput(BaseModel):
    menu_item_id: str
    quantity: int = Field(default=1, ge=1, le=50)
    modifier_ids: list[str] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=255)


class OrderCreateRequest(BaseModel):
    channel: Literal["dine_in", "takeaway"] = "dine_in"
    table_id: str | None = None
    customer_name: str | None = Field(default=None, max_length=120)
    customer_phone: str | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=500)
    items: list[OrderItemInput] = Field(default_factory=list)


class OrderStatusUpdateRequest(BaseModel):
    status: OrderStatus


class ModifierSnapshot(BaseModel):
    id: str
    name: str
    price_delta: str


class OrderItemResponse(BaseModel):
    id: str
    menu_item_id: str | None = None
    item_name_snapshot: str
    unit_price_snapshot: Decimal
    gst_rate_snapshot: Decimal
    modifiers: list[ModifierSnapshot]
    modifiers_total: Decimal
    quantity: int
    line_subtotal: Decimal
    line_tax: Decimal
    line_total: Decimal
    station: str
    notes: str | None = None
    status: str
    created_at: datetime


class OrderResponse(BaseModel):
    id: str
    order_number: str
    channel: str
    status: str
    table_id: str | None = None
    table_number: str | None = None
    table_display_name: str | None = None
    created_by_name: str | None = None
    customer_name: str | None = None
    customer_phone: str | None = None
    notes: str | None = None
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    items: list[OrderItemResponse]
    created_at: datetime
    updated_at: datetime
