@echo off
setlocal
cd /d "%~dp0"
echo Public regions only. 1 Chubu / 2 Kansai / 3 Shikoku
choice /c 123
set "region=chubu"
if errorlevel 2 set "region=kansai"
if errorlevel 3 set "region=shikoku"
echo 1 Verify offline / 2 Download public sources / 3 Build offline
choice /c 123
set "mode=check"
if errorlevel 2 set "mode=fetch"
if errorlevel 3 set "mode=build"
py -3 prepare.py %region% %mode%
if errorlevel 1 echo Stopped. Check inputs and free disk space.
pause
