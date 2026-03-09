from __future__ import annotations

from datetime import date, datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .enums import AssetStatus, EmployeeStatus, LogActionType
from .models import AuditLog, Employee, InventoryItem, ItemLog, StockRecord
from . import schemas


def timestamp_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def append_remark(existing: str | None, entry: str) -> str:
    return f"{existing}\n{entry}" if existing else entry


def create_log(
    db: Session,
    *,
    item_id: str,
    action_type: LogActionType,
    operator: str,
    old_user: str | None = None,
    new_user: str | None = None,
    note: str | None = None,
) -> ItemLog:
    log = ItemLog(
        item_id=item_id,
        action_type=action_type.value,
        operator=operator,
        old_user=old_user,
        new_user=new_user,
        note=note,
    )
    db.add(log)
    db.flush()
    return log


def serialize_audit_value(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): serialize_audit_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [serialize_audit_value(item) for item in value]
    return value


def create_audit_log(
    db: Session,
    *,
    entity_type: str,
    entity_id: str,
    action: str,
    operator: str,
    note: str | None,
    changes: dict[str, Any],
) -> AuditLog:
    log = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        operator=operator,
        note=note,
        changes=serialize_audit_value(changes),
    )
    db.add(log)
    db.flush()
    return log


def get_asset_or_404(db: Session, asset_id: str) -> InventoryItem:
    asset = db.get(InventoryItem, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail=f"资产 {asset_id} 不存在")
    return asset


def get_stock_or_404(db: Session, stock_record_id: int) -> StockRecord:
    stock = db.get(StockRecord, stock_record_id)
    if stock is None:
        raise HTTPException(status_code=404, detail=f"采购记录 {stock_record_id} 不存在")
    return stock


def get_employee_or_404(db: Session, employee_id: int) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail=f"人员 {employee_id} 不存在")
    return employee


def ensure_employee(db: Session, name: str, employee_id: int | None = None) -> Employee | None:
    if not name:
        return None

    if employee_id is not None:
        employee = get_employee_or_404(db, employee_id)
        if employee.name != name:
            employee.name = name
        return employee

    employee = db.scalar(select(Employee).where(Employee.name == name))
    if employee:
        return employee

    employee = Employee(name=name, status=EmployeeStatus.ACTIVE.value)
    db.add(employee)
    db.flush()
    return employee


def serialize_asset(asset: InventoryItem) -> dict[str, Any]:
    return {
        "asset_id": asset.asset_id,
        "name": asset.name,
        "user": asset.current_user,
        "status": asset.status,
        "sn_code": asset.sn_code,
        "category": asset.category,
        "device_code": asset.device_code,
        "receive_date": asset.receive_date,
        "location": asset.location,
        "remarks": asset.remarks,
        "ip_address": asset.ip_address,
        "purchase_code": asset.purchase_code,
        "brand_model": asset.brand_model,
        "configuration_details": asset.configuration_details,
        "image_url": asset.image_url,
        "system_version": asset.system_version,
        "mobile_account": asset.mobile_account,
        "mobile_number": asset.mobile_number,
        "history_note": asset.history_note,
        "parent_record": asset.parent_record,
        "metadata": asset.details or {},
        "purchase_price": asset.purchase_price or 0,
        "stock_record_id": asset.stock_record_id,
        "employee_id": asset.employee_id,
        "created_at": asset.created_at,
        "updated_at": asset.updated_at,
    }


def serialize_log(log: ItemLog) -> dict[str, Any]:
    return {
        "id": log.id,
        "item_id": log.item_id,
        "action_type": log.action_type,
        "old_user": log.old_user,
        "new_user": log.new_user,
        "operator": log.operator,
        "note": log.note,
        "timestamp": log.timestamp,
    }


def serialize_audit_log(log: AuditLog) -> dict[str, Any]:
    return {
        "id": log.id,
        "entity_type": log.entity_type,
        "entity_id": log.entity_id,
        "action": log.action,
        "operator": log.operator,
        "note": log.note,
        "changes": log.changes or {},
        "created_at": log.created_at,
    }


