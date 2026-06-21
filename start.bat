@echo off
chcp 65001 >nul
title PRD测试用例生成器

echo.
echo ========================================
echo   PRD测试用例生成器 - 启动脚本
echo ========================================
echo.

:: 检查 Python
echo [1/3] 检查 Python 环境...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version 2^>^&1') do echo   %%i

:: 安装依赖
echo.
echo [2/3] 检查并安装依赖...
if exist "requirements.txt" (
    pip install -r requirements.txt -q
    if %errorlevel% neq 0 (
        echo [警告] 部分依赖安装失败，尝试继续...
    ) else (
        echo   依赖安装完成
    )
)

:: 创建目录
echo.
echo [3/3] 创建必要目录...
if not exist "uploads" mkdir uploads
if not exist "output" mkdir output
echo   目录就绪

:: 启动
echo.
echo ========================================
echo   正在启动服务...
echo   访问地址: http://localhost:5000
echo   按 Ctrl+C 停止服务
echo ========================================
echo.

python app.py

pause
