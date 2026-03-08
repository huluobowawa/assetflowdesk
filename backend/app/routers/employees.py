from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db
from ..models import Employee
from ..schemas import (
    AssetRead,
    BatchReassignRequest,
    BatchReturnRequest,
    EmployeeCreate,
    EmployeeRead,
    OffboardRequest,
)
from ..services import (
    batch_reassign_employee_assets,
    batch_return_employee_assets,
    create_employee,
    employee_assets_query,
    get_employee_or_404,
    mark_employee_offboard,
    serialize_asset,
    serialize_employee,
)

router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=list[EmployeeRead])
def list_employees(db: Session = Depends(get_db)) -> list[dict]:
    employees = db.scalars(select(Employee).order_by(Employee.status, Employee.name)).all()
    return [serialize_employee(db, employee) for employee in employees]


@router.post("", response_model=EmployeeRead)
def create_employee_endpoint(payload: EmployeeCreate, _: object = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    employee = create_employee(db, payload)
    return serialize_employee(db, employee)


@router.post("/{employee_id}/offboard", response_model=EmployeeRead)
def offboard_employee(
    employee_id: int,
    payload: OffboardRequest,
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    employee = mark_employee_offboard(db, employee_id, payload)
    return serialize_employee(db, employee)


@router.get("/{employee_id}/assets", response_model=list[AssetRead])
def list_employee_assets(employee_id: int, db: Session = Depends(get_db)) -> list[dict]:
    employee = get_employee_or_404(db, employee_id)
    assets = db.scalars(employee_assets_query(employee)).all()
    return [serialize_asset(asset) for asset in assets]


@router.post("/{employee_id}/batch-return", response_model=list[AssetRead])
def batch_return_assets(
    employee_id: int,
    payload: BatchReturnRequest,
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    assets = batch_return_employee_assets(db, employee_id, payload)
    return [serialize_asset(asset) for asset in assets]


@router.post("/{employee_id}/batch-reassign", response_model=list[AssetRead])
def batch_reassign_assets(
    employee_id: int,
    payload: BatchReassignRequest,
    _: object = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    assets = batch_reassign_employee_assets(db, employee_id, payload)
    return [serialize_asset(asset) for asset in assets]
