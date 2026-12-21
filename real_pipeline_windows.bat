@echo off
setlocal
if not exist .venv\Scripts\python.exe (
 echo Run setup_windows.bat first
 exit /b 1
)
if not exist upstream\opendata\data\matches (
 echo Download real SkillCorner tracking with scripts\get_skillcorner_windows.ps1
 exit /b 2
)
.venv\Scripts\python.exe -m tactictwin import-corpus --root upstream\opendata --out data\skillcorner_corpus --strict
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m tactictwin benchmark --states data\skillcorner_corpus\states.jsonl --labels data\skillcorner_corpus\explicit_line_breaking_passes.csv --out outputs\real_benchmark
if errorlevel 1 (
 echo Benchmark needs sufficient well-aligned explicit pass labels in >=3 matches and both success/failure classes.
 exit /b 1
)
echo Benchmark metrics and calibration plot: outputs\real_benchmark
endlocal
