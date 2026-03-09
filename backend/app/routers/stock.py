import io

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db
from ..importer import export_stock_excel, import_stock_excel
from ..models import AdminUser, AuditLog, StockRecord
from ..schemas import AuditLogRead, ImportResult, StockRecordCreate, StockRecordRead, StockRecordUpdate
from ..services import create_stock_record, get_stock_or_404, serialize_audit_log, serialize_stock, update_stock_record

router = APIRouter(prefix="/stock", tags=["stock"])


def parse_reimbursed_query(value: str | None) -> bool | None:
    if value is None:
        return None

    normalized = value.strip().lower()
    if normalized == "":
        return None
    if normalized in {"true", "1", "yes", "y", "已报销"}:
        return True
    if normalized in {"false", "0", "no", "n", "未报销"}:
        return False

    raise HTTPException(status_code=422, detail="reimbursed 参数仅支持 true 或 false")


@router.get("", response_model=list[StockRecordRead])
def list_stock_records(reimbursed: str | None = Query(default=None), db: Session = Depends(get_db)) -> list[dict]:
    query = select(StockRecord).order_by(StockRecord.created_at.desc(), StockRecord.id.desc())
    reimbursed_value = parse_reimbursed_query(reimbursed)
    if reimbursed_value is not None:
        query = query.where(StockRecord.reimbursed == reimbursed_value)
    records = db.scalars(query).all()
    return [serialize_stock(record) for record in records]


@router.post("", response_model=StockRecordRead)
def create_stock(payload: StockRecordCreate, _: object = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    stock = create_stock_record(db, payload)
    return serialize_stock(stock)


@router.patch("/{stock_record_id}", response_model=StockRecordRead)
def patch_stock(
    stock_record_id: int,
    payload: StockRecordUpdate,
    current_user: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    stock = update_stock_record(db, stock_record_id, payload, operator=current_user.display_name)
    return serialize_stock(stock)


@router.get("/{stock_record_id}/audit-logs", response_model=list[AuditLogRead])
def list_stock_audit_logs(stock_record_id: int, db: Session = Depends(get_db)) -> list[dict]:
    _ = get_stock_or_404(db, stock_record_id)
    logs = db.scalars(
        select(AuditLog)
        .where(AuditLog.entity_type == "stock_record", AuditLog.entity_id == str(stock_record_id))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    ).all()
    return [serialize_audit_log(log) for log in logs]


@router.post("/import", response_model=ImportResult)
async def import_stock_records(
    file: UploadFile = File(...),
    operator: str = Form(default="系统导入"),
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ImportResult:
    data = await file.read()
    return import_stock_excel(data, db, operator=operator)


@router.get("/export")
def export_stock_records(db: Session = Depends(get_db)) -> StreamingResponse:
    content = export_stock_excel(db)
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="purchase_stock_records.xlsx"'},
    )
