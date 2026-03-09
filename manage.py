from __future__ import annotations

import argparse
import csv
import json
import os
import signal
import subprocess
import sys
import time
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent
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


@dataclass(frozen=True)
class RuntimeSettings:
    backend_host: str
    backend_port: int
    frontend_host: str
    frontend_port: int
    frontend_headless: bool
    frontend_usage_stats: bool
    database_url: str
    admin_username: str
    admin_password: str
    admin_display_name: str
    secret_key: str
    session_hours: int
    default_operator: str
    session_file: str
    api_base_url: str


@dataclass(frozen=True)
class ManagedProcess:
    name: str
    command: list[str]
    environment: dict[str, str]
    pid_file: Path
    stdout_log: Path
    stderr_log: Path


def deep_merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def config_path(project_root: Path = PROJECT_ROOT) -> Path:
    configured = os.getenv("IT_ASSET_CONFIG_FILE")
    if configured is None:
        return project_root / "system_config.json"

    configured_path = Path(configured)
    if configured_path.is_absolute():
        return configured_path
    return project_root / configured_path


def load_system_config(project_root: Path = PROJECT_ROOT) -> dict[str, Any]:
    path = config_path(project_root)
    config = deepcopy(DEFAULT_CONFIG)
    if not path.exists():
        return config

    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return config

    if isinstance(loaded, dict):
        return deep_merge_dict(config, loaded)
    return config


def config_value(config: dict[str, Any], *keys: str, default: Any = None) -> Any:
    value: Any = config
    for key in keys:
        if not isinstance(value, dict):
            return default
        value = value.get(key)
        if value is None:
            return default
    return value


def env_or_config(config: dict[str, Any], env_name: str, *keys: str, default: Any = None) -> Any:
    env_value = os.getenv(env_name)
    if env_value not in {None, ""}:
        return env_value
    return config_value(config, *keys, default=default)


def parse_bool(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def load_runtime_settings(project_root: Path = PROJECT_ROOT) -> RuntimeSettings:
    config = load_system_config(project_root)
    backend_host = str(env_or_config(config, "IT_ASSET_BACKEND_HOST", "backend", "host", default="127.0.0.1"))
    backend_port = int(env_or_config(config, "IT_ASSET_BACKEND_PORT", "backend", "port", default=8000))
    frontend_host = str(env_or_config(config, "IT_ASSET_FRONTEND_HOST", "frontend", "host", default="127.0.0.1"))
    frontend_port = int(env_or_config(config, "IT_ASSET_FRONTEND_PORT", "frontend", "port", default=8501))
    frontend_headless = parse_bool(
        env_or_config(config, "STREAMLIT_SERVER_HEADLESS", "frontend", "headless", default=True)
    )
    frontend_usage_stats = parse_bool(
        env_or_config(
            config,
            "STREAMLIT_BROWSER_GATHER_USAGE_STATS",
            "frontend",
            "gather_usage_stats",
            default=False,
        )
    )
    database_url = str(env_or_config(config, "DATABASE_URL", "database", "url", default="sqlite:///./data/it_assets.db"))
    admin_username = str(
        env_or_config(config, "IT_ASSET_ADMIN_USERNAME", "auth", "default_admin_username", default="admin")
    )
    admin_password = str(
        env_or_config(config, "IT_ASSET_ADMIN_PASSWORD", "auth", "default_admin_password", default="admin")
    )
    admin_display_name = str(
        env_or_config(config, "IT_ASSET_ADMIN_DISPLAY_NAME", "auth", "default_admin_display_name", default="系统管理员")
    )
    secret_key = str(
        env_or_config(config, "IT_ASSET_SECRET_KEY", "auth", "secret_key", default="CHANGE_ME_IN_LOCAL_CONFIG")
    )
    session_hours = int(env_or_config(config, "IT_ASSET_SESSION_HOURS", "auth", "session_hours", default=168))
    default_operator = str(env_or_config(config, "IT_ASSET_OPERATOR", "app", "default_operator", default="管理员"))
    session_file = str(
        env_or_config(config, "IT_ASSET_SESSION_FILE", "app", "session_file", default="data/streamlit_session.json")
    )
    api_base_url = str(os.getenv("IT_ASSET_API_URL", f"http://{backend_host}:{backend_port}/api"))

    return RuntimeSettings(
        backend_host=backend_host,
        backend_port=backend_port,
        frontend_host=frontend_host,
        frontend_port=frontend_port,
        frontend_headless=frontend_headless,
        frontend_usage_stats=frontend_usage_stats,
        database_url=database_url,
        admin_username=admin_username,
        admin_password=admin_password,
        admin_display_name=admin_display_name,
        secret_key=secret_key,
        session_hours=session_hours,
        default_operator=default_operator,
        session_file=session_file,
        api_base_url=api_base_url,
    )


def venv_python(project_root: Path = PROJECT_ROOT) -> Path:
    if os.name == "nt":
        return project_root / ".venv" / "Scripts" / "python.exe"
    return project_root / ".venv" / "bin" / "python"


def resolve_python(project_root: Path = PROJECT_ROOT, *, require_venv: bool = False) -> str:
    venv_executable = venv_python(project_root)
    if venv_executable.exists():
        return str(venv_executable)
    if require_venv:
        raise SystemExit("Missing virtual environment. Run `python manage.py install` first.")
    return sys.executable


def ensure_virtualenv(project_root: Path = PROJECT_ROOT) -> Path:
    executable = venv_python(project_root)
    if executable.exists():
        return executable

    print("Creating virtual environment...")
    subprocess.run([sys.executable, "-m", "venv", ".venv"], cwd=project_root, check=True)
    return executable


def build_shared_environment(settings: RuntimeSettings) -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "DATABASE_URL": settings.database_url,
            "IT_ASSET_ADMIN_USERNAME": settings.admin_username,
            "IT_ASSET_ADMIN_PASSWORD": settings.admin_password,
            "IT_ASSET_ADMIN_DISPLAY_NAME": settings.admin_display_name,
            "IT_ASSET_SECRET_KEY": settings.secret_key,
            "IT_ASSET_SESSION_HOURS": str(settings.session_hours),
            "IT_ASSET_OPERATOR": settings.default_operator,
            "IT_ASSET_SESSION_FILE": settings.session_file,
            "IT_ASSET_API_URL": settings.api_base_url,
        }
    )
    return environment


