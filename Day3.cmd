@echo off
setlocal
cd /d "%~dp0"
echo AgentArena Day 3 - fictional trips only
echo [1] Open recorded comparison
echo [2] Play as the agent
echo [3] Run Qwen3 and the rules baseline again
echo [4] Run only the rules baseline
choice /c 1234 /n /m "Choose 1, 2, 3 or 4: "
if errorlevel 4 goto rules
if errorlevel 3 goto model
if errorlevel 2 goto play
start "" "%~dp0AgentArena-Day3.html"
exit /b
:rules
python -u day3.py --rules --open
goto done
:play
python play_trip.py
goto done
:model
python -u day3.py --open
:done
pause
