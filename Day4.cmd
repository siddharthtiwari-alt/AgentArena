@echo off
setlocal
cd /d "%~dp0"
echo AgentArena Day 4 - simulated trips, no bookings
echo [1] Explore the offline results
echo [2] Test a trip with the local Qwen3 model
echo [3] Re-run all nine local cases
echo [4] Run the test suite without a model
choice /c 1234 /m "Choose" /n
if errorlevel 4 goto tests
if errorlevel 3 goto fresh
if errorlevel 2 goto custom
start "" "%~dp0AgentArena-Day4.html"
exit /b
:custom
python -u day4.py --custom --open
goto done
:fresh
python -u day4.py --open
goto done
:tests
python -m unittest -v
:done
pause
