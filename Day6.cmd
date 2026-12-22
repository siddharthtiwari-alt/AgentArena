@echo off
cd /d "%~dp0"
python day6.py
if errorlevel 1 (
 pause
 exit /b 1
)
start "" "%~dp0AgentArena-Day6.html"
