# 测试脚本管理系统 - 完整使用手册

## 目录

1. [系统概述](#系统概述)
2. [快速开始](#快速开始)
3. [核心功能](#核心功能)
4. [NG日志分析系统](#ng日志分析系统)
5. [AI分析服务](#ai分析服务)
6. [配置说明](#配置说明)
7. [故障排查](#故障排查)
8. [文件结构](#文件结构)

---

## 系统概述

测试脚本管理系统是一个完整的测试脚本管理和自动化分析平台，提供脚本执行监控、失败原因自动分析、NG日志智能分类等功能。

### 核心功能
- **脚本看板** - 实时查看脚本执行情况、失败统计
- **NG分析** - 智能分析失败脚本的原因分类（规则匹配+AI辅助）
- **规格点管理** - 管理测试规格点和测试点
- **自动重跑** - 自动识别并重跑失败脚本
- **AI分析** - 集成规则匹配和AI深度分析的双引擎分析系统

### 技术栈
- 后端：Python 3.7+ / Flask 2.0+
- 前端：HTML5 / JavaScript / CSS3
- 数据库：SQLite 3
- AI服务：智谱AI (GLM-5)
- 日志分析：规则匹配引擎 + AI语义分析

---

## 快速开始

### 1. 环境准备

**系统要求：**
- Python 3.7 或更高版本
- 网络访问ITC服务器和SVN服务器

**安装依赖：**
```bash
cd backend
pip install -r requirements.txt
```

### 2. 初始化数据库

```bash
cd backend
python init_db.py
```

### 3. 启动应用

**Windows:**
```bash
start.bat
```

**Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

**手动启动:**
```bash
cd backend
python app.py
```

### 4. 访问系统

打开浏览器访问: `http://localhost:5000`

---

## 功能说明

### 1. 脚本看板

**访问路径：** 首页 `/`

**功能：**
- 显示脚本执行统计（总数、通过、失败、跳过）
- 显示自动化覆盖率
- 显示最近失败的脚本列表
- 显示最新重跑任务状态
- 查看脚本详情和执行历史
- 查看脚本执行日志（支持高亮显示）

**操作：**
1. 查看整体统计数据
2. 点击"查看详情"查看脚本执行历史
3. 点击"查看日志"查看详细执行日志
4. 日志支持复制到剪贴板

### 2. NG分析

**访问路径：** `/ng-analysis`

**功能：**
- 按失败原因分类统计（断言失败、超时、连接错误等）
- 显示失败趋势图表
- 查看各类别的失败脚本列表
- 支持按版本筛选

**操作：**
1. 选择版本（默认V9）
2. 查看失败分类统计
3. 点击类别查看详细脚本列表
4. 点击脚本查看执行历史和日志

### 3. 规格点管理

**访问路径：** `/specifications`

**功能：**
- 管理测试规格点
- 管理测试点
- 关联测试脚本
- 查看自动化覆盖情况

**操作：**
1. 添加/编辑规格点
2. 为规格点添加测试点
3. 关联测试脚本到测试点
4. 查看自动化覆盖率

### 4. 任务管理

**访问路径：** `/task-management`

**功能：**
- 手动同步ITC结果
- 手动触发重跑任务
- 查看重跑任务列表和详情
- 查看任务统计信息

**操作：**
- 手动同步：点击"手动同步" → 设置同步数量 → 开始同步
- 手动重跑：点击"手动重跑" → 选择任务类型 → 设置失败率阈值 → 开始重跑
- 查看任务：在任务列表中点击"查看详情"

---

## 操作流程

### 日常使用流程

#### 流程1: 首次部署

```
1. 安装依赖
   ↓
2. 初始化数据库 (python init_db.py)
   ↓
3. 配置ITC和SVN连接信息
   ↓
4. 启动Web应用 (python app.py)
   ↓
5. 首次同步数据 (通过Web界面或命令行)
   ↓
6. 启动自动服务（可选）
```

#### 流程2: 查看测试结果

```
1. 访问脚本看板
   ↓
2. 查看统计数据和失败脚本
   ↓
3. 点击失败脚本查看详情
   ↓
4. 查看执行日志分析问题
   ↓
5. 如需重跑，进入任务管理触发重跑
```

#### 流程3: 同步最新结果

**方式A: Web界面（推荐）**
```
1. 访问"任务管理"页面
   ↓
2. 点击"手动同步"按钮
   ↓
3. 设置同步最近N次任务（默认10）
   ↓
4. 点击"开始同步"
   ↓
5. 等待同步完成（后台执行）
   ↓
6. 刷新页面查看最新数据
```

**方式B: 命令行**
```bash
cd backend
python sync_itc_results.py
```

**方式C: 自动同步（生产环境推荐）**
```bash
cd backend
python scheduler.py
# 每小时自动同步一次
```

#### 流程4: 重跑失败脚本

**方式A: 手动触发（推荐）**
```
1. 访问"任务管理"页面
   ↓
2. 点击"手动重跑"按钮
   ↓
3. 选择任务类型：
   - 重跑失败的脚本（推荐）
   - 重跑未执行的脚本
   - 重跑所有需要重跑的脚本
   ↓
4. 设置失败率阈值（默认0.5，即50%）
   ↓
5. 点击"开始重跑"
   ↓
6. 在任务列表中查看进度
   ↓
7. 点击"查看详情"查看脚本执行情况
```

**方式B: 自动重跑服务**
```bash
cd backend
python auto_rerun_service_with_scheduler.py
```
功能：
- 每天凌晨3点自动重跑失败脚本
- 每5分钟监控任务进度
- 自动重试失败任务（最多3次）
- 超时保护机制

#### 流程5: 分析失败原因

```
1. 访问"NG分析"页面
   ↓
2. 查看失败分类统计
   ↓
3. 点击具体类别（如"断言失败"）
   ↓
4. 查看该类别下的失败脚本列表
   ↓
5. 点击脚本查看详情和日志
   ↓
6. 分析失败原因
```

### 推荐的服务启动组合

#### 开发环境
```bash
# 终端1: 启动Web应用
python backend/app.py

# 需要时手动同步或使用Web界面
```

#### 生产环境（推荐）
```bash
# 终端1: Web应用
python backend/app.py

# 终端2: 自动同步调度器（每小时同步）
python backend/scheduler.py

# 终端3: 自动重跑服务（每天凌晨3点重跑）
python backend/auto_rerun_service_with_scheduler.py
```

---

## 配置说明

### 数据库配置

**文件：** `backend/config.py`

```python
class Config:
    SQLALCHEMY_DATABASE_URI = 'sqlite:///instance/test_dashboard.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
```

### ITC API配置

**文件：** `backend/itcApi.py`

需要配置：
- ITC Carbon服务器地址
- 服务器端口（默认8250）
- 任务查询接口

### 重跑服务配置

**文件：** `backend/rerun_config.py`

```python
# 查询间隔（秒）
CHECK_INTERVAL = 300

# 每个脚本超时时间（秒）
TIMEOUT_PER_SCRIPT = 600

# 基础超时时间（秒）
BASE_TIMEOUT = 1800

# 最大重试次数
MAX_RETRY_COUNT = 3

# 最大并发任务数
MAX_CONCURRENT_TASKS = 5

# 最小失败率（只重跑失败率高于此值的脚本）
MIN_FAIL_RATE = 0.5
```

### SVN配置

**文件：** `backend/allNgRun.py`

需要配置：
- SVN服务器地址
- SVN路径映射
- config_v9.json配置文件

---

## 故障排查

### 常见问题

#### 1. 重跑按钮点击没反应

**可能原因：**
- Flask应用未运行
- JavaScript错误
- API调用失败

**解决方法：**
1. 检查Flask应用是否运行
2. 打开浏览器控制台（F12）查看错误
3. 检查Network标签查看API请求状态
4. 查看Flask应用日志输出

#### 2. 任务ID显示为空(Null)

**可能原因：**
- getScriptTaskId调用失败
- config_v9.json配置错误
- Carbon服务器连接失败
- 脚本路径格式不正确

**解决方法：**
1. 检查Flask日志，查找错误信息
2. 验证config_v9.json文件存在且配置正确
3. 测试Carbon服务器连接
4. 检查脚本路径格式是否正确

#### 3. 同步失败

**可能原因：**
- ITC服务器连接失败
- 任务ID不存在
- 网络问题

**解决方法：**
1. 检查ITC服务器地址配置
2. 验证任务ID是否正确
3. 查看sync_itc_results.py日志
4. 测试网络连接

#### 4. 脚本路径分组失败

**可能原因：**
- 脚本路径格式不符合预期
- 正则表达式匹配失败

**解决方法：**
1. 检查脚本路径格式
2. 确保路径包含完整的HTTP URL
3. 查看日志中的分组结果

#### 5. 数据库连接失败

**可能原因：**
- 数据库文件不存在
- 权限问题
- 路径配置错误

**解决方法：**
1. 运行 `python init_db.py` 初始化数据库
2. 检查文件权限
3. 验证config.py中的数据库路径

### 日志查看

**Flask应用日志：**
- 查看运行Flask应用的终端输出
- 包含所有API请求和错误信息

**重跑服务日志：**
- 文件：`backend/auto_rerun.log`
- 包含任务提交、查询、更新等操作记录

**调度器日志：**
- 文件：`backend/scheduler.log`
- 包含定时任务执行记录

### 数据维护

**清理旧数据：**
```bash
cd backend
python cleanup_old_data.py
```

**备份数据库：**
```bash
cp backend/instance/test_dashboard.db backup/test_dashboard_$(date +%Y%m%d).db
```

**重置数据库：**
```bash
cd backend
rm instance/test_dashboard.db
python init_db.py
```

---

## 文件结构

### 核心文件

```
测试脚本管理系统/
│
├── backend/                        # 后端代码目录
│   ├── app.py                     # Flask主应用（必需）
│   ├── models.py                  # 数据库模型（必需）
│   ├── config.py                  # 配置文件（必需）
│   │
│   ├── itcApi.py                  # ITC API接口（必需）
│   ├── allNgRun.py                # ITC任务提交（必需）
│   ├── sync_itc_results.py        # ITC结果同步（必需）
│   ├── svn_scanner.py             # SVN脚本扫描（必需）
│   │
│   ├── auto_rerun_service.py      # 自动重跑服务（必需）
│   ├── auto_rerun_service_with_scheduler.py  # 带调度的重跑服务（推荐）
│   ├── task_management_api.py     # 任务管理API（必需）
│   ├── rerun_api.py               # 重跑API（必需）
│   ├── rerun_config.py            # 重跑配置（必需）
│   │
│   ├── scheduler.py               # 定时调度器（推荐）
│   ├── failure_categories.py      # 失败分类（必需）
│   ├── cleanup_old_data.py        # 数据清理（可选）
│   │
│   ├── init_db.py                 # 数据库初始化（必需）
│   ├── add_rerun_tables.py        # 添加重跑表（必需）
│   ├── add_itc_fields.py          # 添加ITC字段（必需）
│   ├── add_execution_count.py     # 添加执行计数（必需）
│   ├── add_test_env_ip.py         # 添加测试环境IP（必需）
│   │
│   ├── requirements.txt           # Python依赖（必需）
│   ├── config_v9.json             # ITC配置（必需）
│   │
│   └── instance/                  # 数据库目录
│       └── test_dashboard.db      # SQLite数据库
│
├── templates/                      # HTML模板目录
│   ├── base.html                  # 基础模板（必需）
│   ├── dashboard.html             # 脚本看板（必需）
│   ├── ng_analysis.html           # NG分析（必需）
│   ├── specifications.html        # 规格点管理（必需）
│   ├── task_management.html       # 任务管理（必需）
│   ├── script_detail.html         # 脚本详情（必需）
│   └── coverage_detail.html       # 覆盖率详情（必需）
│
├── static/                         # 静态资源目录
│   ├── css/
│   │   └── style.css              # 样式文件（必需）
│   └── js/
│       ├── dashboard.js           # 脚本看板JS（必需）
│       ├── ng_analysis.js         # NG分析JS（必需）
│       ├── specifications.js      # 规格点管理JS（必需）
│       └── task_management.js     # 任务管理JS（必需）
│
├── start.bat                       # Windows启动脚本
├── start.sh                        # Linux/Mac启动脚本
├── start_rerun_service.bat        # Windows重跑服务启动
├── start_rerun_service.sh         # Linux/Mac重跑服务启动
├── start_scheduler.bat            # Windows调度器启动
├── start_scheduler.sh             # Linux/Mac调度器启动
├── import_svn.bat                 # Windows SVN导入
├── import_svn.sh                  # Linux/Mac SVN导入
│
└── README_COMPLETE.md             # 完整使用手册（本文件）
```

### 可删除的文件（测试和临时文件）

```
backend/test_*.py                   # 所有测试脚本
backend/check_failed_scripts.py     # 检查脚本
backend/diagnose_rerun.py           # 诊断脚本
backend/quick_import_svn.py         # 快速导入脚本
backend/test_svn_connection.py      # SVN连接测试
backend/RERUN_INTEGRATION_GUIDE.md  # 集成指南（已合并）
itcApi_adapter.py                   # 适配器（未使用）

# 旧文档（已合并到本文件）
README.md
README_AUTO_RERUN.md
README_ITC_SYNC.md
README_SVN.md
QUICK_START_RERUN.md
DATA_RETENTION_SUMMARY.md
TROUBLESHOOTING_RERUN.md
USAGE_GUIDE.md
DEVELOPER_GUIDE.md
PROJECT_FILES.md
docs/                               # 文档目录（已合并）
```

---

## 常用命令速查

```bash
# === 启动服务 ===
python backend/app.py                                    # 启动Web应用
python backend/scheduler.py                              # 启动自动同步
python backend/auto_rerun_service_with_scheduler.py      # 启动自动重跑

# === 数据同步 ===
python backend/sync_itc_results.py                       # 手动同步ITC结果
python backend/svn_scanner.py                            # 扫描SVN脚本

# === 数据库操作 ===
python backend/init_db.py                                # 初始化数据库
python backend/cleanup_old_data.py                       # 清理旧数据

# === 数据库迁移 ===
python backend/add_rerun_tables.py                       # 添加重跑表
python backend/add_itc_fields.py                         # 添加ITC字段
python backend/add_execution_count.py                    # 添加执行计数
python backend/add_test_env_ip.py                        # 添加测试环境IP
```

---

## 数据保留策略

系统自动清理旧数据，每个脚本只保留最近10条执行记录，避免数据库过大。

**自动清理：**
- 在同步ITC结果时自动清理
- 在重跑任务完成时自动清理

**手动清理：**
```bash
cd backend
python cleanup_old_data.py
```

---

## 技术支持

如有问题，请检查：
1. Flask应用日志输出
2. 浏览器控制台错误（F12）
3. 本文档的故障排查章节

---

## 更新日志

### v1.0.0 (2026-03-13)
- 初始版本发布
- 脚本看板功能
- NG分析功能
- 规格点管理功能
- 自动重跑服务
- 任务管理功能
- 日志查看功能
- 数据自动清理
- 集成getScriptTaskId接口
- 支持多任务并行管理

---

## NG日志分析系统

### 概述

NG日志分析系统是本项目的核心功能，采用**规则匹配+AI辅助**的双引擎架构，能够自动对失败的测试脚本进行原因分类。

### 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                    NG日志分析系统                            │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐    ┌─────────────────┐                 │
│  │   规则匹配引擎   │    │   AI分析服务    │                 │
│  │  (RuleBased)    │───→│  (GLM-5)        │                 │
│  │                 │    │                 │                 │
│  │ • 关键字匹配    │    │ • 语义理解      │                 │
│  │ • 模式识别      │    │ • 上下文分析    │                 │
│  │ • 置信度评分    │    │ • 代码定位      │                 │
│  └─────────────────┘    └─────────────────┘                 │
│           │                      │                          │
│           └──────────┬───────────┘                          │
│                      ↓                                       │
│           ┌─────────────────┐                               │
│           │  集成分析服务    │                               │
│           │  (Integrated)   │                               │
│           └────────┬────────┘                               │
│                    ↓                                         │
│           ┌─────────────────┐                               │
│           │ ai_analysis_    │                               │
│           │ _results 表    │                               │
│           └─────────────────┘                               │
└─────────────────────────────────────────────────────────────┘
```

### 失败分类体系

| 主要类别 | 子类别示例 | 说明 |
|----------|-----------|------|
| **environment** | netconf_create_object_failed | 环境问题 - netconf创建对象失败 |
| **environment** | testmaster_api_failed | 环境问题 - 测试仪器API失败 |
| **environment** | freeradius_ssh_failed | 环境问题 - freeradius SSH连接失败 |
| **framework** | framework_limitation | 框架限制 |
| **framework** | unbound_local_error | 框架BUG - 变量未定义 |
| **script** | checkcommand_failed | 脚本问题 - CheckCommand检查失败 |
| **script** | expect_string_design | 脚本问题 - Expect字符串设计不合理 |
| **software** | unknown | 软件问题 - 需人工审核 |

### 使用方式

#### 1. 批量分析日志文件

```bash
# 分析指定目录下的所有日志文件
python backend/smart_batch_analyzer.py --log_dir log/pylog --output log/analysis_result.xlsx

# 限制分析数量（用于测试）
python backend/smart_batch_analyzer.py --limit 100
```

#### 2. 将分析结果导入数据库

```bash
# 导入Excel结果到ai_analysis_results表
python backend/import_analysis_to_db.py --excel log/smart_analysis_result.xlsx

# 清空现有数据后重新导入
python backend/import_analysis_to_db.py --clear
```

#### 3. 在Web界面触发AI分析

1. 进入"任务管理"页面
2. 点击"AI分析"按钮
3. 系统自动使用集成分析服务（规则+AI）对失败脚本进行分析
4. 分析结果保存到数据库，可在NG分析页面查看

### 分析流程

1. **日志解析** - 提取错误信息、执行日志、脚本源码
2. **规则匹配** - 使用预定义规则进行快速分类（置信度≥0.85直接返回）
3. **AI分析** - 规则未命中时调用智谱AI进行深度分析
4. **结果保存** - 统一保存到ai_analysis_results表
5. **人工审核** - 标记为"需人工审核"的日志需要人工确认

---

## AI分析服务

### 服务架构

AI分析服务采用双引擎设计：

1. **规则引擎** (`smart_batch_analyzer.py`)
   - 基于关键字和正则表达式的快速匹配
   - 覆盖常见失败模式
   - 执行速度快，无需外部API调用

2. **AI引擎** (`ai_analysis_service_v2.py`)
   - 使用智谱AI GLM-5模型
   - 支持语义理解和上下文分析
   - 可提取错误代码片段和定位

3. **集成服务** (`integrated_ai_analysis.py`)
   - 统一接口封装
   - 智能路由：优先规则，规则未命中调用AI
   - 自动保存结果到数据库

### 配置文件

```python
# backend/config.py
class Config:
    # 数据库配置
    SQLALCHEMY_DATABASE_URI = 'sqlite:///instance/test_scripts.db'
    
    # AI服务配置（在ai_analysis_service_v2.py中）
    API_KEY = "your-api-key"  # 智谱AI API密钥
    MODEL = "glm-5"           # 使用的模型
```

### 核心API

```python
from integrated_ai_analysis import analyze_failure

# 分析失败原因
result = analyze_failure(
    script_name="test_xxx.py",
    error_message="错误信息",
    log_content="完整日志内容",
    script_content="脚本源码",
    script_id=123,          # 可选：脚本ID，用于保存到数据库
    execution_id=456        # 可选：执行记录ID
)

# 返回结果
{
    'category': 'checkcommand_failed',      # 失败类别
    'main_category': 'script',               # 主要类别
    'reason': 'CheckCommand检查失败',        # 失败原因
    'suggestion': '检查期望字符串',           # 修复建议
    'confidence': 0.92,                      # 置信度
    'is_script_related': True,               # 是否与脚本相关
    'analysis_source': 'rule'                # 分析来源：rule/ai
}
```

---

## 文件结构

```
qoder/
├── backend/                      # 后端代码
│   ├── app.py                   # Flask主应用
│   ├── models.py                # 数据库模型
│   ├── config.py                # 配置文件
│   ├── smart_batch_analyzer.py  # 智能批量日志分析器（核心）
│   ├── integrated_ai_analysis.py # 集成AI分析服务
│   ├── ai_analysis_service_v2.py # AI分析服务V2
│   ├── import_analysis_to_db.py # 导入分析结果到数据库
│   ├── task_management_api.py   # 任务管理API
│   ├── export_ng_logs.py        # NG日志导出
│   ├── skills/                  # AI技能文档
│   │   └── script_failure_analysis.md
│   └── instance/                # 数据库文件
│       └── test_scripts.db
├── static/                      # 静态资源
├── templates/                   # HTML模板
├── log/                         # 日志文件目录
│   └── pylog/                  # Python脚本日志
└── README.md                    # 本手册
```

---

**文档版本：** 2.0.0  
**最后更新：** 2026-03-19
