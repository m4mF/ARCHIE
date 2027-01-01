@echo off
setlocal
title A.R.C.H.I.E. Setup
rem A mod manager or another Python may have set these.
set "PYTHONHOME="
set "PYTHONPATH="
rem In the download everything else is in "files", in an installed A.R.C.H.I.E. it is next to this file.
set "SCRIPT=%~dp0files\setup.ps1"
if not exist "%SCRIPT%" set "SCRIPT=%~dp0setup.ps1"
if not exist "%SCRIPT%" (
    echo Bitte zuerst die ZIP-Datei entpacken, dann SETUP.bat im entpackten Ordner starten.
    echo Please extract the ZIP file first, then run SETUP.bat from the extracted folder.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" -Window
if errorlevel 1 pause
