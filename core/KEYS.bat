@echo off
setlocal
title A.R.C.H.I.E. Keys
set "PYTHONIOENCODING=utf-8"
chcp 65001 >nul
if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Bitte zuerst SETUP.bat ausfuehren. / Please run SETUP.bat first.
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0hotkeys.py"
pause
