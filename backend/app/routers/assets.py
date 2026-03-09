from __future__ import annotations

import io

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db
from ..importer import export_assets_excel, import_assets_excel
from ..models import AdminUser, AuditLog, InventoryItem, ItemLog
from ..schemas import (
    AuditLogRead,
    AssetCreate,
    AssetRead,
    AssetUpdate,
    CheckoutRequest,
    ImportResult,
    ItemLogRead,
    MaintenanceRequest,
    ReturnRequest,
    ScrapRequest,
)
from ..services import (
    checkout_asset,
    create_asset,
    get_asset_or_404,
    repair_asset,
    return_asset,
    scrap_asset,
    serialize_asset,
    serialize_audit_log,
    serialize_log,
    update_asset,
)

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=list[AssetRead])
def list_assets(
    status: str | None = None,
    category: str | None = None,
    user: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict]:
    query = select(InventoryItem).order_by(InventoryItem.updated_at.desc(), InventoryItem.asset_id)
    if status:
        query = query.where(InventoryItem.status == status)
    if category:
        query = query.where(InventoryItem.category == category)
    if user:
        query = query.where(InventoryItem.current_user == user)
    assets = db.scalars(query).all()
    return [serialize_asset(asset) for asset in assets]


@router.post("/import", response_model=ImportResult)
async def import_assets(
    file: UploadFile = File(...),
    operator: str = Form(default="系统导入"),
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ImportResult:
    data = await file.read()
    return import_assets_excel(data, db, operator=operator)


@router.get("/export")
def export_assets(db: Session = Depends(get_db)) -> StreamingResponse:
    content = export_assets_excel(db)
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="fixed_assets.xlsx"'},
    )


@router.get("/{asset_id}", response_model=AssetRead)
def get_asset(asset_id: str, db: Session = Depends(get_db)) -> dict:
    return serialize_asset(get_asset_or_404(db, asset_id))


@router.post("", response_model=AssetRead)
def create_asset_endpoint(
    payload: AssetCreate,
    current_user: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    asset = create_asset(db, payload, operator=current_user.display_name)
    return serialize_asset(asset)


@router.patch("/{asset_id}", response_model=AssetRead)
def update_asset_endpoint(
    asset_id: str,
    payload: AssetUpdate,
    current_user: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    asset = update_asset(db, asset_id, payload, operator=current_user.display_name)
    return serialize_asset(asset)


@router.post("/{asset_id}/checkout", response_model=AssetRead)
def checkout_asset_endpoint(
    asset_id: str,
    payload: CheckoutRequest,
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    asset = checkout_asset(db, asset_id, payload)
    return serialize_asset(asset)


@router.post("/{asset_id}/return", response_model=AssetRead)
def return_asset_endpoint(
    asset_id: str,
    payload: ReturnRequest,
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    asset = return_asset(db, asset_id, payload)
    return serialize_asset(asset)


@router.post("/{asset_id}/repair", response_model=AssetRead)
def repair_asset_endpoint(
    asset_id: str,
    payload: MaintenanceRequest,
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    asset = repair_asset(db, asset_id, payload)
    return serialize_asset(asset)


@router.post("/{asset_id}/scrap", response_model=AssetRead)
def scrap_asset_endpoint(
    asset_id: str,
    payload: ScrapRequest,
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    asset = scrap_asset(db, asset_id, payload)
    return serialize_asset(asset)


@router.get("/{asset_id}/logs", response_model=list[ItemLogRead])
def list_asset_logs(asset_id: str, db: Session = Depends(get_db)) -> list[dict]:
    _ = get_asset_or_404(db, asset_id)
    logs = db.scalars(
        select(ItemLog).where(ItemLog.item_id == asset_id).order_by(ItemLog.timestamp.desc(), ItemLog.id.desc())
    ).all()
    return [serialize_log(log) for log in logs]


@router.get("/{asset_id}/audit-logs", response_model=list[AuditLogRead])
def list_asset_audit_logs(asset_id: str, db: Session = Depends(get_db)) -> list[dict]:
    _ = get_asset_or_404(db, asset_id)
    logs = db.scalars(
        select(AuditLog)
        .where(AuditLog.entity_type == "asset", AuditLog.entity_id == asset_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    ).all()
    return [serialize_audit_log(log) for log in logs]
