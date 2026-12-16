@echo off
cd /d "%~dp0"
where node >nul 2>&1 || (echo Node.js 24 required. & pause & exit /b 1)
node -e "process.exit(Number(process.versions.node.split('.')[0])>=24?0:1)" || (echo Node.js 24 required. & pause & exit /b 1)
set INIT=
if exist "%USERPROFILE%\.kinoko-56-test" goto run
choice /C YN /M "No registry. First use ONLY? If lost, choose N and restore"
if errorlevel 2 exit /b 1
set INIT=--init
:run
start "" /b powershell -NoProfile -Command "Start-Sleep 2; Start-Process 'http://127.0.0.1:8756/'"
node serve.mjs %INIT%
pause
