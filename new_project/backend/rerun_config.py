"""
自动重跑服务配置文件

请填写以下配置信息以启用自动重跑功能
"""

# ============================================================================
# ITC API配置
# ============================================================================

# 提交任务API配置
# TODO: 请填写实际的API地址
ITC_SUBMIT_API_URL = "http://rdtest.h3c.com/kong/RdTestiTCExecutorService/task/submit"

# 请求参数配置
# TODO: 请根据实际API调整字段名
ITC_SUBMIT_PARAMS = {
    "script_paths_key": "scriptPaths",  # 脚本路径列表的字段名
    "task_type_key": "taskType",        # 任务类型字段名（可选）
    "priority_key": "priority"          # 优先级字段名（可选）
}

# 响应字段配置
# TODO: 请填写响应中任务ID的字段名
ITC_RESPONSE_TASK_ID_KEY = "taskId"  # 可能是: taskId, task_id, id 等

# ============================================================================
# 重跑服务配置
# ============================================================================

# 查询间隔（秒）
CHECK_INTERVAL = 300  # 5分钟

# 任务超时时间（秒）- 固定5小时，不管脚本数量
TASK_TIMEOUT = 18000  # 5小时 = 5 * 60 * 60

# 每个脚本超时时间（秒）- 已废弃，保留用于兼容性
TIMEOUT_PER_SCRIPT = 600  # 10分钟

# 基础超时时间（秒）- 已废弃，保留用于兼容性
BASE_TIMEOUT = 1800  # 30分钟

# 最大重试次数
MAX_RETRY_COUNT = 3

# 最大并发任务数
MAX_CONCURRENT_TASKS = 5

# 失败率阈值（0-1），只重跑失败率高于此值的脚本
MIN_FAIL_RATE = 0.5  # 50%

# ============================================================================
# 数据清理配置
# ============================================================================

# 执行记录保留天数
EXECUTION_KEEP_DAYS = 30  # 保留最近30天的执行记录

# 每个脚本最少保留记录数（即使超过保留天数）
MIN_RECORDS_PER_SCRIPT = 10  # 每个脚本至少保留10条记录

# 重跑任务保留天数
RERUN_TASK_KEEP_DAYS = 90  # 保留最近90天的重跑任务

# 是否启用自动清理
AUTO_CLEANUP_ENABLED = True  # True=启用自动清理, False=禁用

# 自动清理时间（每天凌晨4点）
AUTO_CLEANUP_HOUR = 4
AUTO_CLEANUP_MINUTE = 0

# ============================================================================
# 示例说明
# ============================================================================

"""
示例1: 如果提交任务的API请求格式是:
{
    "scripts": ["path1", "path2"],
    "type": "rerun",
    "level": "high"
}

则配置为:
ITC_SUBMIT_PARAMS = {
    "script_paths_key": "scripts",
    "task_type_key": "type",
    "priority_key": "level"
}

示例2: 如果响应格式是:
{
    "success": true,
    "data": {
        "task_id": "169385"
    }
}

则配置为:
ITC_RESPONSE_TASK_ID_KEY = "data.task_id"  # 支持嵌套字段
"""
