#!/bin/bash

echo "==================================="
echo "测试看板系统启动脚本"
echo "==================================="

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 Python3，请先安装 Python 3.8+"
    exit 1
fi

# 进入backend目录
cd backend

# 检查依赖
echo "检查依赖..."
pip install -r requirements.txt

# 初始化数据库
echo ""
echo "是否需要初始化数据库和创建演示数据? (y/n)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
    echo "初始化数据库..."
    python init_db.py
fi

# 启动应用
echo ""
echo "启动应用..."
echo "访问地址："
echo "  - 规格点管理: http://localhost:5000/"
echo "  - 统计看板: http://localhost:5000/dashboard"
echo "  - NG分析: http://localhost:5000/ng-analysis"
echo ""
python app.py