def build_managed_processes(project_root: Path = PROJECT_ROOT, *, require_venv: bool = True) -> dict[str, ManagedProcess]:
    settings = load_runtime_settings(project_root)
    python_executable = resolve_python(project_root, require_venv=require_venv)
    logs_dir = project_root / "logs"

    shared_environment = build_shared_environment(settings)
    frontend_environment = shared_environment.copy()
    frontend_environment.update(
        {
            "STREAMLIT_BROWSER_GATHER_USAGE_STATS": str(settings.frontend_usage_stats).lower(),
            "STREAMLIT_SERVER_HEADLESS": str(settings.frontend_headless).lower(),
        }
    )

    return {
        "backend": ManagedProcess(
            name="backend",
            command=[
                python_executable,
                "-m",
                "uvicorn",
                "backend.app.main:app",
                "--host",
                settings.backend_host,
                "--port",
                str(settings.backend_port),
            ],
            environment=shared_environment,
            pid_file=logs_dir / "backend.pid",
            stdout_log=logs_dir / "backend.out.log",
            stderr_log=logs_dir / "backend.err.log",
        ),
        "frontend": ManagedProcess(
            name="frontend",
            command=[
                python_executable,
                "-m",
                "streamlit",
                "run",
                "frontend/streamlit_app.py",
                "--server.address",
                settings.frontend_host,
                "--server.port",
                str(settings.frontend_port),
            ],
            environment=frontend_environment,
            pid_file=logs_dir / "frontend.pid",
            stdout_log=logs_dir / "frontend.out.log",
            stderr_log=logs_dir / "frontend.err.log",
        ),
    }


def process_is_running(process_id: int) -> bool:
    if process_id <= 0:
        return False
    if os.name == "nt":
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {process_id}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            check=False,
        )
        for row in csv.reader(result.stdout.splitlines()):
            if len(row) > 1 and row[1].strip() == str(process_id):
                return True
        return False
    try:
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def get_running_pid(pid_file: Path) -> int | None:
    if not pid_file.exists():
        return None

    try:
        first_line = pid_file.read_text(encoding="ascii").splitlines()[0].strip()
        process_id = int(first_line)
    except (IndexError, OSError, ValueError):
        pid_file.unlink(missing_ok=True)
        return None

    if process_is_running(process_id):
        return process_id

    pid_file.unlink(missing_ok=True)
    return None


