@echo off
setlocal
cd /d "%~dp0"
if not exist "scripts\common.py" goto notextracted
if not exist "backend\.venv\Scripts\python.exe" goto nosetup
cd backend
".venv\Scripts\python.exe" -m app.backup restore
set "CODE=%ERRORLEVEL%"
echo.
pause
exit /b %CODE%
:notextracted
echo ERROR: Right-click the ZIP, choose "Extract All", then run this from the extracted folder.
pause
exit /b 1
:nosetup
echo ERROR: Run start_learnloop.bat once first.
pause
exit /b 1