def serialize_stock(stock: StockRecord) -> dict[str, Any]:
    return {
        "id": stock.id,
        "stock_code": stock.stock_code,
        "item_name": stock.item_name,
        "category": stock.category,
        "quantity": stock.quantity,
        "available_quantity": stock.available_quantity,
        "unit_cost": stock.unit_cost,
        "supplier": stock.supplier,
        "purchase_date": stock.purchase_date,
        "fixed_asset_id": stock.fixed_asset_id,
        "finance_asset_id": stock.finance_asset_id,
        "asset_type": stock.asset_type,
        "brand": stock.brand,
        "responsible_department": stock.responsible_department,
        "asset_status": stock.asset_status,
        "description_doc": stock.description_doc,
        "device_location": stock.device_location,
        "requester": stock.requester,
        "purchaser": stock.purchaser,
        "serial_number": stock.serial_number,
        "asset_owner": stock.asset_owner,
        "reimbursed": stock.reimbursed,
        "parent_record": stock.parent_record,
        "remarks": stock.remarks,
        "metadata": stock.details or {},
        "total_cost": stock.total_cost if stock.total_cost is not None else (stock.unit_cost or 0) * (stock.quantity or 0),
        "linked_asset_count": len(stock.assets),
        "created_at": stock.created_at,
    }


def assigned_asset_count(stock: StockRecord) -> int:
    return max((stock.quantity or 0) - (stock.available_quantity or 0), len(stock.assets))


def snapshot_stock(stock: StockRecord) -> dict[str, Any]:
    return {
        "stock_code": stock.stock_code,
        "item_name": stock.item_name,
        "category": stock.category,
        "quantity": stock.quantity,
        "available_quantity": stock.available_quantity,
        "unit_cost": stock.unit_cost,
        "supplier": stock.supplier,
        "purchase_date": stock.purchase_date,
        "fixed_asset_id": stock.fixed_asset_id,
        "finance_asset_id": stock.finance_asset_id,
        "asset_type": stock.asset_type,
        "brand": stock.brand,
        "responsible_department": stock.responsible_department,
        "asset_status": stock.asset_status,
        "description_doc": stock.description_doc,
        "device_location": stock.device_location,
        "requester": stock.requester,
        "purchaser": stock.purchaser,
        "total_cost": stock.total_cost,
        "serial_number": stock.serial_number,
        "asset_owner": stock.asset_owner,
        "reimbursed": stock.reimbursed,
        "parent_record": stock.parent_record,
        "remarks": stock.remarks,
        "metadata": stock.details or {},
    }


def snapshot_asset(asset: InventoryItem) -> dict[str, Any]:
    return {
        "name": asset.name,
        "sn_code": asset.sn_code,
        "category": asset.category,
        "device_code": asset.device_code,
        "receive_date": asset.receive_date,
        "location": asset.location,
        "remarks": asset.remarks,
        "ip_address": asset.ip_address,
        "purchase_code": asset.purchase_code,
        "brand_model": asset.brand_model,
        "configuration_details": asset.configuration_details,
        "image_url": asset.image_url,
        "system_version": asset.system_version,
        "mobile_account": asset.mobile_account,
        "mobile_number": asset.mobile_number,
        "history_note": asset.history_note,
        "parent_record": asset.parent_record,
        "metadata": asset.details or {},
        "purchase_price": asset.purchase_price,
        "stock_record_id": asset.stock_record_id,
    }


def diff_snapshots(before: dict[str, Any], after: dict[str, Any]) -> dict[str, dict[str, Any]]:
    changes: dict[str, dict[str, Any]] = {}
    for field in sorted(set(before) | set(after)):
        old_value = serialize_audit_value(before.get(field))
        new_value = serialize_audit_value(after.get(field))
        if old_value != new_value:
            changes[field] = {"old": old_value, "new": new_value}
    return changes


