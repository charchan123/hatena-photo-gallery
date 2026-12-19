@echo off
setlocal
cd /d "%~dp0"
where node >nul 2>&1
if errorlevel 1 (
 echo Node.js is required. Install supported LTS from https://nodejs.org/
 pause
 exit /b 1
)
echo PC-only loopback server. Keep open during first setup.
node serve-pwa.mjs
pause
