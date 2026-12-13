@echo off
setlocal
cd /d "%~dp0"
set "PY=F:\KinokoGuideV7-Test\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
git fetch --no-tags origin refs/heads/gh-pages:refs/remotes/origin/gh-pages || goto failed
"%PY%" -X utf8 review54.py || goto failed
exit /b
:failed
echo Stopped. Check version and private input files. No approval was made.
pause