def serialize_employee(db: Session, employee: Employee) -> dict[str, Any]:
    asset_count = db.scalar(
        select(func.count(InventoryItem.asset_id)).where(
            (InventoryItem.employee_id == employee.id) | (InventoryItem.current_user == employee.name),
            InventoryItem.status != AssetStatus.SCRAPPED.value,
        )
    )
    return {
        "id": employee.id,
        "name": employee.name,
        "department": employee.department,
        "status": employee.status,
        "leave_date": employee.leave_date,
        "note": employee.note,
        "current_asset_count": asset_count or 0,
        "created_at": employee.created_at,
    }


def create_stock_record(db: Session, payload: schemas.StockRecordCreate) -> StockRecord:
    existing = db.scalar(select(StockRecord).where(StockRecord.stock_code == payload.stock_code))
    if existing:
        raise HTTPException(status_code=400, detail=f"采购编码 {payload.stock_code} 已存在")

    available_quantity = payload.available_quantity
    if available_quantity is None:
        available_quantity = payload.quantity

    reimbursed = False if payload.reimbursed is None else payload.reimbursed

    stock = StockRecord(
        stock_code=payload.stock_code,
        item_name=payload.item_name,
        category=payload.category,
        quantity=payload.quantity,
        available_quantity=available_quantity,
        unit_cost=payload.unit_cost,
        supplier=payload.supplier,
        purchase_date=payload.purchase_date,
        fixed_asset_id=payload.fixed_asset_id,
        finance_asset_id=payload.finance_asset_id,
        asset_type=payload.asset_type,
        brand=payload.brand,
        responsible_department=payload.responsible_department,
        asset_status=payload.asset_status,
        description_doc=payload.description_doc,
        device_location=payload.device_location,
        requester=payload.requester,
        purchaser=payload.purchaser,
        total_cost=payload.total_cost,
        serial_number=payload.serial_number,
        asset_owner=payload.asset_owner,
        reimbursed=reimbursed,
        parent_record=payload.parent_record,
        remarks=payload.remarks,
        details=payload.metadata,
    )
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock


def update_stock_record(
    db: Session,
    stock_record_id: int,
    payload: schemas.StockRecordUpdate,
    *,
    operator: str = "系统",
) -> StockRecord:
    stock = get_stock_or_404(db, stock_record_id)
    before = snapshot_stock(stock)
    data = payload.model_dump(exclude_unset=True)
    old_stock_code = stock.stock_code
    allocated_assets = assigned_asset_count(stock)

    new_stock_code = data.get("stock_code", stock.stock_code)
    if new_stock_code != stock.stock_code:
        existing = db.scalar(select(StockRecord).where(StockRecord.stock_code == new_stock_code))
        if existing is not None and existing.id != stock.id:
            raise HTTPException(status_code=400, detail=f"采购编码 {new_stock_code} 已存在")

    new_quantity = data.get("quantity", stock.quantity)
    if new_quantity is None:
        new_quantity = stock.quantity
    if new_quantity < allocated_assets:
        raise HTTPException(status_code=400, detail="数量不能小于已关联资产数量")

    if "available_quantity" in data and data["available_quantity"] is not None:
        new_available_quantity = data["available_quantity"]
    elif "quantity" in data:
        new_available_quantity = new_quantity - allocated_assets
    else:
        new_available_quantity = stock.available_quantity

    if new_available_quantity is None:
        new_available_quantity = new_quantity - allocated_assets
    if new_available_quantity < 0 or new_available_quantity > new_quantity:
        raise HTTPException(status_code=400, detail="可用数量必须在 0 到数量之间")
    if new_quantity - new_available_quantity < allocated_assets:
        raise HTTPException(status_code=400, detail="不能减少已分配给资产的库存数量")

    stock.stock_code = new_stock_code
    stock.item_name = data.get("item_name", stock.item_name)
    stock.category = data.get("category", stock.category)
    stock.quantity = new_quantity
    stock.available_quantity = new_available_quantity
    stock.unit_cost = data.get("unit_cost", stock.unit_cost)
    stock.supplier = data.get("supplier", stock.supplier)
    stock.purchase_date = data.get("purchase_date", stock.purchase_date)
    stock.fixed_asset_id = data.get("fixed_asset_id", stock.fixed_asset_id)
    stock.finance_asset_id = data.get("finance_asset_id", stock.finance_asset_id)
    stock.asset_type = data.get("asset_type", stock.asset_type)
    stock.brand = data.get("brand", stock.brand)
    stock.responsible_department = data.get("responsible_department", stock.responsible_department)
    stock.asset_status = data.get("asset_status", stock.asset_status)
    stock.description_doc = data.get("description_doc", stock.description_doc)
    stock.device_location = data.get("device_location", stock.device_location)
    stock.requester = data.get("requester", stock.requester)
    stock.purchaser = data.get("purchaser", stock.purchaser)
    stock.serial_number = data.get("serial_number", stock.serial_number)
    stock.asset_owner = data.get("asset_owner", stock.asset_owner)
    stock.parent_record = data.get("parent_record", stock.parent_record)
    stock.remarks = data.get("remarks", stock.remarks)

    if "reimbursed" in data:
        stock.reimbursed = bool(data["reimbursed"])
    if "metadata" in data and data["metadata"] is not None:
        stock.details = data["metadata"]
    if "total_cost" in data:
        stock.total_cost = data["total_cost"]
    elif "quantity" in data or "unit_cost" in data:
        stock.total_cost = (stock.unit_cost or 0) * (stock.quantity or 0)

    if stock.stock_code != old_stock_code:
        linked_assets = db.scalars(select(InventoryItem).where(InventoryItem.stock_record_id == stock.id)).all()
        for asset in linked_assets:
            asset.purchase_code = stock.stock_code

    create_audit_log(
        db,
        entity_type="stock_record",
        entity_id=str(stock.id),
        action="update",
        operator=operator,
        note="更新采购记录",
        changes=diff_snapshots(before, snapshot_stock(stock)),
    )

    db.commit()
    db.refresh(stock)
    return stock


