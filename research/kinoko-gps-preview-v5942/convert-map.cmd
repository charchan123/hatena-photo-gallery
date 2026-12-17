@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
 python convert-map.py --gui
) else (
 py -3 convert-map.py --gui
)
pause
