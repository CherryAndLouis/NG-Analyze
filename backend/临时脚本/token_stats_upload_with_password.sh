#!/bin/bash
# Token使用统计生成与FTP上传脚本（带密码自动输入）
# 每天早上8点运行，生成昨天的统计并上传到FTP

# 配置
SCRIPT_DIR="/home/h25380/aixcoder-GPU-newapi/newapi-query"
OUTPUT_DIR="${SCRIPT_DIR}/docker-output"
FTP_HOST="10.141.228.14"
FTP_PORT="21"
FTP_USER="ftp-comware1"
FTP_PASS="QRfAjn"
FTP_DIR="/data-in/l18630"

# sudo密码（请替换为实际密码）
SUDO_PASSWORD="hml1234..."

# 计算昨天的日期
YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)

echo "========================================"
echo "Token使用统计每日任务"
echo "========================================"
echo "时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "统计日期: ${YESTERDAY}"
echo ""

# 1. 运行统计脚本生成Excel（使用expect自动输入密码）
cd ${SCRIPT_DIR}
echo "[1/2] 生成统计Excel..."

# 使用expect自动处理sudo密码
expect -c "
spawn ./manage.sh stats ${YESTERDAY}
expect {
    \"Password:\" {
        send \"${SUDO_PASSWORD}\r\"
        exp_continue
    }
    \"password for\" {
        send \"${SUDO_PASSWORD}\r\"
        exp_continue
    }
    eof
}
"

# 查找生成的Excel文件（最新的）
LATEST_FILE=$(ls -t ${OUTPUT_DIR}/usage_stats_*.xlsx 2>/dev/null | head -1)

if [ -z "$LATEST_FILE" ]; then
    echo "❌ 未找到生成的Excel文件"
    exit 1
fi

echo "✅ Excel文件: ${LATEST_FILE}"
echo ""

# 2. 上传到FTP服务器
echo "[2/2] 上传到FTP服务器..."

ftp -n ${FTP_HOST} << EOF
user ${FTP_USER} ${FTP_PASS}
binary
cd ${FTP_DIR}
put ${LATEST_FILE}
quit
EOF

if [ $? -eq 0 ]; then
    echo "✅ FTP上传成功"
    echo "   文件: $(basename ${LATEST_FILE})"
    echo "   目标: ${FTP_HOST}:${FTP_DIR}"
else
    echo "❌ FTP上传失败"
    exit 1
fi

echo ""
echo "========================================"
echo "任务完成: $(date '+%Y-%m-%d %H:%M:%S')"
echo "========================================"