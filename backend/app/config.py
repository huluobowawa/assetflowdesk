from __future__ import annotations

import json
import os
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = Path(os.getenv("IT_ASSET_CONFIG_FILE", PROJECT_ROOT / "system_config.json"))

DEFAULT_CONFIG: dict[str, Any] = {
    "backend": {
        "host": "127.0.0.1",
        "port": 8000,
    },
    "frontend": {
        "host": "127.0.0.1",
        "port": 8501,
        "headless": True,
        "gather_usage_stats": False,
    },
    "app": {
        "default_operator": "管理员",
        "session_file": "data/streamlit_session.json",
    },
    "auth": {
        "default_admin_username": "admin",
        "default_admin_password": "admin",
        "default_admin_display_name": "系统管理员",
        "secret_key": "CHANGE_ME_IN_LOCAL_CONFIG",
        "session_hours": 168,
    },
    "database": {
        "url": "sqlite:///./data/it_assets.db",
    },
}


def _deep_merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


@lru_cache(maxsize=1)
def load_config() -> dict[str, Any]:
    config = deepcopy(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            loaded = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            loaded = {}
        if isinstance(loaded, dict):
            config = _deep_merge_dict(config, loaded)
    return config


def _config_value(*keys: str, default: Any = None) -> Any:
    value: Any = load_config()
    for key in keys:
        if not isinstance(value, dict):
            return default
        value = value.get(key)
        if value is None:
            return default
    return value


def _env_or_config(env_name: str, *keys: str, default: Any = None) -> Any:
    env_value = os.getenv(env_name)
    if env_value not in {None, ""}:
        return env_value
    return _config_value(*keys, default=default)


def get_backend_host() -> str:
    return str(_env_or_config("IT_ASSET_BACKEND_HOST", "backend", "host", default="127.0.0.1"))


def get_backend_port() -> int:
    return int(_env_or_config("IT_ASSET_BACKEND_PORT", "backend", "port", default=8000))


def get_frontend_host() -> str:
    return str(_env_or_config("IT_ASSET_FRONTEND_HOST", "frontend", "host", default="127.0.0.1"))


def get_frontend_port() -> int:
    return int(_env_or_config("IT_ASSET_FRONTEND_PORT", "frontend", "port", default=8501))


def get_frontend_headless() -> bool:
    value = _env_or_config("STREAMLIT_SERVER_HEADLESS", "frontend", "headless", default=True)
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def get_frontend_gather_usage_stats() -> bool:
    value = _env_or_config(
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS",
        "frontend",
        "gather_usage_stats",
        default=False,
    )
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def get_api_base_url() -> str:
    default_api_url = f"http://{get_backend_host()}:{get_backend_port()}/api"
    return str(os.getenv("IT_ASSET_API_URL", default_api_url))


def get_default_operator() -> str:
    return str(_env_or_config("IT_ASSET_OPERATOR", "app", "default_operator", default="管理员"))


def get_session_file() -> str:
    return str(_env_or_config("IT_ASSET_SESSION_FILE", "app", "session_file", default="data/streamlit_session.json"))


def get_database_url() -> str:
    return str(os.getenv("DATABASE_URL", _config_value("database", "url", default="sqlite:///./data/it_assets.db")))


def get_default_admin_username() -> str:
    return str(_env_or_config("IT_ASSET_ADMIN_USERNAME", "auth", "default_admin_username", default="admin"))


def get_default_admin_password() -> str:
    return str(_env_or_config("IT_ASSET_ADMIN_PASSWORD", "auth", "default_admin_password", default="admin"))


def get_default_admin_display_name() -> str:
    return str(_env_or_config("IT_ASSET_ADMIN_DISPLAY_NAME", "auth", "default_admin_display_name", default="系统管理员"))


def get_secret_key() -> str:
    return str(_env_or_config("IT_ASSET_SECRET_KEY", "auth", "secret_key", default="CHANGE_ME_IN_LOCAL_CONFIG"))


def get_session_hours() -> int:
    return int(_env_or_config("IT_ASSET_SESSION_HOURS", "auth", "session_hours", default=168))
