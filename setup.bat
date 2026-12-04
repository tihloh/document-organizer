@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1 %*
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