def create_asset(db: Session, payload: schemas.AssetCreate, operator: str = "系统") -> InventoryItem:
    if db.get(InventoryItem, payload.asset_id):
        raise HTTPException(status_code=400, detail=f"资产编号 {payload.asset_id} 已存在")

    if payload.sn_code:
        sn_exists = db.scalar(select(InventoryItem).where(InventoryItem.sn_code == payload.sn_code))
        if sn_exists:
            raise HTTPException(status_code=400, detail=f"SN 码 {payload.sn_code} 已存在")

    stock_record = None
    if payload.stock_record_id is not None:
        stock_record = get_stock_or_404(db, payload.stock_record_id)
        if stock_record.available_quantity <= 0:
            raise HTTPException(status_code=400, detail=f"采购记录 {stock_record.stock_code} 无可分配库存")

    employee = ensure_employee(db, payload.user or "", payload.employee_id)
    asset = InventoryItem(
        asset_id=payload.asset_id,
        name=payload.name,
        current_user=payload.user,
        status=payload.status,
        sn_code=payload.sn_code,
        category=payload.category,
        device_code=payload.device_code,
        receive_date=payload.receive_date,
        location=payload.location,
        remarks=payload.remarks,
        ip_address=payload.ip_address,
        purchase_code=payload.purchase_code,
        brand_model=payload.brand_model,
        configuration_details=payload.configuration_details,
        image_url=payload.image_url,
        system_version=payload.system_version,
        mobile_account=payload.mobile_account,
        mobile_number=payload.mobile_number,
        history_note=payload.history_note,
        parent_record=payload.parent_record,
        details=payload.metadata,
        purchase_price=payload.purchase_price,
        stock_record_id=payload.stock_record_id,
        employee_id=employee.id if employee else None,
    )
    db.add(asset)
    if stock_record is not None:
        stock_record.available_quantity -= 1

    create_log(
        db,
        item_id=asset.asset_id,
        action_type=LogActionType.CREATE,
        operator=operator,
        new_user=asset.current_user,
        note="创建固定资产记录",
    )
    db.commit()
    db.refresh(asset)
    return asset


