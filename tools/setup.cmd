@echo off
echo Downloading arduino-cli from downloads.arduino.cc ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Windows_64bit.zip -OutFile tools/cli.zip"
if errorlevel 1 exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Force tools/cli.zip tools/windows"
if errorlevel 1 exit /b 1
del "tools/cli.zip"
echo Installing the AVR core, a large download ...
"tools/windows/arduino-cli.exe" core update-index
if errorlevel 1 exit /b 1
"tools/windows/arduino-cli.exe" core install arduino:avr
if errorlevel 1 exit /b 1
echo Setup finished.
