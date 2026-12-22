@echo off
setlocal
cd /d "%~dp0"
echo AgentArena Day 5 - simulated journeys
echo [1] Open both recorded experiments
echo [2] Run both experiments on the local CPU
echo [3] Print both scoreboards without loading Qwen3
echo [4] Test all five days
choice /c 1234 /n /m "Pick a number: "
if errorlevel 4 goto tests
if errorlevel 3 goto report
if errorlevel 2 goto fresh
start "" "%~dp0AgentArena-Day5.html"
exit /b
:fresh
python -u day5.py --open
goto end
:report
python day5.py --replay
goto end
:tests
python -m unittest -v
:end
pause
