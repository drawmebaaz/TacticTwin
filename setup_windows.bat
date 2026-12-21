@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto ready
for %%V in (3.11 3.12 3.10) do (
  py -%%V -c "import sys" >nul 2>&1
  if not errorlevel 1 (
    py -%%V -m venv .venv
    if errorlevel 1 goto failed
    goto ready
  )
)
python -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,12) else 1)" >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.11 with the Python launcher and run this file again.
  echo winget install --id Python.Python.3.11 --exact
  goto failed
)
python -m venv .venv
if errorlevel 1 goto failed
:ready
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -e ".[web,vision,test]"
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, cv2, ultralytics, webapp.server"
if errorlevel 1 goto failed
echo TacticTwin 2.0 is ready. Launch with launch_windows.bat
echo NVIDIA owners can check GPU support with check_gpu_windows.bat
if /i not "%~1"=="auto" pause
exit /b 0
:failed
echo Setup could not finish. See the error above.
pause
exit /b 1
