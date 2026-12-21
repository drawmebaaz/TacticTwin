@echo off
setlocal
if not exist .venv\Scripts\python.exe (
  echo Missing .venv. Run setup_windows.bat first.
  exit /b 1
)
if "%~1"=="" (
  echo Usage: benchmark_performance_windows.bat input_videos\match.mp4
  exit /b 1
)
.venv\Scripts\python.exe scripts\benchmark_async_encoding.py --source "%~1" --frames 120 --device auto
if errorlevel 1 exit /b 1
echo Benchmark saved to outputs\encoder_benchmark\report.json
