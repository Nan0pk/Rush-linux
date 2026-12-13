@echo off
setlocal
cd /d "%SystemRoot%\System32"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0livedev-windows.ps1" -Mode Menu
set "result=%errorlevel%"
pause
exit /b %result%
