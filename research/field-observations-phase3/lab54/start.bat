@echo off
cd /d "%~dp0"
if exist "F:\KinokoGuideV7-Test\.venv\Scripts\python.exe" (
 "F:\KinokoGuideV7-Test\.venv\Scripts\python.exe" -X utf8 serve.py
) else (
 where py >nul 2>&1 && (py -3 -X utf8 serve.py) || python -X utf8 serve.py
)
pause
