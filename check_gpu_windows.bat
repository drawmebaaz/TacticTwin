@echo off
cd /d "%~dp0"
echo ===== NVIDIA GPU detection =====
where nvidia-smi >nul 2>&1
if errorlevel 1 (
  echo nvidia-smi was not found. Update your NVIDIA laptop GPU drivers.
) else (
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
)
echo.
echo ===== PyTorch used by TacticTwin =====
if not exist ".venv\Scripts\python.exe" (
  echo No virtual environment found. Run setup_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import torch; print('torch:',torch.__version__);print('CUDA wheel:',torch.version.cuda);print('CUDA enabled:',torch.cuda.is_available());print('GPU:',torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'UNAVAILABLE')"
echo.
echo If CUDA enabled says False, TacticTwin runs YOLO on CPU.
echo The official Windows CUDA PyTorch install guide is:
echo https://pytorch.org/get-started/locally/
pause
