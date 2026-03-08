#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
LOGS_DIR="$PROJECT_ROOT/logs"

show_status() {
  local name="$1"
  local pid_file="$2"

  if [[ ! -f "$pid_file" ]]; then
    echo "$name: stopped"
    return 0
  fi

  local pid
  pid="$(head -n 1 "$pid_file" | tr -d '[:space:]')"
  if [[ -n "$pid" ]] && kill -0 "$pid" >/dev/null 2>&1; then
    echo "$name: running (PID: $pid)"
  else
    echo "$name: stopped (stale PID file removed)"
    rm -f "$pid_file"
  fi
}

show_status backend "$LOGS_DIR/backend.pid"
show_status frontend "$LOGS_DIR/frontend.pid"
