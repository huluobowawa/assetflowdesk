@echo off
set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"
powershell.exe -ExecutionPolicy Bypass -File "%SCRIPT_DIR%scripts_status_system.ps1"
