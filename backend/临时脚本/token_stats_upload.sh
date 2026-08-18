#!/bin/bash
# Token使用统计生成与FTP上传脚本
# 每天早上8点运行，生成昨天和当月累计的统计并上传到FTP

# 配置
SCRIPT_DIR="/home/h25380/aixcoder-GPU-newapi/newapi-query"
OUTPUT_DIR="${SCRIPT_DIR}/docker-output"
FTP_HOST="10.141.228.14"
FTP_PORT="21"
FTP_USER="ftp-comware1"
FTP_PASS="QRfAjn"
FTP_DIR="data-in/l18630"

# 计算日期
YESTERDAY=$(date -d "yesterday" +%Y-%m-%d)
MONTH_START=$(date -d "${YESTERDAY}" +%Y-%m-01)  # 当月第一天
CURRENT_MONTH=$(date -d "${YESTERDAY}" +%Y-%m)    # 当月月份，如 2026-05

echo "========================================"
echo "Token使用统计每日任务"
echo "========================================"
echo "时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "统计日期: ${YESTERDAY}"
echo "当月累计: ${MONTH_START} ~ ${YESTERDAY}"
echo ""

cd ${SCRIPT_DIR}

# ============================================
# 1. 生成昨天的统计报告
# ============================================
echo "[1/3] 生成昨天的统计Excel..."
./manage.sh stats-range ${YESTERDAY} ${YESTERDAY}

# 查找生成的Excel文件
YESTERDAY_FILE=$(ls -t ${OUTPUT_DIR}/usage_stats_*.xlsx | head -1)

if [ -z "$YESTERDAY_FILE" ]; then
    echo "❌ 未找到昨天的Excel文件"
    exit 1
fi

# 检查文件权限
if [ ! -r "$YESTERDAY_FILE" ]; then
    chmod 644 ${YESTERDAY_FILE}
fi

echo "✅ 昨天报告: ${YESTERDAY_FILE}"
ls -la ${YESTERDAY_FILE}

# ============================================
# 2. 生成当月累计统计报告
# ============================================
echo ""
echo "[2/3] 生成当月累计统计Excel..."
echo "   时间范围: ${MONTH_START} ~ ${YESTERDAY}"
./manage.sh stats-range ${MONTH_START} ${YESTERDAY}

# 查找生成的当月累计Excel文件（应该是最新的）
MONTH_FILE=$(ls -t ${OUTPUT_DIR}/usage_stats_*.xlsx | head -1)

if [ -z "$MONTH_FILE" ]; then
    echo "❌ 未找到当月累计Excel文件"
    exit 1
fi

# 检查文件权限
if [ ! -r "$MONTH_FILE" ]; then
    chmod 644 ${MONTH_FILE}
fi

echo "✅ 当月累计报告: ${MONTH_FILE}"
ls -la ${MONTH_FILE}

# ============================================
# 3. 重命名并上传到FTP
# ============================================
echo ""
echo "[3/3] 上传到FTP服务器..."

# 构造标准文件名
YESTERDAY_FILENAME="usage_stats_daily_${YESTERDAY}.xlsx"
MONTH_FILENAME="usage_stats_monthly_${CURRENT_MONTH}.xlsx"

# 复制到临时目录并重命名
TMP_YESTERDAY=/tmp/${YESTERDAY_FILENAME}
TMP_MONTH=/tmp/${MONTH_FILENAME}

echo "   复制并重命名..."
cp ${YESTERDAY_FILE} ${TMP_YESTERDAY}
cp ${MONTH_FILE} ${TMP_MONTH}
chmod 644 ${TMP_YESTERDAY}
chmod 644 ${TMP_MONTH}

# 上传昨天的报告
echo "   上传昨天报告: ${YESTERDAY_FILENAME}"
FTP_LOG1=/tmp/ftp_upload_daily.log
ftp -n ${FTP_HOST} << FTPCMD1 > ${FTP_LOG1} 2>&1
user ${FTP_USER} ${FTP_PASS}
binary
mkdir data-in
mkdir ${FTP_DIR}
cd ${FTP_DIR}
put ${TMP_YESTERDAY} ${YESTERDAY_FILENAME}
quit
FTPCMD1

if grep -q "226 Transfer complete" ${FTP_LOG1} || grep -q "${YESTERDAY_FILENAME}" ${FTP_LOG1}; then
    echo "   ✅ 昨天报告上传成功"
else
    echo "   ❌ 昨天报告上传失败"
    cat ${FTP_LOG1}
fi

# 上传当月累计报告
echo "   上传当月累计报告: ${MONTH_FILENAME}"
FTP_LOG2=/tmp/ftp_upload_monthly.log
ftp -n ${FTP_HOST} << FTPCMD2 > ${FTP_LOG2} 2>&1
user ${FTP_USER} ${FTP_PASS}
binary
cd ${FTP_DIR}
put ${TMP_MONTH} ${MONTH_FILENAME}
quit
FTPCMD2

if grep -q "226 Transfer complete" ${FTP_LOG2} || grep -q "${MONTH_FILENAME}" ${FTP_LOG2}; then
    echo "   ✅ 当月累计报告上传成功"
else
    echo "   ❌ 当月累计报告上传失败"
    cat ${FTP_LOG2}
fi

echo ""
echo "========================================"
echo "任务完成: $(date '+%Y-%m-%d %H:%M:%S')"
echo "========================================"
echo "已上传文件:"
echo "  - ${FTP_HOST}:${FTP_DIR}/${YESTERDAY_FILENAME} (昨天)"
echo "  - ${FTP_HOST}:${FTP_DIR}/${MONTH_FILENAME} (当月累计)"