def update_asset(
    db: Session,
    asset_id: str,
    payload: schemas.AssetUpdate,
    *,
    operator: str = "系统",
) -> InventoryItem:
    asset = get_asset_or_404(db, asset_id)
    before = snapshot_asset(asset)
    data = payload.model_dump(exclude_unset=True)
    old_user = asset.current_user

    if "sn_code" in data and data["sn_code"] and data["sn_code"] != asset.sn_code:
        sn_exists = db.scalar(select(InventoryItem).where(InventoryItem.sn_code == data["sn_code"]))
        if sn_exists is not None:
            raise HTTPException(status_code=400, detail=f"SN 码 {data['sn_code']} 已存在")

    if data.get("unlink_stock_record"):
        if asset.stock_record_id is not None:
            old_stock = get_stock_or_404(db, asset.stock_record_id)
            old_stock.available_quantity += 1
        asset.stock_record_id = None
        asset.purchase_code = None
        data.pop("stock_record_id", None)

    if "stock_record_id" in data and data["stock_record_id"] != asset.stock_record_id:
        new_stock = None
        if data["stock_record_id"] is not None:
            new_stock = get_stock_or_404(db, data["stock_record_id"])
            if new_stock.available_quantity <= 0:
                raise HTTPException(status_code=400, detail=f"采购记录 {new_stock.stock_code} 无可分配库存")

        if asset.stock_record_id is not None:
            old_stock = get_stock_or_404(db, asset.stock_record_id)
            old_stock.available_quantity += 1
        if new_stock is not None:
            new_stock.available_quantity -= 1
            asset.purchase_code = new_stock.stock_code
            if "purchase_price" not in data or data.get("purchase_price") is None:
                asset.purchase_price = new_stock.unit_cost or 0
            data.pop("purchase_code", None)
        asset.stock_record_id = data["stock_record_id"]

    for field, value in data.items():
        if field in {"stock_record_id", "unlink_stock_record"}:
            continue
        if field == "metadata":
            asset.details = value or {}
        else:
            setattr(asset, field, value)

    create_log(
        db,
        item_id=asset.asset_id,
        action_type=LogActionType.CHANGE,
        operator=operator,
        old_user=old_user,
        new_user=asset.current_user,
        note="更新资产基础信息",
    )
    create_audit_log(
        db,
        entity_type="asset",
        entity_id=asset.asset_id,
        action="update",
        operator=operator,
        note="更新固定资产",
        changes=diff_snapshots(before, snapshot_asset(asset)),
    )
    db.commit()
    db.refresh(asset)
    return asset


def checkout_asset(db: Session, asset_id: str, payload: schemas.CheckoutRequest) -> InventoryItem:
    asset = get_asset_or_404(db, asset_id)
    if asset.status != AssetStatus.IN_STOCK.value:
        raise HTTPException(status_code=400, detail="仅在库资产可以办理领用")

    employee = ensure_employee(db, payload.user, payload.employee_id)
    old_user = asset.current_user
    asset.status = AssetStatus.IN_USE.value
    asset.current_user = payload.user
    asset.employee_id = employee.id if employee else None
    if payload.location:
        asset.location = payload.location
    asset.remarks = append_remark(asset.remarks, f"[{timestamp_text()}] [{payload.user}] 领用")

    create_log(
        db,
        item_id=asset.asset_id,
        action_type=LogActionType.CHECKOUT,
        operator=payload.operator,
        old_user=old_user,
        new_user=payload.user,
        note=payload.note,
    )
    db.commit()
    db.refresh(asset)
    return asset


