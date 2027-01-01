@echo off
setlocal
set "PYTHONIOENCODING=utf-8"
chcp 65001 >nul
if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Bitte zuerst SETUP.bat ausfuehren. / Please run SETUP.bat first.
    pause
    exit /b 1
)
rem Started by the game nobody looks at this window, and Steam would show the game as running until it is closed.
"%~dp0.venv\Scripts\python.exe" "%~dp0archie_core.py" %*
if errorlevel 1 if not "%~1"=="--with-game" pause
