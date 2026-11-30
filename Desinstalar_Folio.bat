@echo off
REM Double-click uninstaller launcher for Folio — Plano de Estudos (Windows 11)
setlocal
set "SCRIPT_DIR=%~dp0"

set "PY_CMD=%SCRIPT_DIR%.venv-win\Scripts\pythonw.exe"
if not exist "%PY_CMD%" if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
if not exist "%PY_CMD%" set "PY_CMD=pyw.exe"

start "" "%PY_CMD%" "%SCRIPT_DIR%installer\uninstall_gui.py"
