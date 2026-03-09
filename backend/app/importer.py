from __future__ import annotations

import io
from datetime import date, datetime
from typing import Any

import pandas as pd
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import schemas
from .enums import AssetStatus, LogActionType
from .models import InventoryItem, StockRecord
from .services import create_asset, create_log, create_stock_record, get_asset_or_404, serialize_asset, serialize_stock


HEADER_ALIASES = {
    "asset_id": ["\u8d44\u4ea7\u7f16\u53f7", "\u56fa\u5b9a\u8d44\u4ea7", "\u56fa\u5b9a\u8d44\u4ea7\u7f16\u53f7", "\u8bbe\u5907\u7f16\u53f7", "\u8bbe\u5907\u7f16\u7801"],
    "device_code": ["\u8bbe\u5907\u7f16\u53f7"],
    "name": ["\u8bbe\u5907\u540d\u79f0", "\u54c1\u724c\u578b\u53f7", "\u8bbe\u5907\u4fe1\u606f", "\u540d\u79f0", "\u8d44\u4ea7\u540d\u79f0"],
    "user": ["\u4f7f\u7528\u4eba", "\u5f53\u524d\u4f7f\u7528\u4eba", "\u9886\u7528\u4eba", "\u8d44\u4ea7\u9886\u7528\u4eba/\u8d1f\u8d23\u4eba"],
    "receive_date": ["\u9886\u7528\u65e5\u671f"],
    "status": ["\u72b6\u6001", "\u8d44\u4ea7\u72b6\u6001"],
    "sn_code": ["\u5e8f\u5217\u53f7", "sn\u7801", "\u5e8f\u5217\u53f7/sn\u7801", "sn", "sn code", "\u8bbe\u5907\u5e8f\u5217\u53f7"],
    "category": ["\u7c7b\u522b", "\u8bbe\u5907\u7c7b\u522b", "\u8d44\u4ea7\u7c7b\u578b"],
    "location": ["\u4f4d\u7f6e", "\u4f7f\u7528-\u5b58\u653e\u5730\u70b9", "\u5730\u70b9", "\u5b58\u653e\u5730\u70b9", "\u8bbe\u5907\u4f4d\u7f6e"],
    "remarks": ["\u5907\u6ce8"],
    "ip_address": ["ip\u5730\u5740", "ip", "\u7f51\u7edc\u4fe1\u606f"],
    "configuration_details": ["\u914d\u7f6e\u4fe1\u606f", "\u8bbe\u5907\u4fe1\u606f"],
    "purchase_code": ["\u91c7\u8d2d\u7f16\u7801", "\u5e93\u5b58\u7f16\u53f7", "\u91c7\u8d2d\u5355\u53f7", "\u91c7\u8d2d\u5355\u7f16\u53f7"],
    "brand_model": ["\u54c1\u724c\u578b\u53f7"],
    "image_url": ["\u56fe\u7247", "\u8d44\u4ea7\u56fe\u7247"],
    "system_version": ["\u7cfb\u7edf\u7248\u672c"],
    "mobile_account": ["\u624b\u673a\u8d26\u6237"],
    "mobile_number": ["\u624b\u673a\u578b\u53f7\u53f7\u7801"],
    "history_note": ["\u65e7-\u4f7f\u7528\u4eba/\u5730\u70b9"],
    "parent_record": ["\u7236\u8bb0\u5f55", "\u7236\u8bb0\u5f55 2"],
    "unit_cost": ["\u5e93\u5b58\u5355\u4ef7", "\u5355\u4ef7", "\u91c7\u8d2d\u5355\u4ef7", "\u91c7\u8d2d\u4ef7\u683c"],
    "quantity": ["\u6570\u91cf", "\u5e93\u5b58\u6570\u91cf"],
    "supplier": ["\u4f9b\u5e94\u5546", "\u8d44\u4ea7\u4f9b\u5e94\u5546"],
    "purchase_date": ["\u91c7\u8d2d\u65e5\u671f", "\u5165\u5e93\u65e5\u671f", "\u5165\u5e93\u65f6\u95f4"],
    "stock_code": ["\u91c7\u8d2d\u7f16\u7801", "\u5e93\u5b58\u7f16\u53f7", "\u91c7\u8d2d\u5355\u53f7", "\u91c7\u8d2d\u5355\u7f16\u53f7"],
    "fixed_asset_id": ["\u56fa\u5b9a\u8d44\u4ea7\u7f16\u53f7"],
    "finance_asset_id": ["\u8d44\u4ea7\u7f16\u53f7\uff08\u8d22\u52a1\uff09"],
    "asset_type": ["\u8d44\u4ea7\u7c7b\u578b"],
    "brand": ["\u54c1\u724c"],
    "responsible_department": ["\u8d44\u4ea7\u7ba1\u7406\u8d23\u4efb\u90e8\u95e8"],
    "asset_status": ["\u8d44\u4ea7\u72b6\u6001"],
    "description_doc": ["\u8d44\u4ea7\u76f8\u5173\u8bf4\u660e\u6587\u6863"],
    "device_location": ["\u8bbe\u5907\u4f4d\u7f6e"],
    "requester": ["\u91c7\u8d2d\u7533\u8bf7\u4eba"],
    "purchaser": ["\u91c7\u8d2d\u4eba\u5458"],
    "total_cost": ["\u603b\u4ef7"],
    "serial_number": ["\u8bbe\u5907\u5e8f\u5217\u53f7"],
    "asset_owner": ["\u8d44\u4ea7\u9886\u7528\u4eba/\u8d1f\u8d23\u4eba"],
    "reimbursed": ["\u662f\u5426\u62a5\u9500"],
}

