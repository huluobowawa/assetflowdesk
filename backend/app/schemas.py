from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AppBaseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AuthUserRead(AppBaseModel):
    username: str
    display_name: str
    role: str
    last_login_at: datetime | None = None


class LoginRequest(AppBaseModel):
    username: str
    password: str


class ChangePasswordRequest(AppBaseModel):
    current_password: str
    new_password: str


class AdminUserCreateRequest(AppBaseModel):
    username: str
    display_name: str
    password: str
    role: str = "admin"
    is_active: bool = True


class AdminUserUpdateRequest(AppBaseModel):
    display_name: str | None = None
    role: str | None = None
    is_active: bool | None = None


class AdminUserRead(AppBaseModel):
    id: int
    username: str
    display_name: str
    role: str
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime | None = None


class LoginResponse(AppBaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: AuthUserRead


class StockRecordCreate(AppBaseModel):
    stock_code: str
    item_name: str
    category: str
    quantity: int = Field(ge=0)
    available_quantity: int | None = Field(default=None, ge=0)
    unit_cost: float = Field(default=0, ge=0)
    supplier: str | None = None
    purchase_date: date | None = None
    fixed_asset_id: str | None = None
    finance_asset_id: str | None = None
    asset_type: str | None = None
    brand: str | None = None
    responsible_department: str | None = None
    asset_status: str | None = None
    description_doc: str | None = None
    device_location: str | None = None
    requester: str | None = None
    purchaser: str | None = None
    total_cost: float | None = Field(default=None, ge=0)
    serial_number: str | None = None
    asset_owner: str | None = None
    reimbursed: bool | None = False
    parent_record: str | None = None
    remarks: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class StockRecordUpdate(AppBaseModel):
    stock_code: str | None = None
    item_name: str | None = None
    category: str | None = None
    quantity: int | None = Field(default=None, ge=0)
    available_quantity: int | None = Field(default=None, ge=0)
    unit_cost: float | None = Field(default=None, ge=0)
    supplier: str | None = None
    purchase_date: date | None = None
    fixed_asset_id: str | None = None
    finance_asset_id: str | None = None
    asset_type: str | None = None
    brand: str | None = None
    responsible_department: str | None = None
    asset_status: str | None = None
    description_doc: str | None = None
    device_location: str | None = None
    requester: str | None = None
    purchaser: str | None = None
    total_cost: float | None = Field(default=None, ge=0)
    serial_number: str | None = None
    asset_owner: str | None = None
    reimbursed: bool | None = None
    parent_record: str | None = None
    remarks: str | None = None
    metadata: dict[str, Any] | None = None


class StockRecordRead(StockRecordCreate):
    id: int
    total_cost: float
    linked_asset_count: int
    created_at: datetime | None = None


class AssetCreate(AppBaseModel):
    asset_id: str
    name: str
    user: str | None = None
    status: str = "在库"
    sn_code: str | None = None
    category: str
    device_code: str | None = None
    receive_date: date | None = None
    location: str | None = None
    remarks: str | None = None
    ip_address: str | None = None
    purchase_code: str | None = None
    brand_model: str | None = None
    configuration_details: str | None = None
    image_url: str | None = None
    system_version: str | None = None
    mobile_account: str | None = None
    mobile_number: str | None = None
    history_note: str | None = None
    parent_record: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    purchase_price: float = Field(default=0, ge=0)
    stock_record_id: int | None = None
    employee_id: int | None = None


class AssetUpdate(AppBaseModel):
    name: str | None = None
    sn_code: str | None = None
    category: str | None = None
    device_code: str | None = None
    receive_date: date | None = None
    location: str | None = None
    remarks: str | None = None
    ip_address: str | None = None
    purchase_code: str | None = None
    brand_model: str | None = None
    configuration_details: str | None = None
    image_url: str | None = None
    system_version: str | None = None
    mobile_account: str | None = None
    mobile_number: str | None = None
    history_note: str | None = None
    parent_record: str | None = None
    metadata: dict[str, Any] | None = None
    purchase_price: float | None = Field(default=None, ge=0)
    stock_record_id: int | None = None
    unlink_stock_record: bool = False


class AssetRead(AppBaseModel):
    asset_id: str
    name: str
    user: str | None = None
    status: str
    sn_code: str | None = None
    category: str
    device_code: str | None = None
    receive_date: date | None = None
    location: str | None = None
    remarks: str | None = None
    ip_address: str | None = None
    purchase_code: str | None = None
    brand_model: str | None = None
    configuration_details: str | None = None
    image_url: str | None = None
    system_version: str | None = None
    mobile_account: str | None = None
    mobile_number: str | None = None
    history_note: str | None = None
    parent_record: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    purchase_price: float = 0
    stock_record_id: int | None = None
    employee_id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ItemLogRead(AppBaseModel):
    id: int
    item_id: str
    action_type: str
    old_user: str | None = None
    new_user: str | None = None
    operator: str
    note: str | None = None
    timestamp: datetime | None = None


class AuditLogRead(AppBaseModel):
    id: int
    entity_type: str
    entity_id: str
    action: str
    operator: str
    note: str | None = None
    changes: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None


class CheckoutRequest(AppBaseModel):
    user: str
    operator: str
    location: str | None = None
    note: str | None = None
    employee_id: int | None = None


class ReturnRequest(AppBaseModel):
    operator: str
    location: str | None = None
    note: str | None = None


class MaintenanceRequest(AppBaseModel):
    operator: str
    note: str | None = None


class ScrapRequest(AppBaseModel):
    operator: str
    note: str | None = None


class EmployeeCreate(AppBaseModel):
    name: str
    department: str | None = None
    status: str = "在职"
    leave_date: date | None = None
    note: str | None = None


class EmployeeRead(EmployeeCreate):
    id: int
    current_asset_count: int
    created_at: datetime | None = None


class OffboardRequest(AppBaseModel):
    operator: str
    leave_date: date | None = None
    note: str | None = None
    status: str = "离职处理中"


class BatchReturnRequest(AppBaseModel):
    operator: str
    asset_ids: list[str] | None = None
    note: str | None = None


class BatchReassignRequest(AppBaseModel):
    operator: str
    new_user: str
    asset_ids: list[str] | None = None
    location: str | None = None
    note: str | None = None
    employee_id: int | None = None


class ImportResult(AppBaseModel):
    imported_assets: int = 0
    updated_assets: int = 0
    imported_stock_records: int = 0
    created_logs: int = 0
    warnings: list[str] = Field(default_factory=list)


class BreakdownItem(AppBaseModel):
    label: str
    count: int


class OffboardingAlert(AppBaseModel):
    employee_id: int
    employee_name: str
    status: str
    asset_count: int
    asset_ids: list[str]


class DashboardSummary(AppBaseModel):
    total_assets: int
    in_stock_assets: int
    in_use_assets: int
    repair_assets: int
    scrapped_assets: int
    total_asset_value: float
    total_stock_value: float
    category_breakdown: list[BreakdownItem]
    status_breakdown: list[BreakdownItem]
    offboarding_alerts: list[OffboardingAlert]
