@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto install
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, cv2, ultralytics, webapp.server" >nul 2>&1
if not errorlevel 1 goto run
:install
call "%~dp0setup_windows.bat" auto
if errorlevel 1 exit /b 1
:run
call "%~dp0launch_windows.bat"
