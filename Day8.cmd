@echo off
cd /d "%~dp0"
python day8.py
if errorlevel 1 (
 pause
 exit /b 1
)
start "" "%~dp0AgentArena-Day8.html"
