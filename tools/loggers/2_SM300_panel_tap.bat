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
echo Passive tap of the SM300 DB9 (controller ^<-^> operator panel), 9600 8N1.
echo Nothing is sent. One adapter = one direction; give two ports for both.
set /p P1=COM port tapping the CONTROLLER's TX line (e.g. COM3): 
set /p P2=COM port tapping the PANEL's TX line (Enter to skip): 
if "%P2%"=="" (
  %PY% serial_logger.py %P1%:ctrl --baud 9600 --label sm300
) else (
  %PY% serial_logger.py %P1%:ctrl %P2%:panel --baud 9600 --label sm300
)
pause
