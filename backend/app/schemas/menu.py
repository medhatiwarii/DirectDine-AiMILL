from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ModifierCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    group_name: str = Field(default="Add-ons", min_length=1, max_length=60)
    price_delta: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"), le=Decimal("9999.00"))
    is_available: bool = True


class ModifierUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    group_name: str | None = Field(default=None, min_length=1, max_length=60)
    price_delta: Decimal | None = Field(default=None, ge=Decimal("0.00"), le=Decimal("9999.00"))
    is_available: bool | None = None


class ModifierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    menu_item_id: str
    name: str
    group_name: str
    price_delta: Decimal
    is_available: bool
    created_at: datetime


class MenuCategoryCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=255)
    display_order: int = Field(default=0, ge=0, le=999)


class MenuCategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=255)
    display_order: int | None = Field(default=None, ge=0, le=999)
    is_active: bool | None = None


class MenuCategoryResponse(BaseModel):
    id: str
    name: str
    description: str | None = None
    display_order: int
    is_active: bool
    item_count: int = 0
    created_at: datetime
    updated_at: datetime


class MenuItemCreateRequest(BaseModel):
    category_id: str
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    price: Decimal = Field(gt=Decimal("0.00"), le=Decimal("99999.99"))
    gst_rate: Decimal = Field(default=Decimal("5.00"), ge=Decimal("0.00"), le=Decimal("28.00"))
    is_veg: bool = True
    is_sold_out: bool = False
    station: str = Field(default="main_kitchen", min_length=2, max_length=40)


class MenuItemUpdateRequest(BaseModel):
    category_id: str | None = None
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    price: Decimal | None = Field(default=None, gt=Decimal("0.00"), le=Decimal("99999.99"))
    gst_rate: Decimal | None = Field(default=None, ge=Decimal("0.00"), le=Decimal("28.00"))
    is_veg: bool | None = None
    is_sold_out: bool | None = None
    station: str | None = Field(default=None, min_length=2, max_length=40)
    change_reason: str | None = Field(default=None, max_length=255)


class SoldOutToggleRequest(BaseModel):
    is_sold_out: bool


class MenuItemVersionResponse(BaseModel):
    id: str
    menu_item_id: str
    version_number: int
    name_snapshot: str
    price_snapshot: Decimal
    gst_rate_snapshot: Decimal
    changed_by_name: str | None = None
    change_reason: str | None = None
    created_at: datetime


class MenuItemResponse(BaseModel):
    id: str
    category_id: str
    category_name: str
    name: str
    description: str | None = None
    price: Decimal
    gst_rate: Decimal
    is_veg: bool
    is_sold_out: bool
    is_active: bool
    station: str
    current_version: int
    modifiers: list[ModifierResponse]
    created_at: datetime
    updated_at: datetime
