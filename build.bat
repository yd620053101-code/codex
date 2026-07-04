@echo off
chcp 65001 >nul
title PDF红头红章去除工具 - 构建脚本

echo ============================================
echo  PDF红头红章去除工具 - EXE构建脚本
echo ============================================
echo.

set PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe

if not exist "%PYTHON%" (
    python --version >nul 2>&1
    if errorlevel 1 (
        echo [错误] 未检测到Python
        pause
        exit /b 1
    )
    set PYTHON=python
)

echo [1/3] 检查依赖...
%PYTHON% -c "import fitz,cv2,numpy,PIL,PyInstaller; print('All OK')"
if errorlevel 1 (
    echo [安装] 正在安装依赖（跳过SSL验证）...
    %PYTHON% -m pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org PyMuPDF opencv-python-headless numpy Pillow pyinstaller
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
)

echo [2/3] 构建EXE（需要2-3分钟）...
cd /d "%~dp0src"
%PYTHON% -m PyInstaller --onefile --windowed --name "PDF去红头工具" --clean --noconfirm --exclude-module pytest --collect-all fitz --collect-all cv2 --collect-all numpy --collect-all PIL main.py
if errorlevel 1 (
    echo [错误] 构建失败
    cd ..
    pause
    exit /b 1
)
cd ..

echo [3/3] 复制EXE到根目录...
copy /y "src\dist\PDF去红头工具.exe" "PDF去红头工具.exe"

echo.
echo ============================================
echo  构建完成！ EXE文件: PDF去红头工具.exe
echo ============================================
pause
