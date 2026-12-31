from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class OutletSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    code: str
    city: str | None = None
    state: str | None = None
    address: str | None = None
    pincode: str | None = None
    phone: str | None = None


class RestaurantSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    gstin: str | None = None
    currency: str
    phone: str | None = None
    email: str | None = None


class UserResponse(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    phone: str | None = None
    role_id: str
    role_name: str
    role_display_name: str
    permissions: list[str]
    restaurant_id: str
    restaurant_name: str
    outlet_id: str
    outlet_name: str
    outlet_code: str
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserResponse


class UserCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=20)
    password: str = Field(min_length=8, max_length=128)
    role_name: str = Field(min_length=2, max_length=40)


class UserStatusUpdateRequest(BaseModel):
    is_active: bool


class PermissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    module: str
    description: str | None = None


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    display_name: str
    description: str | None = None
    is_system: bool
    permissions: list[PermissionResponse]


class AuditLogResponse(BaseModel):
    id: str
    action: str
    entity_type: str
    entity_id: str | None = None
    actor_user_id: str | None = None
    actor_name: str | None = None
    actor_email: str | None = None
    metadata_json: dict[str, Any] | None = None
    ip_address: str | None = None
    created_at: datetime


class ModuleStatus(BaseModel):
    key: str
    title: str
    phase: str
    status: str
    description: str


class DashboardSummaryResponse(BaseModel):
    restaurant: RestaurantSummary
    outlet: OutletSummary
    metrics: dict[str, int]
    recent_events: list[AuditLogResponse]
    modules: list[ModuleStatus]
