@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Run setup_windows.bat first.
 exit /b 1
)
if not exist input_videos\match.mp4 (
 echo Copy a licensed local video to input_videos\match.mp4 first.
 exit /b 2
)
set DEVICE=cpu
.venv\Scripts\python.exe -c "import torch,sys;sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>&1
if not errorlevel 1 set DEVICE=0
echo TacticTwin video analysis device: %DEVICE%
if "%DEVICE%"=="cpu" echo WARNING: CUDA not available; run check_gpu_windows.bat for GPU diagnostics.
.venv\Scripts\python.exe -m tactictwin process-video --source input_videos\match.mp4 --output outputs\match_annotated.mp4 --model yolo11n.pt --device %DEVICE% --max-frames 300 --browser-ready --filter-classes
if errorlevel 1 exit /b 1
echo Video: outputs\match_annotated.mp4
echo CSV: outputs\match_annotated.csv
endlocal
