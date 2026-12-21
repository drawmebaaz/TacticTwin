@echo off
if not exist .venv\Scripts\python.exe (
 echo Run setup_windows.bat first.
 exit /b 1
)
.venv\Scripts\python.exe -m tactictwin demo --out data/demo
.venv\Scripts\python.exe -m tactictwin analyze --states data/demo/states.jsonl --index 20
.venv\Scripts\streamlit.exe run app.py
