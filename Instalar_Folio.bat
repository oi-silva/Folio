@echo off
REM Double-click installer launcher for Folio — Plano de Estudos (Windows 11)
setlocal
set "SCRIPT_DIR=%~dp0"

set "PY_CMD="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
if not defined PY_CMD if exist "%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe"
if not defined PY_CMD if exist "%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe" set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe"
if not defined PY_CMD (where pyw.exe >nul 2>&1 && set "PY_CMD=pyw.exe")

if not defined PY_CMD (
  echo Python 3 nao encontrado no Windows. Instalando Python 3.12 automaticamente via winget...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" (
    set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
  )
  if not defined PY_CMD (where pyw.exe >nul 2>&1 && set "PY_CMD=pyw.exe")
  if not defined PY_CMD (
    echo Reinicie o terminal ou execute Instalar_Folio.bat novamente apos concluir a instalacao do Python.
    pause
    exit /b 1
  )
)

start "" "%PY_CMD%" "%SCRIPT_DIR%installer\install_gui.py"