def start_managed_process(process: ManagedProcess) -> None:
    running_pid = get_running_pid(process.pid_file)
    if running_pid is not None:
        print(f"{process.name} is already running (PID: {running_pid}).")
        return

    process.pid_file.parent.mkdir(parents=True, exist_ok=True)
    process.stdout_log.parent.mkdir(parents=True, exist_ok=True)

    with process.stdout_log.open("ab") as stdout_handle, process.stderr_log.open("ab") as stderr_handle:
        popen_kwargs: dict[str, Any] = {
            "cwd": PROJECT_ROOT,
            "env": process.environment,
            "stdin": subprocess.DEVNULL,
            "stdout": stdout_handle,
            "stderr": stderr_handle,
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = (
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                | getattr(subprocess, "CREATE_NO_WINDOW", 0)
                | getattr(subprocess, "DETACHED_PROCESS", 0)
            )
        else:
            popen_kwargs["start_new_session"] = True

        child = subprocess.Popen(process.command, **popen_kwargs)

    process.pid_file.write_text(str(child.pid), encoding="ascii")
    print(f"Started {process.name} (PID: {child.pid}).")


def terminate_process(process_id: int) -> None:
    try:
        os.kill(process_id, signal.SIGTERM)
    except ProcessLookupError:
        return
    except PermissionError:
        return

    for _ in range(20):
        if not process_is_running(process_id):
            return
        time.sleep(0.25)

    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(process_id), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    elif hasattr(signal, "SIGKILL"):
        try:
            os.kill(process_id, signal.SIGKILL)
        except ProcessLookupError:
            return

    for _ in range(20):
        if not process_is_running(process_id):
            return
        time.sleep(0.25)


def stop_managed_process(process: ManagedProcess) -> None:
    running_pid = get_running_pid(process.pid_file)
    if running_pid is None:
        print(f"{process.name}: stopped")
        return

    terminate_process(running_pid)
    process.pid_file.unlink(missing_ok=True)
    print(f"Stopped {process.name}.")


def print_process_status(process: ManagedProcess) -> None:
    running_pid = get_running_pid(process.pid_file)
    if running_pid is None:
        print(f"{process.name}: stopped")
        return
    print(f"{process.name}: running (PID: {running_pid})")


def run_foreground_backend(project_root: Path = PROJECT_ROOT) -> int:
    process = build_managed_processes(project_root)["backend"]
    return subprocess.run(process.command, cwd=project_root, env=process.environment, check=False).returncode


def run_foreground_frontend(project_root: Path = PROJECT_ROOT) -> int:
    process = build_managed_processes(project_root)["frontend"]
    return subprocess.run(process.command, cwd=project_root, env=process.environment, check=False).returncode


def run_tool_command(args: list[str], *, require_venv: bool = True) -> int:
    python_executable = resolve_python(PROJECT_ROOT, require_venv=require_venv)
    return subprocess.run([python_executable, *args], cwd=PROJECT_ROOT, check=False).returncode


def install_dependencies() -> int:
    python_executable = ensure_virtualenv(PROJECT_ROOT)
    return subprocess.run(
        [str(python_executable), "-m", "pip", "install", "--upgrade", "pip"],
        cwd=PROJECT_ROOT,
        check=False,
    ).returncode or subprocess.run(
        [str(python_executable), "-m", "pip", "install", "-r", "requirements-dev.txt"],
        cwd=PROJECT_ROOT,
        check=False,
    ).returncode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AssetFlow Desk development manager")
    subparsers = parser.add_subparsers(dest="command", required=True)

    install_parser = subparsers.add_parser("install", help="Create .venv if needed and install dev dependencies")
    install_parser.set_defaults(handler=lambda _args: install_dependencies())

    for command_name, help_text in {
        "start": "Start managed background services",
        "stop": "Stop managed background services",
        "status": "Show managed service status",
    }.items():
        subparser = subparsers.add_parser(command_name, help=help_text)
        subparser.add_argument("service", nargs="?", choices=["all", "backend", "frontend"], default="all")

    backend_parser = subparsers.add_parser("run-backend", help="Run backend in foreground")
    backend_parser.set_defaults(handler=lambda _args: run_foreground_backend())

    frontend_parser = subparsers.add_parser("run-frontend", help="Run frontend in foreground")
    frontend_parser.set_defaults(handler=lambda _args: run_foreground_frontend())

    lint_parser = subparsers.add_parser("lint", help="Run Ruff")
    lint_parser.set_defaults(handler=lambda _args: run_tool_command(["-m", "ruff", "check", "backend", "frontend", "tests", "manage.py"]))

    test_parser = subparsers.add_parser("test", help="Run pytest")
    test_parser.set_defaults(handler=lambda _args: run_tool_command(["-m", "pytest"]))

    compile_parser = subparsers.add_parser("compile", help="Compile Python sources")
    compile_parser.set_defaults(handler=lambda _args: run_tool_command(["-m", "compileall", "backend", "frontend", "manage.py"]))

    check_parser = subparsers.add_parser("check", help="Run compile, lint, and tests")
    check_parser.set_defaults(handler=lambda _args: 0)

    return parser


def handle_service_command(command: str, service: str) -> int:
    processes = (
        build_managed_processes(PROJECT_ROOT, require_venv=True)
        if command == "start"
        else build_managed_processes(PROJECT_ROOT, require_venv=False)
    )
    selected = [processes["backend"], processes["frontend"]] if service == "all" else [processes[service]]

    for process in selected:
        if command == "start":
            start_managed_process(process)
        elif command == "stop":
            stop_managed_process(process)
        else:
            print_process_status(process)
    return 0


def run_check() -> int:
    commands = [
        ["-m", "compileall", "backend", "frontend", "manage.py"],
        ["-m", "ruff", "check", "backend", "frontend", "tests", "manage.py"],
        ["-m", "pytest"],
    ]
    python_executable = resolve_python(PROJECT_ROOT, require_venv=True)
    for command in commands:
        completed = subprocess.run([python_executable, *command], cwd=PROJECT_ROOT, check=False)
        if completed.returncode != 0:
            return completed.returncode
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command in {"start", "stop", "status"}:
        return handle_service_command(args.command, args.service)
    if args.command == "check":
        return run_check()
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
