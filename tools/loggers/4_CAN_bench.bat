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
echo HL CAN bench - status page opens in your browser (http://127.0.0.1:8088)
echo   1 = monitor   listen-only, safe on the real machine
echo   2 = simulate  acts as the power supply - BENCH ONLY, CB1 + adapter, no supply
echo   3 = demo      no adapter, fake traffic to try the page
echo.
set M=1
set /p M=Choose [1]:
if "%M%"=="2" (%PY% hl_can_bench.py --mode simulate) else if "%M%"=="3" (%PY% hl_can_bench.py --demo) else (%PY% hl_can_bench.py --mode monitor)
pause
