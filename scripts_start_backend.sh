#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
LOGS_DIR="$PROJECT_ROOT/logs"
CONFIG_PATH="$PROJECT_ROOT/system_config.json"
mkdir -p "$LOGS_DIR"

if [[ -x "$PROJECT_ROOT/.venv/bin/python" ]]; then
  PYTHON_BIN="$PROJECT_ROOT/.venv/bin/python"
else
  PYTHON_BIN="${PYTHON_BIN:-python3}"
fi

read_setting() {
  local env_name="$1"
  local key_path="$2"
  local default_value="$3"
  if [[ -n "${!env_name:-}" ]]; then
    printf '%s' "${!env_name}"
    return 0
  fi
  "$PYTHON_BIN" - "$CONFIG_PATH" "$key_path" "$default_value" <<'PY'
import json
import sys
from pathlib import Path

config_path = Path(sys.argv[1])
key_path = sys.argv[2]
default_value = sys.argv[3]
if not config_path.exists() or not key_path:
    print(default_value)
    raise SystemExit
try:
    data = json.loads(config_path.read_text(encoding='utf-8'))
except Exception:
    print(default_value)
    raise SystemExit
value = data
for key in key_path.split('.'):
    if not isinstance(value, dict) or key not in value:
        print(default_value)
        raise SystemExit
    value = value[key]
print(default_value if value is None else value)
PY
}

export DATABASE_URL="$(read_setting DATABASE_URL database.url sqlite:///./data/it_assets.db)"
export IT_ASSET_ADMIN_USERNAME="$(read_setting IT_ASSET_ADMIN_USERNAME auth.default_admin_username admin)"
export IT_ASSET_ADMIN_PASSWORD="$(read_setting IT_ASSET_ADMIN_PASSWORD auth.default_admin_password admin)"
export IT_ASSET_ADMIN_DISPLAY_NAME="$(read_setting IT_ASSET_ADMIN_DISPLAY_NAME auth.default_admin_display_name ?????)"
export IT_ASSET_SECRET_KEY="$(read_setting IT_ASSET_SECRET_KEY auth.secret_key CHANGE_ME_IN_LOCAL_CONFIG)"
export IT_ASSET_SESSION_HOURS="$(read_setting IT_ASSET_SESSION_HOURS auth.session_hours 168)"

BACKEND_HOST="$(read_setting IT_ASSET_BACKEND_HOST backend.host 127.0.0.1)"
BACKEND_PORT="$(read_setting IT_ASSET_BACKEND_PORT backend.port 8000)"

exec "$PYTHON_BIN" -m uvicorn backend.app.main:app --host "$BACKEND_HOST" --port "$BACKEND_PORT"
