from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import (
    get_default_admin_display_name,
    get_default_admin_password,
    get_default_admin_username,
    get_secret_key,
    get_session_hours,
)
from .database import SessionLocal, get_db
from .models import AdminUser


DEFAULT_ADMIN_USERNAME = get_default_admin_username()
DEFAULT_ADMIN_PASSWORD = get_default_admin_password()
DEFAULT_ADMIN_DISPLAY_NAME = get_default_admin_display_name()
SECRET_KEY = get_secret_key()
ACCESS_TOKEN_EXPIRE_HOURS = get_session_hours()
PASSWORD_HASH_ITERATIONS = 120000
ROLE_ADMIN = "admin"
ROLE_VIEWER = "viewer"
VALID_ROLES = {ROLE_ADMIN, ROLE_VIEWER}

ERROR_INVALID_LOGIN_STATE = "登录状态无效"
ERROR_LOGIN_EXPIRED = "登录已过期，请重新登录"
ERROR_PASSWORD_TOO_SHORT = "新密码至少需要 4 位"
ERROR_INVALID_ROLE = "账号角色仅支持 admin 或 viewer"
ERROR_ADMIN_NOT_FOUND = "管理员账号不存在"
ERROR_INVALID_CREDENTIALS = "用户名或密码错误"
ERROR_CURRENT_PASSWORD_INCORRECT = "当前密码不正确"
ERROR_PASSWORD_SAME = "新密码不能与当前密码相同"
ERROR_USERNAME_EXISTS = "用户名已存在"
ERROR_DISPLAY_NAME_EMPTY = "显示名称不能为空"
ERROR_SELF_ROLE_DOWNGRADE = "当前登录账号不能降级为普通用户"
ERROR_LAST_ADMIN_REQUIRED = "系统至少需要保留一个启用中的管理员账号"
ERROR_SELF_DISABLE = "不能停用当前登录账号"
ERROR_LOGIN_REQUIRED = "请先登录"
ERROR_ACCOUNT_UNAVAILABLE = "当前账号不可用"
ERROR_LOGIN_STATE_REFRESHED = "登录状态已更新，请重新登录"
ERROR_VIEWER_FORBIDDEN = "当前账号仅可查看，不能执行新增、修改或导入操作"

bearer_scheme = HTTPBearer(auto_error=False)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str, *, salt: str | None = None) -> str:
    password_salt = salt or secrets.token_hex(16)
    derived_key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        password_salt.encode("utf-8"),
        PASSWORD_HASH_ITERATIONS,
    )
    encoded_key = base64.urlsafe_b64encode(derived_key).decode("utf-8")
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${password_salt}${encoded_key}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt, encoded_key = password_hash.split("$", maxsplit=3)
    except ValueError:
        return False

    if algorithm != "pbkdf2_sha256":
        return False

    try:
        iterations = int(iterations_text)
    except ValueError:
        return False

    derived_key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    derived_encoded_key = base64.urlsafe_b64encode(derived_key).decode("utf-8")
    return hmac.compare_digest(derived_encoded_key, encoded_key)


def _encode_token_part(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("utf-8")


def _decode_token_part(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}")


def create_access_token(user: AdminUser) -> tuple[str, datetime]:
    expires_at = utc_now() + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {
        "sub": user.username,
        "display_name": user.display_name,
        "token_version": user.token_version,
        "exp": int(expires_at.timestamp()),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    encoded_payload = _encode_token_part(payload_bytes)
    signature = hmac.new(SECRET_KEY.encode("utf-8"), encoded_payload.encode("utf-8"), hashlib.sha256).digest()
    encoded_signature = _encode_token_part(signature)
    return f"{encoded_payload}.{encoded_signature}", expires_at


def decode_access_token(token: str) -> dict[str, str | int]:
    try:
        encoded_payload, encoded_signature = token.split(".", maxsplit=1)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_INVALID_LOGIN_STATE) from exc

    try:
        actual_signature = _decode_token_part(encoded_signature)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_INVALID_LOGIN_STATE) from exc

    expected_signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        encoded_payload.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(actual_signature, expected_signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_INVALID_LOGIN_STATE)

    try:
        payload = json.loads(_decode_token_part(encoded_payload).decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_INVALID_LOGIN_STATE) from exc

    expires_at = int(payload.get("exp", 0))
    if expires_at <= int(utc_now().timestamp()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_LOGIN_EXPIRED)
    return payload


def validate_new_password(new_password: str) -> None:
    if len(new_password) < 4:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_PASSWORD_TOO_SHORT)


def normalize_role(role: str | None) -> str:
    normalized_role = (role or ROLE_ADMIN).strip().lower()
    if normalized_role not in VALID_ROLES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_INVALID_ROLE)
    return normalized_role


def count_active_admins(db: Session) -> int:
    return db.scalar(
        select(func.count(AdminUser.id)).where(AdminUser.role == ROLE_ADMIN, AdminUser.is_active.is_(True))
    ) or 0


