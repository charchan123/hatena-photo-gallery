@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python build-terrain-gui.py
) else (
  py -3 build-terrain-gui.py
)
pause
