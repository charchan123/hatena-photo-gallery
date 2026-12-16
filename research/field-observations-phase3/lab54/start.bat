@echo off
cd /d "%~dp0"
if exist "F:\KinokoGuideV7-Test\.venv\Scripts\python.exe" (
 "F:\KinokoGuideV7-Test\.venv\Scripts\python.exe" -X utf8 serve.py
) else (
 where py >nul 2>&1
 if errorlevel 1 (python -X utf8 serve.py) else (py -3 -X utf8 serve.py)
)
pause