def get_admin_or_404(db: Session, user_id: int) -> AdminUser:
    user = db.get(AdminUser, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_ADMIN_NOT_FOUND)
    return user


def should_sync_default_admin(default_admin: AdminUser) -> bool:
    if default_admin.last_login_at is not None:
        return False
    return not verify_password(DEFAULT_ADMIN_PASSWORD, default_admin.password_hash)


def ensure_default_admin() -> None:
    db = SessionLocal()
    try:
        existing_users = db.scalar(select(func.count(AdminUser.id))) or 0
        if existing_users > 0:
            default_admin = db.scalar(select(AdminUser).where(AdminUser.username == DEFAULT_ADMIN_USERNAME))
            if default_admin is not None and should_sync_default_admin(default_admin):
                default_admin.password_hash = hash_password(DEFAULT_ADMIN_PASSWORD)
                default_admin.display_name = DEFAULT_ADMIN_DISPLAY_NAME
                default_admin.token_version += 1
                db.commit()
            return

        user = AdminUser(
            username=DEFAULT_ADMIN_USERNAME,
            display_name=DEFAULT_ADMIN_DISPLAY_NAME,
            role=ROLE_ADMIN,
            password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
            token_version=1,
            is_active=True,
        )
        db.add(user)
        db.commit()
    finally:
        db.close()


def authenticate_user(db: Session, username: str, password: str) -> AdminUser:
    user = db.scalar(select(AdminUser).where(AdminUser.username == username))
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_INVALID_CREDENTIALS)

    user.last_login_at = utc_now()
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: AdminUser, current_password: str, new_password: str) -> AdminUser:
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_CURRENT_PASSWORD_INCORRECT)
    if current_password == new_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_PASSWORD_SAME)

    validate_new_password(new_password)
    user.password_hash = hash_password(new_password)
    user.token_version += 1
    db.commit()
    db.refresh(user)
    return user


def list_admin_users(db: Session) -> list[AdminUser]:
    return list(db.scalars(select(AdminUser).order_by(AdminUser.created_at.asc(), AdminUser.id.asc())).all())


def create_admin_user(
    db: Session,
    *,
    username: str,
    display_name: str,
    password: str,
    role: str = ROLE_ADMIN,
    is_active: bool = True,
) -> AdminUser:
    normalized_username = username.strip()
    normalized_display_name = display_name.strip() or normalized_username
    normalized_role = normalize_role(role)

    existing_user = db.scalar(select(AdminUser).where(AdminUser.username == normalized_username))
    if existing_user is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_USERNAME_EXISTS)

    validate_new_password(password)
    user = AdminUser(
        username=normalized_username,
        display_name=normalized_display_name,
        role=normalized_role,
        password_hash=hash_password(password),
        token_version=1,
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_admin_user(
    db: Session,
    *,
    user_id: int,
    current_user: AdminUser,
    display_name: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
) -> AdminUser:
    user = get_admin_or_404(db, user_id)
    invalidate_tokens = False

    if display_name is not None:
        cleaned_display_name = display_name.strip()
        if not cleaned_display_name:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_DISPLAY_NAME_EMPTY)
        user.display_name = cleaned_display_name

    if role is not None:
        normalized_role = normalize_role(role)
        if current_user.id == user.id and normalized_role != ROLE_ADMIN:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_SELF_ROLE_DOWNGRADE)
        if user.role == ROLE_ADMIN and normalized_role != ROLE_ADMIN and user.is_active and count_active_admins(db) <= 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_LAST_ADMIN_REQUIRED)
        if user.role != normalized_role:
            user.role = normalized_role
            invalidate_tokens = True

    if is_active is not None:
        if current_user.id == user.id and not is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_SELF_DISABLE)
        if user.role == ROLE_ADMIN and user.is_active and not is_active and count_active_admins(db) <= 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=ERROR_LAST_ADMIN_REQUIRED)
        user.is_active = is_active
        if not is_active:
            invalidate_tokens = True

    if invalidate_tokens:
        user.token_version += 1

    db.commit()
    db.refresh(user)
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AdminUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_LOGIN_REQUIRED)

    payload = decode_access_token(credentials.credentials)
    username = str(payload.get("sub", ""))
    token_version = int(payload.get("token_version", 0))
    user = db.scalar(select(AdminUser).where(AdminUser.username == username, AdminUser.is_active.is_(True)))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_ACCOUNT_UNAVAILABLE)
    if user.token_version != token_version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=ERROR_LOGIN_STATE_REFRESHED)
    return user


def require_auth(current_user: AdminUser = Depends(get_current_user)) -> AdminUser:
    return current_user


def require_admin(current_user: AdminUser = Depends(get_current_user)) -> AdminUser:
    if normalize_role(current_user.role) != ROLE_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=ERROR_VIEWER_FORBIDDEN)
    return current_user
