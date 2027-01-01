@echo off
setlocal
title A.R.C.H.I.E. Setup
rem The setup without a window, in case SETUP.bat does not work.
rem A mod manager or another Python may have set these.
set "PYTHONHOME="
set "PYTHONPATH="
if not exist "%~dp0setup.ps1" (
    echo Bitte zuerst die ZIP-Datei entpacken, dann SETUP.bat im entpackten Ordner starten.
    echo Please extract the ZIP file first, then run SETUP.bat from the extracted folder.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
pause
