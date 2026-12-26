@echo off
cd /d "%~dp0"
set PY=
where python >nul 2>nul && python -c "import sys" >nul 2>nul && set PY=python
if "%PY%"=="" where py >nul 2>nul && set PY=py
if "%PY%"=="" (
  echo Python was not found. Install it from python.org and tick "Add Python to PATH".
  pause
  exit /b
)
%PY% -m pip install --quiet pyserial
set /p PORT=CB1 service port COM number (e.g. COM3): 
echo.
echo Power up the CB1 now. When the boot text appears, press Ctrl-V then Enter
echo for the HAAS^> test menu. Ctrl-] quits. Everything is logged.
echo.
%PY% serial_logger.py %PORT%:cb1 --baud 2400 --label cb1 --interactive
pause