ASSET_EXPORT_COLUMNS = [
    "\u56fa\u5b9a\u8d44\u4ea7",
    "\u8bbe\u5907\u7f16\u53f7",
    "\u4f7f\u7528\u4eba",
    "\u9886\u7528\u65e5\u671f",
    "\u4f7f\u7528-\u5b58\u653e\u5730\u70b9",
    "\u5907\u6ce8",
    "ip\u5730\u5740",
    "\u914d\u7f6e\u4fe1\u606f",
    "\u72b6\u6001",
    "\u91c7\u8d2d\u5355\u7f16\u53f7",
    "\u54c1\u724c\u578b\u53f7",
    "\u5e8f\u5217\u53f7/sn\u7801",
    "\u56fe\u7247",
    "\u7c7b\u522b",
    "\u7cfb\u7edf\u7248\u672c",
    "\u624b\u673a\u8d26\u6237",
    "\u624b\u673a\u578b\u53f7\u53f7\u7801",
    "\u65e7-\u4f7f\u7528\u4eba/\u5730\u70b9",
    "\u7236\u8bb0\u5f55",
]

STOCK_EXPORT_COLUMNS = [
    "\u91c7\u8d2d\u5355\u7f16\u53f7",
    "\u56fa\u5b9a\u8d44\u4ea7\u7f16\u53f7",
    "\u8d44\u4ea7\u7f16\u53f7\uff08\u8d22\u52a1\uff09",
    "\u8d44\u4ea7\u7c7b\u578b",
    "\u8d44\u4ea7\u56fe\u7247",
    "\u54c1\u724c",
    "\u8d44\u4ea7\u7ba1\u7406\u8d23\u4efb\u90e8\u95e8",
    "\u8d44\u4ea7\u72b6\u6001",
    "\u8d44\u4ea7\u76f8\u5173\u8bf4\u660e\u6587\u6863",
    "\u8d44\u4ea7\u4f9b\u5e94\u5546",
    "\u5355\u4ef7",
    "\u8bbe\u5907\u4f4d\u7f6e",
    "\u91c7\u8d2d\u7533\u8bf7\u4eba",
    "\u5165\u5e93\u65f6\u95f4",
    "\u8d44\u4ea7\u540d\u79f0",
    "\u91c7\u8d2d\u4eba\u5458",
    "\u6570\u91cf",
    "\u603b\u4ef7",
    "\u5907\u6ce8",
    "\u8bbe\u5907\u5e8f\u5217\u53f7",
    "\u8d44\u4ea7\u9886\u7528\u4eba/\u8d1f\u8d23\u4eba",
    "\u662f\u5426\u62a5\u9500",
    "\u7236\u8bb0\u5f55 2",
]

