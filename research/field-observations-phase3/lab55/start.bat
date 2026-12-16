@echo off
cd /d "%~dp0"
where node >nul 2>&1 || (echo Node.js 22+ required. & pause & exit /b 1)
start "" /b powershell -NoProfile -Command "Start-Sleep 2; Start-Process 'http://127.0.0.1:8755/'"
node serve.mjs
pause
