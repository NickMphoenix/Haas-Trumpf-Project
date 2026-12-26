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
%PY% -m pip install --quiet python-can pyserial pyusb gs_usb libusb-package
echo.
echo Jhoinrch RH-02 PRO / CANable flashed with candleLight firmware: type candlelight, channel 0
echo Haas CB1 bus runs at 200000. Press Enter for the defaults.
echo Other adapters: pcan (PEAK, channel PCAN_USBBUS1). slcan firmware cannot do 200000.
echo.
set IF=candlelight
set /p IF=Adapter type [candlelight]: 
set CH=0
set /p CH=Channel [0]: 
set BR=200000
set /p BR=Bitrate [200000]: 
%PY% can_logger.py --interface %IF% --channel %CH% --bitrate %BR%
pause
