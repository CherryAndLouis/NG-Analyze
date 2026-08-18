@echo off
chcp 65001 >nul
echo ===================================
echo 测试看板系统启动脚本
echo ===================================

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

REM 进入backend目录
cd backend

REM 测试数据库连接
echo.
set /p test="是否测试数据库连接? (y/n): "
if /i "%test%"=="y" (
    echo 测试数据库连接...
    python test_connection.py
    echo.
    pause
)

REM 检查依赖
echo 检查依赖...
pip install -r requirements.txt

REM 初始化数据库
echo.
set /p init="是否需要初始化数据库和创建演示数据? (y/n): "
if /i "%init%"=="y" (
    echo 初始化数据库...
    python init_db.py
)

REM 启动应用
echo.
echo 启动应用...
echo 访问地址：
echo   - 规格点管理: http://localhost:5000/
echo   - 统计看板: http://localhost:5000/dashboard
echo   - NG分析: http://localhost:5000/ng-analysis
echo.
python app.py
pause
