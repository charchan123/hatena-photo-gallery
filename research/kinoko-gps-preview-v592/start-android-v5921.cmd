@echo off
setlocal
cd /d "%~dp0"
where node.exe >nul 2>&1 || (echo Node.js is required. See ANDROID-TEST-CHECKLIST-v5921.md & pause & exit /b 1)
node.exe "%~dp0serve-local-v5921.mjs" --android
pause
