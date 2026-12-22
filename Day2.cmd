@echo off
setlocal
cd /d "%~dp0"
echo AgentArena Day 2
echo [1] Replay the recorded experiment offline
echo [2] Run 24 fresh episodes with the local Qwen3 model
echo [3] Run the no-model control experiment
choice /c 123 /n /m "Choose 1, 2 or 3: "
if errorlevel 3 goto control
if errorlevel 2 goto run
start "" "%~dp0AgentArena-Day2.html"
exit /b
:run
python -u day2.py --open
goto done
:control
python control.py
:done
pause
