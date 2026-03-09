from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class StockRecord(Base):
    __tablename__ = "stock_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    stock_code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    item_name: Mapped[str] = mapped_column(String(255), index=True)
    category: Mapped[str] = mapped_column(String(100), index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    available_quantity: Mapped[int] = mapped_column(Integer, default=0)
    unit_cost: Mapped[float] = mapped_column(Float, default=0)
    supplier: Mapped[str | None] = mapped_column(String(255), nullable=True)
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    fixed_asset_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    finance_asset_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    asset_type: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    brand: Mapped[str | None] = mapped_column(String(255), nullable=True)
    responsible_department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    asset_status: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    description_doc: Mapped[str | None] = mapped_column(Text, nullable=True)
    device_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    requester: Mapped[str | None] = mapped_column(String(120), nullable=True)
    purchaser: Mapped[str | None] = mapped_column(String(120), nullable=True)
    total_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    asset_owner: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reimbursed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    parent_record: Mapped[str | None] = mapped_column(String(120), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    assets: Mapped[list["InventoryItem"]] = relationship(back_populates="stock_record")


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="在职", index=True)
    leave_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    assets: Mapped[list["InventoryItem"]] = relationship(back_populates="employee")


class AdminUser(Base):
    __tablename__ = "admin_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120), default="系统管理员")
    role: Mapped[str] = mapped_column(String(20), default="admin", index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    token_version: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    asset_id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    current_user: Mapped[str | None] = mapped_column("user", String(120), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(40), default="在库", index=True)
    sn_code: Mapped[str | None] = mapped_column(String(120), nullable=True, unique=True)
    category: Mapped[str] = mapped_column(String(100), index=True)
    device_code: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    receive_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(120), nullable=True)
    purchase_code: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    brand_model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    configuration_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    system_version: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mobile_account: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mobile_number: Mapped[str | None] = mapped_column(String(120), nullable=True)
    history_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_record: Mapped[str | None] = mapped_column(String(120), nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column("metadata", JSON, default=dict)
    purchase_price: Mapped[float] = mapped_column(Float, default=0)
    stock_record_id: Mapped[int | None] = mapped_column(ForeignKey("stock_records.id"), nullable=True)
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    stock_record: Mapped[StockRecord | None] = relationship(back_populates="assets")
    employee: Mapped[Employee | None] = relationship(back_populates="assets")
    logs: Mapped[list["ItemLog"]] = relationship(back_populates="item", cascade="all, delete-orphan")


class ItemLog(Base):
    __tablename__ = "item_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("inventory_items.asset_id"), index=True)
    action_type: Mapped[str] = mapped_column(String(40), index=True)
    old_user: Mapped[str | None] = mapped_column(String(120), nullable=True)
    new_user: Mapped[str | None] = mapped_column(String(120), nullable=True)
    operator: Mapped[str] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    item: Mapped[InventoryItem] = relationship(back_populates="logs")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(40), index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(40), index=True)
    operator: Mapped[str] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    changes: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
