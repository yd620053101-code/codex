@echo off
chcp 65001 >nul
title PDF????????

set PYTHON=C:\Users\administer\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe

:: ????
%PYTHON% -c "import fitz, cv2, numpy" >nul 2>&1
if errorlevel 1 (
    echo ????????...
    %PYTHON% -m pip install -r "%~dp0requirements.txt"
    echo.
)

cd /d "%~dp0src"
%PYTHON% main.py
pause
