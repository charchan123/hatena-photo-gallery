@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>&1
if errorlevel 1 (
  echo Python 3.10 or later is required. See PHOTO-SCAN-GUIDE.md.
  pause
  exit /b 1
)
py -3 "%~dp0photo_scan.py"
pause
