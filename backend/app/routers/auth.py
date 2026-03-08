from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import (
    authenticate_user,
    change_password,
    create_access_token,
    create_admin_user,
    get_current_user,
    list_admin_users,
    require_admin,
    update_admin_user,
)
from ..database import get_db
from ..models import AdminUser
from ..schemas import (
    AdminUserCreateRequest,
    AdminUserRead,
    AdminUserUpdateRequest,
    AuthUserRead,
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def serialize_user(user: AdminUser) -> AuthUserRead:
    return AuthUserRead(
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        last_login_at=user.last_login_at,
    )


def serialize_admin_user(user: AdminUser) -> AdminUserRead:
    return AdminUserRead(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = authenticate_user(db, payload.username, payload.password)
    access_token, expires_at = create_access_token(user)
    return LoginResponse(access_token=access_token, expires_at=expires_at, user=serialize_user(user))


@router.get("/me", response_model=AuthUserRead)
def me(current_user: AdminUser = Depends(get_current_user)) -> AuthUserRead:
    return serialize_user(current_user)


@router.post("/change-password", response_model=LoginResponse)
def update_password(
    payload: ChangePasswordRequest,
    current_user: AdminUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoginResponse:
    user = change_password(db, current_user, payload.current_password, payload.new_password)
    access_token, expires_at = create_access_token(user)
    return LoginResponse(access_token=access_token, expires_at=expires_at, user=serialize_user(user))


@router.get("/admin-users", response_model=list[AdminUserRead])
def get_admin_users(
    _: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminUserRead]:
    return [serialize_admin_user(user) for user in list_admin_users(db)]


@router.post("/admin-users", response_model=AdminUserRead)
def create_admin_user_endpoint(
    payload: AdminUserCreateRequest,
    _: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUserRead:
    user = create_admin_user(
        db,
        username=payload.username,
        display_name=payload.display_name,
        password=payload.password,
        role=payload.role,
        is_active=payload.is_active,
    )
    return serialize_admin_user(user)


@router.patch("/admin-users/{user_id}", response_model=AdminUserRead)
def update_admin_user_endpoint(
    user_id: int,
    payload: AdminUserUpdateRequest,
    current_user: AdminUser = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminUserRead:
    user = update_admin_user(
        db,
        user_id=user_id,
        current_user=current_user,
        display_name=payload.display_name,
        role=payload.role,
        is_active=payload.is_active,
    )
    return serialize_admin_user(user)