SHEET_NAME_HINTS = {
    "asset": ["\u56fa\u5b9a\u8d44\u4ea7", "asset"],
    "stock": ["\u91c7\u8d2d\u8d44\u4ea7\u6e05\u5355", "\u91c7\u8d2d", "stock", "purchase"],
}


def normalize(value: Any) -> str:
    return str(value).strip().lower().replace(" ", "")


def map_headers(columns: list[str]) -> dict[str, str]:
    mapped: dict[str, str] = {}
    normalized_columns = {column: normalize(column) for column in columns}
    for target, aliases in HEADER_ALIASES.items():
        normalized_aliases = [normalize(alias) for alias in aliases]
        for column, normalized_column in normalized_columns.items():
            if normalized_column == normalize(target) or normalized_column in normalized_aliases:
                mapped[target] = column
                break
    return mapped


def read_cell(row: pd.Series, column: str | None, default: Any = None) -> Any:
    if not column:
        return default
    value = row.get(column, default)
    if pd.isna(value):
        return default
    return value


def clean_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def parse_optional_date(value: Any) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value in ("", "NaT"):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return pd.to_datetime(value).date()
    except Exception:
        return None


def parse_number(value: Any, *, default: float = 0.0) -> float:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "").replace("\u00a5", "").replace("\uffe5", "")
    if not text:
        return default
    try:
        return float(text)
    except ValueError:
        return default


def parse_int(value: Any, *, default: int = 0) -> int:
    return int(parse_number(value, default=float(default)))


def parse_bool(value: Any) -> bool | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "\u662f", "\u5df2\u62a5\u9500"}:
        return True
    if text in {"0", "false", "no", "n", "\u5426", "\u672a\u62a5\u9500"}:
        return False
    return None


