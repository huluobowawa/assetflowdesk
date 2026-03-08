from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_database_url


DEFAULT_SQLITE_PATH = Path("data/it_assets.db")
DEFAULT_DATABASE_URL = f"sqlite:///./{DEFAULT_SQLITE_PATH.as_posix()}"
DATABASE_URL = get_database_url() or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)

if DATABASE_URL.startswith("sqlite:///./"):
    sqlite_path = Path(DATABASE_URL.removeprefix("sqlite:///./"))
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from . import models  # noqa: F401
    from .auth import ensure_default_admin

    Base.metadata.create_all(bind=engine)
    migrate_db()
    ensure_default_admin()


def migrate_db() -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        if "admin_users" in tables:
            column_names = {column["name"] for column in inspector.get_columns("admin_users")}
            if "token_version" not in column_names:
                connection.execute(text("ALTER TABLE admin_users ADD COLUMN token_version INTEGER DEFAULT 1"))
                connection.execute(text("UPDATE admin_users SET token_version = 1 WHERE token_version IS NULL"))
            if "role" not in column_names:
                connection.execute(text("ALTER TABLE admin_users ADD COLUMN role VARCHAR(20) DEFAULT 'admin'"))
                connection.execute(text("UPDATE admin_users SET role = 'admin' WHERE role IS NULL OR role = ''"))

        if "stock_records" in tables:
            stock_columns = {column["name"] for column in inspector.get_columns("stock_records")}
            stock_migrations = {
                "fixed_asset_id": "VARCHAR(64)",
                "finance_asset_id": "VARCHAR(64)",
                "asset_type": "VARCHAR(120)",
                "brand": "VARCHAR(255)",
                "responsible_department": "VARCHAR(120)",
                "asset_status": "VARCHAR(40)",
                "description_doc": "TEXT",
                "device_location": "VARCHAR(255)",
                "requester": "VARCHAR(120)",
                "purchaser": "VARCHAR(120)",
                "total_cost": "FLOAT",
                "serial_number": "VARCHAR(120)",
                "asset_owner": "VARCHAR(120)",
                "reimbursed": "BOOLEAN",
                "parent_record": "VARCHAR(120)",
            }
            for column_name, column_type in stock_migrations.items():
                if column_name not in stock_columns:
                    connection.execute(text(f"ALTER TABLE stock_records ADD COLUMN {column_name} {column_type}"))

        if "inventory_items" in tables:
            asset_columns = {column["name"] for column in inspector.get_columns("inventory_items")}
            asset_migrations = {
                "device_code": "VARCHAR(120)",
                "receive_date": "DATE",
                "purchase_code": "VARCHAR(64)",
                "brand_model": "VARCHAR(255)",
                "configuration_details": "TEXT",
                "image_url": "TEXT",
                "system_version": "VARCHAR(255)",
                "mobile_account": "VARCHAR(255)",
                "mobile_number": "VARCHAR(120)",
                "history_note": "TEXT",
                "parent_record": "VARCHAR(120)",
            }
            for column_name, column_type in asset_migrations.items():
                if column_name not in asset_columns:
                    connection.execute(text(f"ALTER TABLE inventory_items ADD COLUMN {column_name} {column_type}"))
