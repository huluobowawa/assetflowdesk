#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
LOGS_DIR="$PROJECT_ROOT/logs"

stop_process() {
  local name="$1"
  local pid_file="$2"

  if [[ ! -f "$pid_file" ]]; then
    echo "$name is not running."
    return 0
  fi

  local pid
  pid="$(head -n 1 "$pid_file" | tr -d '[:space:]')"
  if [[ -z "$pid" ]]; then
    rm -f "$pid_file"
    echo "$name pid file was empty and has been cleaned."
    return 0
  fi

  if kill -0 "$pid" >/dev/null 2>&1; then
    kill "$pid"
    sleep 1
    if kill -0 "$pid" >/dev/null 2>&1; then
      kill -9 "$pid"
    fi
    echo "Stopped $name (PID: $pid)."
  else
    echo "$name was not running, cleaned stale PID file."
  fi

  rm -f "$pid_file"
}

stop_process backend "$LOGS_DIR/backend.pid"
stop_process frontend "$LOGS_DIR/frontend.pid"
