@echo off
chcp 65001 >nul
title Git Upload - PDF去红头工具

cd /d "%~dp0"

set GIT=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\git\cmd\git.exe
if not exist "%GIT%" set GIT=git

echo ============================================
echo  上传 PDF红头去除工具 到 GitHub
echo ============================================
echo.

echo [1/6] 初始化 Git 仓库...
if not exist ".git" (
    "%GIT%" init
    echo   完成
) else (
    echo   已存在，跳过
)

echo [2/6] 配置用户信息...
"%GIT%" config user.name "yd620053101"
"%GIT%" config user.email "yd620053101@users.noreply.github.com"
echo   完成

echo [3/6] 添加源文件（排除EXE和构建文件）...
"%GIT%" add .
echo   完成

echo [4/6] 当前待提交文件:
"%GIT%" status --short
echo.

echo [5/6] 提交...
"%GIT%" commit -m "PDF去红头工具 - contour detection + white fill removal"
echo   完成

echo [6/6] 推送到 GitHub...
"%GIT%" remote remove origin 2>nul
"%GIT%" remote add origin git@github.com:yd620053101-code/codex.git
"%GIT%" push -u origin main 2>nul || "%GIT%" push -u origin master

if errorlevel 1 (
    echo.
    echo [注意] SSH推送失败，尝试HTTPS方式...
    "%GIT%" remote remove origin 2>nul
    "%GIT%" remote add origin https://github.com/yd620053101-code/codex.git
    "%GIT%" push -u origin main 2>nul || "%GIT%" push -u origin master
)

echo.
echo ============================================
echo  上传完成！
echo  https://github.com/yd620053101-code/codex
echo ============================================
pause