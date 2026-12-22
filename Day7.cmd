@echo off
cd /d "%~dp0"
python day7.py
if errorlevel 1 (
 pause
 exit /b 1
)
start "" "%~dp0AgentArena-Day7.html"