def return_asset(db: Session, asset_id: str, payload: schemas.ReturnRequest) -> InventoryItem:
    asset = get_asset_or_404(db, asset_id)
    if asset.status == AssetStatus.SCRAPPED.value:
        raise HTTPException(status_code=400, detail="报废资产不能归还")
    if asset.current_user is None and asset.status == AssetStatus.IN_STOCK.value:
        raise HTTPException(status_code=400, detail="该资产已在库")

    old_user = asset.current_user
    asset.status = AssetStatus.IN_STOCK.value
    asset.current_user = None
    asset.employee_id = None
    if payload.location:
        asset.location = payload.location
    asset.remarks = append_remark(asset.remarks, f"[{timestamp_text()}] 归还入库")

    create_log(
        db,
        item_id=asset.asset_id,
        action_type=LogActionType.RETURN,
        operator=payload.operator,
        old_user=old_user,
        new_user=None,
        note=payload.note,
    )
    db.commit()
    db.refresh(asset)
    return asset


def repair_asset(db: Session, asset_id: str, payload: schemas.MaintenanceRequest) -> InventoryItem:
    asset = get_asset_or_404(db, asset_id)
    if asset.status == AssetStatus.SCRAPPED.value:
        raise HTTPException(status_code=400, detail="报废资产不能转维修")

    asset.status = AssetStatus.REPAIR.value
    asset.remarks = append_remark(asset.remarks, f"[{timestamp_text()}] 进入维修")
    create_log(
        db,
        item_id=asset.asset_id,
        action_type=LogActionType.REPAIR,
        operator=payload.operator,
        old_user=asset.current_user,
        new_user=asset.current_user,
        note=payload.note,
    )
    db.commit()
    db.refresh(asset)
    return asset


def scrap_asset(db: Session, asset_id: str, payload: schemas.ScrapRequest) -> InventoryItem:
    asset = get_asset_or_404(db, asset_id)
    old_user = asset.current_user
    asset.status = AssetStatus.SCRAPPED.value
    asset.current_user = None
    asset.employee_id = None
    asset.remarks = append_remark(asset.remarks, f"[{timestamp_text()}] 资产报废")
    create_log(
        db,
        item_id=asset.asset_id,
        action_type=LogActionType.SCRAP,
        operator=payload.operator,
        old_user=old_user,
        new_user=None,
        note=payload.note,
    )
    db.commit()
    db.refresh(asset)
    return asset


def transfer_asset(
    db: Session,
    asset: InventoryItem,
    *,
    new_user: str,
    operator: str,
    location: str | None = None,
    note: str | None = None,
    employee_id: int | None = None,
) -> InventoryItem:
    old_user = asset.current_user
    employee = ensure_employee(db, new_user, employee_id)
    asset.status = AssetStatus.IN_USE.value
    asset.current_user = new_user
    asset.employee_id = employee.id if employee else None
    if location:
        asset.location = location
    asset.remarks = append_remark(asset.remarks, f"[{timestamp_text()}] [{old_user}] 转交给 [{new_user}]")
    create_log(
        db,
        item_id=asset.asset_id,
        action_type=LogActionType.TRANSFER,
        operator=operator,
        old_user=old_user,
        new_user=new_user,
        note=note,
    )
    db.flush()
    return asset

