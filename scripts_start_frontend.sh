#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
CONFIG_PATH="$PROJECT_ROOT/system_config.json"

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

BACKEND_HOST="$(read_setting IT_ASSET_BACKEND_HOST backend.host 127.0.0.1)"
BACKEND_PORT="$(read_setting IT_ASSET_BACKEND_PORT backend.port 8000)"
FRONTEND_HOST="$(read_setting IT_ASSET_FRONTEND_HOST frontend.host 127.0.0.1)"
FRONTEND_PORT="$(read_setting IT_ASSET_FRONTEND_PORT frontend.port 8501)"

export IT_ASSET_API_URL="${IT_ASSET_API_URL:-http://$BACKEND_HOST:$BACKEND_PORT/api}"
export IT_ASSET_OPERATOR="$(read_setting IT_ASSET_OPERATOR app.default_operator ???)"
export IT_ASSET_SESSION_FILE="$(read_setting IT_ASSET_SESSION_FILE app.session_file data/streamlit_session.json)"
export STREAMLIT_BROWSER_GATHER_USAGE_STATS="$(read_setting STREAMLIT_BROWSER_GATHER_USAGE_STATS frontend.gather_usage_stats false)"
export STREAMLIT_SERVER_HEADLESS="$(read_setting STREAMLIT_SERVER_HEADLESS frontend.headless true)"

exec "$PYTHON_BIN" -m streamlit run frontend/streamlit_app.py --server.address "$FRONTEND_HOST" --server.port "$FRONTEND_PORT"
