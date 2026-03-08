#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
LOGS_DIR="$PROJECT_ROOT/logs"
CONFIG_PATH="$PROJECT_ROOT/system_config.json"
BACKEND_PID_FILE="$LOGS_DIR/backend.pid"
FRONTEND_PID_FILE="$LOGS_DIR/frontend.pid"
BACKEND_OUT_LOG="$LOGS_DIR/backend.out.log"
BACKEND_ERR_LOG="$LOGS_DIR/backend.err.log"
FRONTEND_OUT_LOG="$LOGS_DIR/frontend.out.log"
FRONTEND_ERR_LOG="$LOGS_DIR/frontend.err.log"

mkdir -p "$LOGS_DIR"

if [[ -x "$PROJECT_ROOT/.venv/bin/python" ]]; then
  PYTHON_BIN="$PROJECT_ROOT/.venv/bin/python"
else
  PYTHON_BIN="${PYTHON_BIN:-python3}"
fi

get_setting() {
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
    config = json.loads(config_path.read_text(encoding='utf-8'))
except Exception:
    print(default_value)
    raise SystemExit

value = config
for key in key_path.split('.'):
    if not isinstance(value, dict) or key not in value:
        print(default_value)
        raise SystemExit
    value = value[key]

if value is None:
    print(default_value)
else:
    print(value)
PY
}

get_running_pid() {
  local pid_file="$1"
  if [[ ! -f "$pid_file" ]]; then
    return 1
  fi

  local pid
  pid="$(head -n 1 "$pid_file" | tr -d '[:space:]')"
  if [[ -z "$pid" ]]; then
    rm -f "$pid_file"
    return 1
  fi

  if kill -0 "$pid" >/dev/null 2>&1; then
    printf '%s' "$pid"
    return 0
  fi

  rm -f "$pid_file"
  return 1
}

start_managed_process() {
  local name="$1"
  local pid_file="$2"
  local out_log="$3"
  local err_log="$4"
  shift 4

  local running_pid
  if running_pid="$(get_running_pid "$pid_file")"; then
    echo "$name is already running (PID: $running_pid)."
    return 0
  fi

  nohup "$PYTHON_BIN" "$@" >"$out_log" 2>"$err_log" &
  local pid=$!
  echo "$pid" > "$pid_file"
  echo "Started $name (PID: $pid)."
}

BACKEND_HOST="$(get_setting IT_ASSET_BACKEND_HOST backend.host 127.0.0.1)"
BACKEND_PORT="$(get_setting IT_ASSET_BACKEND_PORT backend.port 8000)"
FRONTEND_HOST="$(get_setting IT_ASSET_FRONTEND_HOST frontend.host 127.0.0.1)"
FRONTEND_PORT="$(get_setting IT_ASSET_FRONTEND_PORT frontend.port 8501)"
FRONTEND_HEADLESS="$(get_setting STREAMLIT_SERVER_HEADLESS frontend.headless true)"
FRONTEND_USAGE_STATS="$(get_setting STREAMLIT_BROWSER_GATHER_USAGE_STATS frontend.gather_usage_stats false)"
DATABASE_URL_VALUE="$(get_setting DATABASE_URL database.url sqlite:///./data/it_assets.db)"
DEFAULT_ADMIN_USERNAME="$(get_setting IT_ASSET_ADMIN_USERNAME auth.default_admin_username admin)"
DEFAULT_ADMIN_PASSWORD="$(get_setting IT_ASSET_ADMIN_PASSWORD auth.default_admin_password admin)"
DEFAULT_ADMIN_DISPLAY_NAME="$(get_setting IT_ASSET_ADMIN_DISPLAY_NAME auth.default_admin_display_name ?????)"
SESSION_HOURS="$(get_setting IT_ASSET_SESSION_HOURS auth.session_hours 168)"
SECRET_KEY_VALUE="$(get_setting IT_ASSET_SECRET_KEY auth.secret_key CHANGE_ME_IN_LOCAL_CONFIG)"
DEFAULT_OPERATOR="$(get_setting IT_ASSET_OPERATOR app.default_operator ???)"
SESSION_FILE_VALUE="$(get_setting IT_ASSET_SESSION_FILE app.session_file data/streamlit_session.json)"
API_BASE_URL="${IT_ASSET_API_URL:-http://$BACKEND_HOST:$BACKEND_PORT/api}"

export DATABASE_URL="$DATABASE_URL_VALUE"
export IT_ASSET_ADMIN_USERNAME="$DEFAULT_ADMIN_USERNAME"
export IT_ASSET_ADMIN_PASSWORD="$DEFAULT_ADMIN_PASSWORD"
export IT_ASSET_ADMIN_DISPLAY_NAME="$DEFAULT_ADMIN_DISPLAY_NAME"
export IT_ASSET_SESSION_HOURS="$SESSION_HOURS"
export IT_ASSET_SECRET_KEY="$SECRET_KEY_VALUE"
export IT_ASSET_OPERATOR="$DEFAULT_OPERATOR"
export IT_ASSET_SESSION_FILE="$SESSION_FILE_VALUE"
export IT_ASSET_API_URL="$API_BASE_URL"

start_managed_process backend "$BACKEND_PID_FILE" "$BACKEND_OUT_LOG" "$BACKEND_ERR_LOG" -m uvicorn backend.app.main:app --host "$BACKEND_HOST" --port "$BACKEND_PORT"

export STREAMLIT_BROWSER_GATHER_USAGE_STATS="$FRONTEND_USAGE_STATS"
export STREAMLIT_SERVER_HEADLESS="$FRONTEND_HEADLESS"
start_managed_process frontend "$FRONTEND_PID_FILE" "$FRONTEND_OUT_LOG" "$FRONTEND_ERR_LOG" -m streamlit run frontend/streamlit_app.py --server.address "$FRONTEND_HOST" --server.port "$FRONTEND_PORT"

echo "Backend:  http://$BACKEND_HOST:$BACKEND_PORT/docs"
echo "Frontend: http://$FRONTEND_HOST:$FRONTEND_PORT"
