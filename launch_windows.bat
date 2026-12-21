@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Python virtual environment not found.
  echo Run setup_windows.bat to install or apply this patch inside your previous working TacticTwin folder.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import fastapi,uvicorn,multipart" >nul 2>&1
if errorlevel 1 (
  echo Installing website dependencies once...
  .venv\Scripts\python.exe -m pip install "fastapi>=0.110,<1" "uvicorn>=0.27,<1" "python-multipart>=0.0.9"
  if errorlevel 1 (echo Install failed & pause & exit /b 1)
)
echo Starting TacticTwin website locally...
.venv\Scripts\python.exe -m webapp.launcher
pause
