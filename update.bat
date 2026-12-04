@echo off
cd /d "%~dp0"
echo Stop the organizer and back up your data before updating.
pause
git pull --ff-only origin develop
if errorlevel 1 (pause & exit /b 1)
call setup.bat
