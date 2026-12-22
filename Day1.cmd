@echo off
setlocal
cd /d "%~dp0"
python -u day1.py --open
if errorlevel 1 echo See README.md for the offline replay or classic mode.
pause
