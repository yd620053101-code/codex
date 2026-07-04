@echo off
chcp 65001 >nul
title Git Upload - PDF去红头工具

cd /d "%~dp0"

set GIT=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\git\cmd\git.exe
if not exist "%GIT%" set GIT=git
set REPO_URL=https://github.com/yd620053101-code/codex.git

echo ============================================
echo  上传 PDF去红头工具 到 GitHub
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

echo [3/6] 添加源文件...
"%GIT%" add .
echo   完成

echo [4/6] 待提交文件:
"%GIT%" status --short
echo.

echo [5/6] 提交...
"%GIT%" commit -m "PDF red header stamp removal tool - contour detection + white fill"
echo   完成

echo [6/6] 推送到 GitHub (HTTPS)...
"%GIT%" remote remove origin 2>nul
"%GIT%" remote add origin %REPO_URL%
echo.
echo   如果弹出登录窗口，请用浏览器授权。
echo   如果没有弹出窗口，请手动输入 GitHub 用户名和 Token。
echo   (Token 生成: GitHub Settings - Developer settings - Personal access tokens)
echo.
"%GIT%" push -u origin main 2>nul || "%GIT%" push -u origin master

if errorlevel 1 (
    echo.
    echo [提示] 推送失败。如果因认证问题，请在下方输入 Token:
    set /p TOKEN="  GitHub Token: "
    if not "!TOKEN!"=="" (
        "%GIT%" remote set-url origin https://yd620053101:!TOKEN!@github.com/yd620053101-code/codex.git
        "%GIT%" push -u origin main 2>nul || "%GIT%" push -u origin master
    )
)

echo.
echo ============================================
echo  完成！ https://github.com/yd620053101-code/codex
echo ============================================
pause