def create_employee(db: Session, payload: schemas.EmployeeCreate) -> Employee:
    existing = db.scalar(select(Employee).where(Employee.name == payload.name))
    if existing:
        raise HTTPException(status_code=400, detail=f"人员 {payload.name} 已存在")

    employee = Employee(
        name=payload.name,
        department=payload.department,
        status=payload.status,
        leave_date=payload.leave_date,
        note=payload.note,
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


def mark_employee_offboard(db: Session, employee_id: int, payload: schemas.OffboardRequest) -> Employee:
    employee = get_employee_or_404(db, employee_id)
    employee.status = payload.status
    employee.leave_date = payload.leave_date
    employee.note = append_remark(employee.note, f"[{timestamp_text()}] {payload.note or '人员状态更新'}")
    db.commit()
    db.refresh(employee)
    return employee


def employee_assets_query(employee: Employee):
    return (
        select(InventoryItem)
        .where(
            ((InventoryItem.employee_id == employee.id) | (InventoryItem.current_user == employee.name)),
            InventoryItem.status != AssetStatus.SCRAPPED.value,
        )
        .order_by(InventoryItem.asset_id)
    )


def batch_return_employee_assets(
    db: Session,
    employee_id: int,
    payload: schemas.BatchReturnRequest,
) -> list[InventoryItem]:
    employee = get_employee_or_404(db, employee_id)
    query = employee_assets_query(employee)
    if payload.asset_ids:
        query = query.where(InventoryItem.asset_id.in_(payload.asset_ids))

    assets = list(db.scalars(query).all())
    for asset in assets:
        return_asset(
            db,
            asset.asset_id,
            schemas.ReturnRequest(
                operator=payload.operator,
                note=payload.note or f"离职人员 {employee.name} 资产归还",
            ),
        )
    db.commit()
    return assets


def batch_reassign_employee_assets(
    db: Session,
    employee_id: int,
    payload: schemas.BatchReassignRequest,
) -> list[InventoryItem]:
    employee = get_employee_or_404(db, employee_id)
    query = employee_assets_query(employee)
    if payload.asset_ids:
        query = query.where(InventoryItem.asset_id.in_(payload.asset_ids))

    assets = list(db.scalars(query).all())
    for asset in assets:
        if asset.status == AssetStatus.IN_STOCK.value:
            checkout_asset(
                db,
                asset.asset_id,
                schemas.CheckoutRequest(
                    user=payload.new_user,
                    operator=payload.operator,
                    location=payload.location,
                    note=payload.note or f"{employee.name} 离职资产重新领用",
                    employee_id=payload.employee_id,
                ),
            )
        else:
            transfer_asset(
                db,
                asset,
                new_user=payload.new_user,
                operator=payload.operator,
                location=payload.location,
                note=payload.note or f"{employee.name} 离职资产统一转交",
                employee_id=payload.employee_id,
            )
    db.commit()
    return assets


def build_dashboard_summary(db: Session) -> schemas.DashboardSummary:
    assets = list(db.scalars(select(InventoryItem)).all())
    total_assets = len(assets)
    category_counter: dict[str, int] = {}
    status_counter: dict[str, int] = {}
    total_asset_value = 0.0

    for asset in assets:
        category_counter[asset.category] = category_counter.get(asset.category, 0) + 1
        status_counter[asset.status] = status_counter.get(asset.status, 0) + 1
        total_asset_value += asset.purchase_price or 0

    stock_records = list(db.scalars(select(StockRecord)).all())
    total_stock_value = sum((record.unit_cost or 0) * (record.available_quantity or 0) for record in stock_records)

    employees = list(
        db.scalars(
            select(Employee).where(Employee.status.in_([EmployeeStatus.OFFBOARDING.value, EmployeeStatus.OFFBOARDED.value]))
        ).all()
    )
    alerts: list[schemas.OffboardingAlert] = []
    for employee in employees:
        employee_assets = list(db.scalars(employee_assets_query(employee)).all())
        if employee_assets:
            alerts.append(
                schemas.OffboardingAlert(
                    employee_id=employee.id,
                    employee_name=employee.name,
                    status=employee.status,
                    asset_count=len(employee_assets),
                    asset_ids=[asset.asset_id for asset in employee_assets],
                )
            )

    return schemas.DashboardSummary(
        total_assets=total_assets,
        in_stock_assets=status_counter.get(AssetStatus.IN_STOCK.value, 0),
        in_use_assets=status_counter.get(AssetStatus.IN_USE.value, 0),
        repair_assets=status_counter.get(AssetStatus.REPAIR.value, 0),
        scrapped_assets=status_counter.get(AssetStatus.SCRAPPED.value, 0),
        total_asset_value=round(total_asset_value, 2),
        total_stock_value=round(total_stock_value, 2),
        category_breakdown=[
            schemas.BreakdownItem(label=label, count=count) for label, count in sorted(category_counter.items())
        ],
        status_breakdown=[
            schemas.BreakdownItem(label=label, count=count) for label, count in sorted(status_counter.items())
        ],
        offboarding_alerts=alerts,
    )
