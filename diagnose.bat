@echo off
setlocal
cd /d "%~dp0"
if not exist "scripts\common.py" goto notextracted
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info<(3,10))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info<(3,10))" >nul 2>&1 && set "PY=python"
if not defined PY goto nopython
%PY% "scripts\doctor.py"
set "CODE=%ERRORLEVEL%"
echo.
pause
exit /b %CODE%
:notextracted
echo ERROR: Right-click the ZIP, choose "Extract All", then run this from the extracted folder.
pause
exit /b 1
:nopython
echo ERROR: Python 3.10 or newer was not found. Install it from https://www.python.org/downloads/
echo and tick "Add python.exe to PATH".
pause
exit /b 1
