from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import manage


def test_load_runtime_settings_prefers_env_over_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config_path = tmp_path / "custom.json"
    config_path.write_text(
        json.dumps(
            {
                "backend": {"host": "0.0.0.0", "port": 9100},
                "frontend": {"port": 8600, "headless": False},
                "auth": {"default_admin_password": "admin"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("IT_ASSET_CONFIG_FILE", str(config_path))
    monkeypatch.setenv("IT_ASSET_BACKEND_PORT", "9200")

    settings = manage.load_runtime_settings(tmp_path)

    assert settings.backend_host == "0.0.0.0"
    assert settings.backend_port == 9200
    assert settings.frontend_port == 8600
    assert settings.frontend_headless is False
    assert settings.admin_password == "admin"


def test_get_running_pid_cleans_invalid_pid_file(tmp_path: Path) -> None:
    pid_file = tmp_path / "backend.pid"
    pid_file.write_text("not-a-number", encoding="ascii")

    assert manage.get_running_pid(pid_file) is None
    assert not pid_file.exists()


def test_terminate_process_stops_child() -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        assert manage.process_is_running(child.pid) is True
        manage.terminate_process(child.pid)
        child.wait(timeout=10)
        assert manage.process_is_running(child.pid) is False
    finally:
        if child.poll() is None:
            child.kill()
