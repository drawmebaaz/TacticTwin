@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Missing .venv. Run setup_windows.bat first.
 exit /b 1
)
where nvidia-smi >nul 2>&1
if errorlevel 1 (
 echo NVIDIA driver is not available. Please install/update the driver first.
 exit /b 1
)
echo This optional action downloads and REPLACES PyTorch packages in this environment.
echo CUDA 12.8 wheels are hosted by the official PyTorch index. Requires a compatible NVIDIA driver.
echo If your driver is older, choose the right CUDA version at https://pytorch.org/get-started/locally/
set /p ANSWER=Install official CUDA PyTorch wheels now? [y/N]: 
if /I not "%ANSWER%"=="y" exit /b 0
.venv\Scripts\python.exe -m pip install --upgrade torch torchvision --index-url https://download.pytorch.org/whl/cu128
if errorlevel 1 (
 echo GPU PyTorch installation failed. See https://pytorch.org/get-started/locally/
 exit /b 1
)
.venv\Scripts\python.exe -c "import torch,sys; print('Torch:',torch.__version__,'CUDA:',torch.version.cuda,'available:',torch.cuda.is_available());sys.exit(0 if torch.cuda.is_available() else 2)"
if errorlevel 1 (
 echo CUDA still unavailable. Update NVIDIA driver or select matching PyTorch CUDA build.
 exit /b 1
)
echo Restart TacticTwin with .\launch_windows.bat
endlocal