def build_extra_metadata(row: pd.Series, frame_columns: list[Any], used_columns: set[str]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    for column in frame_columns:
        column_name = str(column).strip()
        if not column_name or column_name in used_columns:
            continue
        value = row.get(column)
        if pd.isna(value):
            continue
        if isinstance(value, (datetime, date)):
            metadata[column_name] = value.isoformat()
        elif isinstance(value, (int, float, str, bool)):
            metadata[column_name] = value
        else:
            metadata[column_name] = str(value)
    return metadata


def extract_asset_history_note(row: pd.Series, frame_columns: list[Any], mapped_value: str | None) -> str | None:
    if mapped_value:
        return mapped_value

    old_user = None
    old_location = None
    for column in frame_columns:
        column_name = str(column).strip()
        value = clean_text(row.get(column))
        if not value:
            continue
        if "\u65e7" in column_name and "\u4f7f\u7528\u4eba" in column_name:
            old_user = value
        elif "\u65e7" in column_name and ("\u5730\u70b9" in column_name or "\u4f4d\u7f6e" in column_name):
            old_location = value

    note_parts = []
    if old_user:
        note_parts.append(f"\u5386\u53f2\u4f7f\u7528\u4eba: {old_user}")
    if old_location:
        note_parts.append(f"\u5386\u53f2\u5730\u70b9: {old_location}")
    return "; ".join(note_parts) if note_parts else None


def detect_sheet_type(frame: pd.DataFrame) -> str:
    columns = [str(column).strip() for column in frame.columns]
    header_map = map_headers(columns)
    if "stock_code" in header_map and "quantity" in header_map:
        return "stock"
    if "asset_id" in header_map and ("sn_code" in header_map or "device_code" in header_map):
        return "asset"
    return "unknown"


def sheet_name_score(sheet_name: str, expected_type: str) -> int:
    normalized_name = normalize(sheet_name)
    score = 0
    for keyword in SHEET_NAME_HINTS[expected_type]:
        normalized_keyword = normalize(keyword)
        if normalized_name == normalized_keyword:
            return 3
        if normalized_keyword in normalized_name:
            score = max(score, 2)
    return score


def iter_relevant_sheets(data: bytes, expected_type: str) -> list[tuple[str, pd.DataFrame]]:
    workbook = pd.ExcelFile(io.BytesIO(data))
    matching_sheets: list[tuple[str, pd.DataFrame, int]] = []
    for sheet_name in workbook.sheet_names:
        frame = workbook.parse(sheet_name)
        if frame.empty:
            continue
        if detect_sheet_type(frame) != expected_type:
            continue
        matching_sheets.append((sheet_name, frame, sheet_name_score(sheet_name, expected_type)))

    if not matching_sheets:
        return []

    preferred_sheets = [(sheet_name, frame) for sheet_name, frame, score in matching_sheets if score > 0]
    if preferred_sheets:
        return preferred_sheets
    return [(sheet_name, frame) for sheet_name, frame, _ in matching_sheets]


def import_assets_frame(frame: pd.DataFrame, db: Session, operator: str, result: schemas.ImportResult, sheet_name: str) -> None:
    columns = [str(column).strip() for column in frame.columns]
    header_map = map_headers(columns)
    for _, row in frame.iterrows():
        asset_id = clean_text(read_cell(row, header_map.get("asset_id")))
        brand_model = clean_text(read_cell(row, header_map.get("brand_model")))
        device_code = clean_text(read_cell(row, header_map.get("device_code")))
        if not asset_id:
            continue

        used_columns = {column for column in header_map.values() if column}
        metadata = build_extra_metadata(row, list(frame.columns), used_columns)
        purchase_code = clean_text(read_cell(row, header_map.get("purchase_code")))
        stock_record = None
        if purchase_code:
            stock_record = db.scalar(select(StockRecord).where(StockRecord.stock_code == purchase_code))

        history_note = extract_asset_history_note(
            row,
            list(frame.columns),
            clean_text(read_cell(row, header_map.get("history_note"))),
        )

        asset_payload = schemas.AssetCreate(
            asset_id=asset_id,
            name=brand_model or clean_text(read_cell(row, header_map.get("name"))) or device_code or asset_id,
            user=clean_text(read_cell(row, header_map.get("user"))),
            status=clean_text(read_cell(row, header_map.get("status"))) or AssetStatus.IN_STOCK.value,
            sn_code=clean_text(read_cell(row, header_map.get("sn_code"))),
            category=clean_text(read_cell(row, header_map.get("category"))) or "\u672a\u5206\u7c7b",
            device_code=device_code,
            receive_date=parse_optional_date(read_cell(row, header_map.get("receive_date"))),
            location=clean_text(read_cell(row, header_map.get("location"))),
            remarks=clean_text(read_cell(row, header_map.get("remarks"))),
            ip_address=clean_text(read_cell(row, header_map.get("ip_address"))),
            purchase_code=purchase_code,
            brand_model=brand_model,
            configuration_details=clean_text(read_cell(row, header_map.get("configuration_details"))),
            image_url=clean_text(read_cell(row, header_map.get("image_url"))),
            system_version=clean_text(read_cell(row, header_map.get("system_version"))),
            mobile_account=clean_text(read_cell(row, header_map.get("mobile_account"))),
            mobile_number=clean_text(read_cell(row, header_map.get("mobile_number"))),
            history_note=history_note,
            parent_record=clean_text(read_cell(row, header_map.get("parent_record"))),
            metadata=metadata,
            purchase_price=stock_record.unit_cost if stock_record and stock_record.unit_cost else 0,
            stock_record_id=stock_record.id if stock_record else None,
        )

        try:
            existing = db.get(InventoryItem, asset_id)
            if existing is None:
                create_asset(db, asset_payload, operator=operator)
                result.imported_assets += 1
            else:
                previous_user = existing.current_user
                for field, value in asset_payload.model_dump().items():
                    if field == "metadata":
                        existing.details = value or {}
                    elif field == "user":
                        existing.current_user = value
                    elif field == "employee_id":
                        continue
                    else:
                        setattr(existing, field, value)
                create_log(
                    db,
                    item_id=existing.asset_id,
                    action_type=LogActionType.IMPORT,
                    operator=operator,
                    old_user=previous_user,
                    new_user=existing.current_user,
                    note=f"\u4ece\u5de5\u4f5c\u8868 {sheet_name} \u66f4\u65b0\u56fa\u5b9a\u8d44\u4ea7\u4fe1\u606f",
                )
                db.commit()
                result.updated_assets += 1

            if history_note:
                imported_asset = get_asset_or_404(db, asset_id)
                create_log(
                    db,
                    item_id=imported_asset.asset_id,
                    action_type=LogActionType.IMPORT,
                    operator=operator,
                    old_user=None,
                    new_user=asset_payload.user,
                    note=history_note,
                )
                db.commit()
                result.created_logs += 1
        except HTTPException as exc:
            db.rollback()
            result.warnings.append(f"{sheet_name}: \u8d44\u4ea7 {asset_id} \u5bfc\u5165\u5931\u8d25 - {exc.detail}")


def import_stock_frame(frame: pd.DataFrame, db: Session, result: schemas.ImportResult, sheet_name: str) -> None:
    columns = [str(column).strip() for column in frame.columns]
    header_map = map_headers(columns)
    for _, row in frame.iterrows():
        stock_code = clean_text(read_cell(row, header_map.get("stock_code")))
        item_name = clean_text(read_cell(row, header_map.get("name")))
        quantity = parse_int(read_cell(row, header_map.get("quantity")), default=0)
        if not stock_code or not item_name or quantity <= 0:
            continue

        existing = db.scalar(select(StockRecord).where(StockRecord.stock_code == stock_code))
        if existing is not None:
            result.warnings.append(f"{sheet_name}: \u91c7\u8d2d\u5355\u7f16\u53f7 {stock_code} \u5df2\u5b58\u5728\uff0c\u5df2\u8df3\u8fc7")
            continue

        used_columns = {column for column in header_map.values() if column}
        metadata = build_extra_metadata(row, list(frame.columns), used_columns)
        payload = schemas.StockRecordCreate(
            stock_code=stock_code,
            item_name=item_name,
            category=clean_text(read_cell(row, header_map.get("category"))) or clean_text(read_cell(row, header_map.get("asset_type"))) or "\u672a\u5206\u7c7b",
            quantity=quantity,
            available_quantity=quantity,
            unit_cost=parse_number(read_cell(row, header_map.get("unit_cost")), default=0),
            supplier=clean_text(read_cell(row, header_map.get("supplier"))),
            purchase_date=parse_optional_date(read_cell(row, header_map.get("purchase_date"))),
            fixed_asset_id=clean_text(read_cell(row, header_map.get("fixed_asset_id"))),
            finance_asset_id=clean_text(read_cell(row, header_map.get("finance_asset_id"))),
            asset_type=clean_text(read_cell(row, header_map.get("asset_type"))),
            brand=clean_text(read_cell(row, header_map.get("brand"))),
            responsible_department=clean_text(read_cell(row, header_map.get("responsible_department"))),
            asset_status=clean_text(read_cell(row, header_map.get("asset_status"))),
            description_doc=clean_text(read_cell(row, header_map.get("description_doc"))),
            device_location=clean_text(read_cell(row, header_map.get("device_location"))),
            requester=clean_text(read_cell(row, header_map.get("requester"))),
            purchaser=clean_text(read_cell(row, header_map.get("purchaser"))),
            total_cost=parse_number(read_cell(row, header_map.get("total_cost")), default=0),
            serial_number=clean_text(read_cell(row, header_map.get("serial_number"))),
            asset_owner=clean_text(read_cell(row, header_map.get("asset_owner"))),
            reimbursed=parse_bool(read_cell(row, header_map.get("reimbursed"))),
            parent_record=clean_text(read_cell(row, header_map.get("parent_record"))),
            remarks=clean_text(read_cell(row, header_map.get("remarks"))),
            metadata=metadata,
        )
        create_stock_record(db, payload)
        result.imported_stock_records += 1


def import_assets_excel(data: bytes, db: Session, operator: str = "\u7cfb\u7edf\u5bfc\u5165") -> schemas.ImportResult:
    result = schemas.ImportResult()
    for sheet_name, frame in iter_relevant_sheets(data, "asset"):
        import_assets_frame(frame, db, operator, result, sheet_name)
    if result.imported_assets == 0 and result.updated_assets == 0 and not result.warnings:
        result.warnings.append("\u672a\u627e\u5230\u53ef\u5bfc\u5165\u7684\u56fa\u5b9a\u8d44\u4ea7\u5de5\u4f5c\u8868")
    return result


def import_stock_excel(data: bytes, db: Session, operator: str = "\u7cfb\u7edf\u5bfc\u5165") -> schemas.ImportResult:
    result = schemas.ImportResult()
    for sheet_name, frame in iter_relevant_sheets(data, "stock"):
        import_stock_frame(frame, db, result, sheet_name)
    if result.imported_stock_records == 0 and not result.warnings:
        result.warnings.append("\u672a\u627e\u5230\u53ef\u5bfc\u5165\u7684\u91c7\u8d2d\u5de5\u4f5c\u8868")
    return result


def import_excel(data: bytes, db: Session, operator: str = "\u7cfb\u7edf\u5bfc\u5165") -> schemas.ImportResult:
    workbook = pd.ExcelFile(io.BytesIO(data))
    result = schemas.ImportResult()
    for sheet_name in workbook.sheet_names:
        frame = workbook.parse(sheet_name)
        if frame.empty:
            continue
        sheet_type = detect_sheet_type(frame)
        if sheet_type == "asset":
            import_assets_frame(frame, db, operator, result, sheet_name)
        elif sheet_type == "stock":
            import_stock_frame(frame, db, result, sheet_name)
        else:
            result.warnings.append(f"{sheet_name}: \u672a\u8bc6\u522b\u4e3a\u56fa\u5b9a\u8d44\u4ea7\u6216\u91c7\u8d2d\u8d44\u4ea7\u5de5\u4f5c\u8868\uff0c\u5df2\u8df3\u8fc7")
    return result


def export_assets_excel(db: Session) -> bytes:
    rows = [serialize_asset(asset) for asset in db.scalars(select(InventoryItem).order_by(InventoryItem.asset_id)).all()]
    export_rows = []
    for row in rows:
        export_rows.append(
            {
                "\u56fa\u5b9a\u8d44\u4ea7": row["asset_id"],
                "\u8bbe\u5907\u7f16\u53f7": row.get("device_code"),
                "\u4f7f\u7528\u4eba": row.get("user"),
                "\u9886\u7528\u65e5\u671f": row.get("receive_date"),
                "\u4f7f\u7528-\u5b58\u653e\u5730\u70b9": row.get("location"),
                "\u5907\u6ce8": row.get("remarks"),
                "ip\u5730\u5740": row.get("ip_address"),
                "\u914d\u7f6e\u4fe1\u606f": row.get("configuration_details"),
                "\u72b6\u6001": row.get("status"),
                "\u91c7\u8d2d\u5355\u7f16\u53f7": row.get("purchase_code"),
                "\u54c1\u724c\u578b\u53f7": row.get("brand_model") or row.get("name"),
                "\u5e8f\u5217\u53f7/sn\u7801": row.get("sn_code"),
                "\u56fe\u7247": row.get("image_url"),
                "\u7c7b\u522b": row.get("category"),
                "\u7cfb\u7edf\u7248\u672c": row.get("system_version"),
                "\u624b\u673a\u8d26\u6237": row.get("mobile_account"),
                "\u624b\u673a\u578b\u53f7\u53f7\u7801": row.get("mobile_number"),
                "\u65e7-\u4f7f\u7528\u4eba/\u5730\u70b9": row.get("history_note"),
                "\u7236\u8bb0\u5f55": row.get("parent_record"),
            }
        )
    return build_excel_bytes(export_rows, "\u56fa\u5b9a\u8d44\u4ea7", ASSET_EXPORT_COLUMNS)


def export_stock_excel(db: Session) -> bytes:
    rows = [serialize_stock(stock) for stock in db.scalars(select(StockRecord).order_by(StockRecord.stock_code)).all()]
    export_rows = []
    for row in rows:
        export_rows.append(
            {
                "\u91c7\u8d2d\u5355\u7f16\u53f7": row.get("stock_code"),
                "\u56fa\u5b9a\u8d44\u4ea7\u7f16\u53f7": row.get("fixed_asset_id"),
                "\u8d44\u4ea7\u7f16\u53f7\uff08\u8d22\u52a1\uff09": row.get("finance_asset_id"),
                "\u8d44\u4ea7\u7c7b\u578b": row.get("asset_type") or row.get("category"),
                "\u8d44\u4ea7\u56fe\u7247": row.get("metadata", {}).get("\u8d44\u4ea7\u56fe\u7247"),
                "\u54c1\u724c": row.get("brand"),
                "\u8d44\u4ea7\u7ba1\u7406\u8d23\u4efb\u90e8\u95e8": row.get("responsible_department"),
                "\u8d44\u4ea7\u72b6\u6001": row.get("asset_status"),
                "\u8d44\u4ea7\u76f8\u5173\u8bf4\u660e\u6587\u6863": row.get("description_doc"),
                "\u8d44\u4ea7\u4f9b\u5e94\u5546": row.get("supplier"),
                "\u5355\u4ef7": row.get("unit_cost"),
                "\u8bbe\u5907\u4f4d\u7f6e": row.get("device_location"),
                "\u91c7\u8d2d\u7533\u8bf7\u4eba": row.get("requester"),
                "\u5165\u5e93\u65f6\u95f4": row.get("purchase_date"),
                "\u8d44\u4ea7\u540d\u79f0": row.get("item_name"),
                "\u91c7\u8d2d\u4eba\u5458": row.get("purchaser"),
                "\u6570\u91cf": row.get("quantity"),
                "\u603b\u4ef7": row.get("total_cost"),
                "\u5907\u6ce8": row.get("remarks"),
                "\u8bbe\u5907\u5e8f\u5217\u53f7": row.get("serial_number"),
                "\u8d44\u4ea7\u9886\u7528\u4eba/\u8d1f\u8d23\u4eba": row.get("asset_owner"),
                "\u662f\u5426\u62a5\u9500": row.get("reimbursed"),
                "\u7236\u8bb0\u5f55 2": row.get("parent_record"),
            }
        )
    return build_excel_bytes(export_rows, "\u91c7\u8d2d\u8d44\u4ea7\u6e05\u5355", STOCK_EXPORT_COLUMNS)


def build_excel_bytes(rows: list[dict[str, Any]], sheet_name: str, columns: list[str]) -> bytes:
    frame = pd.DataFrame(rows)
    if frame.empty:
        frame = pd.DataFrame(columns=columns)
    else:
        frame = frame.reindex(columns=columns)

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name=sheet_name)
    buffer.seek(0)
    return buffer.getvalue()
