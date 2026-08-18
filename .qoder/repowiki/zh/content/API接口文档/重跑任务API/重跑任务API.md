# 重跑任务API

<cite>
**本文档引用的文件**
- [backend/rerun_api.py](file://backend/rerun_api.py)
- [backend/auto_rerun_service.py](file://backend/auto_rerun_service.py)
- [backend/auto_rerun_service_with_scheduler.py](file://backend/auto_rerun_service_with_scheduler.py)
- [backend/models.py](file://backend/models.py)
- [backend/rerun_config.py](file://backend/rerun_config.py)
- [backend/scheduler.py](file://backend/scheduler.py)
- [backend/itcApi.py](file://backend/itcApi.py)
- [backend/sync_itc_results.py](file://backend/sync_itc_results.py)
- [backend/app.py](file://backend/app.py)
- [backend/config.py](file://backend/config.py)
- [HOW_TO_USE_RERUN.md](file://HOW_TO_USE_RERUN.md)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概览](#架构概览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考虑](#性能考虑)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介

重跑任务API是测试管理系统中的核心功能模块，负责管理测试脚本的自动重跑流程。该系统提供了完整的重跑任务生命周期管理，包括任务创建、执行监控、状态更新、结果汇总等功能。

系统采用前后端分离架构，前端提供Web界面，后端通过RESTful API提供重跑功能。系统集成了ITC（Integrated Test Center）自动化测试平台，实现了测试脚本的自动重跑和结果同步。

## 项目结构

```mermaid
graph TB
subgraph "前端层"
UI[Web界面]
Templates[模板文件]
Static[静态资源]
end
subgraph "后端层"
App[Flask应用]
API[Rerun API]
Service[AutoRerun Service]
Scheduler[调度器]
end
subgraph "数据层"
DB[(MySQL数据库)]
Models[数据模型]
Config[配置文件]
end
subgraph "外部系统"
ITC[ITC测试平台]
SVN[SVN版本控制]
end
UI --> App
Templates --> App
Static --> App
App --> API
API --> Service
Service --> Scheduler
Service --> DB
Scheduler --> DB
DB --> Models
Service --> ITC
Service --> SVN
App --> DB
App --> Config
```

**图表来源**
- [backend/app.py:1-800](file://backend/app.py#L1-L800)
- [backend/rerun_api.py:1-232](file://backend/rerun_api.py#L1-L232)
- [backend/models.py:1-160](file://backend/models.py#L1-L160)

**章节来源**
- [backend/app.py:1-800](file://backend/app.py#L1-L800)
- [backend/rerun_api.py:1-232](file://backend/rerun_api.py#L1-L232)
- [backend/models.py:1-160](file://backend/models.py#L1-L160)

## 核心组件

### 1. 重跑任务API模块

重跑任务API提供了完整的RESTful接口，支持任务的创建、查询、状态管理和结果获取。

**主要功能端点：**
- 获取重跑任务列表
- 获取重跑任务详情
- 创建重跑任务
- 取消重跑任务
- 手动重试任务
- 获取重跑统计信息

### 2. 自动重跑服务

自动重跑服务是系统的核心执行引擎，负责：
- 自动识别需要重跑的脚本
- 调用ITC API提交重跑任务
- 监控任务执行状态
- 处理超时和重试逻辑
- 更新数据库状态

### 3. 数据模型

系统使用SQLAlchemy ORM框架，定义了完整的数据模型：
- RerunTask：重跑任务主表
- RerunTaskScript：重跑任务脚本明细
- TestScript：测试脚本信息
- ScriptExecution：脚本执行历史

### 4. 配置管理

系统支持灵活的配置管理，包括ITC API配置、重跑服务配置、定时任务配置等。

**章节来源**
- [backend/rerun_api.py:1-232](file://backend/rerun_api.py#L1-L232)
- [backend/auto_rerun_service.py:1-811](file://backend/auto_rerun_service.py#L1-L811)
- [backend/models.py:95-160](file://backend/models.py#L95-L160)
- [backend/rerun_config.py:1-102](file://backend/rerun_config.py#L1-L102)

## 架构概览

```mermaid
sequenceDiagram
participant Client as 客户端
participant API as 重跑API
participant Service as 自动重跑服务
participant ITC as ITC测试平台
participant DB as 数据库
Client->>API : POST /api/rerun/start
API->>Service : 创建重跑任务
Service->>DB : 写入任务记录
Service->>ITC : 提交重跑任务
ITC-->>Service : 返回任务ID
Service->>DB : 更新任务状态
Service->>Service : 启动监控循环
loop 每5分钟检查一次
Service->>ITC : 查询任务状态
ITC-->>Service : 返回执行结果
Service->>DB : 更新脚本状态
end
Service->>DB : 标记任务完成
API-->>Client : 返回任务状态
```

**图表来源**
- [backend/rerun_api.py:123-201](file://backend/rerun_api.py#L123-L201)
- [backend/auto_rerun_service.py:590-641](file://backend/auto_rerun_service.py#L590-L641)

## 详细组件分析

### 重跑任务API接口

#### 1. 获取重跑任务列表

**端点：** `GET /api/rerun/tasks`

**查询参数：**
- `status`: 任务状态筛选
- `page`: 页码，默认1
- `per_page`: 每页数量，默认20

**响应结构：**
```json
{
  "items": [
    {
      "id": 1,
      "task_type": "failed",
      "status": "running",
      "itc_task_id": "12345",
      "total_scripts": 10,
      "completed_scripts": 3,
      "passed_scripts": 2,
      "failed_scripts": 1,
      "retry_count": 0,
      "created_at": "2024-01-01T10:00:00",
      "updated_at": "2024-01-01T10:30:00",
      "completed_at": null,
      "progress": 30.0
    }
  ],
  "total": 100,
  "page": 1,
  "per_page": 20,
  "pages": 5
}
```

#### 2. 获取重跑任务详情

**端点：** `GET /api/rerun/tasks/{task_id}`

**响应包含：**
- 任务基本信息
- 脚本执行明细
- 详细的统计信息

#### 3. 创建重跑任务

**端点：** `POST /api/rerun/start`

**请求体参数：**
- `version`: 版本号，默认'V9'
- `task_type`: 任务类型 (failed/not_executed/all)
- `script_ids`: 指定脚本ID列表（可选）

**响应：**
```json
{
  "success": true,
  "task_id": 1,
  "total_scripts": 10,
  "message": "重跑任务已创建，等待服务处理"
}
```

#### 4. 取消重跑任务

**端点：** `POST /api/rerun/tasks/{task_id}/cancel`

**限制条件：**
- 只能取消状态为'pending'或'running'的任务

#### 5. 手动重试任务

**端点：** `POST /api/rerun/tasks/{task_id}/retry`

**限制条件：**
- 只能重试状态为'failed'或'completed'的任务

#### 6. 获取重跑统计信息

**端点：** `GET /api/rerun/statistics`

**统计内容：**
- 各状态任务数量分布
- 总脚本数
- 成功执行数
- 测试总数
- 成功率

**章节来源**
- [backend/rerun_api.py:13-232](file://backend/rerun_api.py#L13-L232)

### 自动重跑服务

#### 1. 任务生命周期管理

```mermaid
stateDiagram-v2
[*] --> Pending : 创建任务
Pending --> Running : 提交ITC任务
Running --> Completed : 所有脚本完成
Running --> Failed : 超时或错误
Running --> RetryPending : 手动重试
RetryPending --> Running : 重新提交
Failed --> [*]
Completed --> [*]
```

**图表来源**
- [backend/auto_rerun_service.py:377-397](file://backend/auto_rerun_service.py#L377-L397)

#### 2. 脚本识别算法

服务支持三种脚本识别模式：

**失败脚本识别：**
- 筛选状态为'fail'的脚本
- 计算最近10次执行的失败率
- 失败率阈值可配置，默认50%

**未执行脚本识别：**
- 筛选状态为空或执行次数为0的脚本
- 适用于新添加的脚本或长时间未执行的脚本

**全部脚本识别：**
- 同时包含失败和未执行的脚本

#### 3. ITC任务提交机制

```mermaid
flowchart TD
Start([开始重跑]) --> GetScripts[获取脚本列表]
GetScripts --> GroupScripts[按SVN基础路径分组]
GroupScripts --> SubmitTask[提交到ITC]
SubmitTask --> CheckResponse{提交成功?}
CheckResponse --> |是| SaveTaskID[保存任务ID]
CheckResponse --> |否| MarkFailed[标记任务失败]
SaveTaskID --> UpdateStatus[更新任务状态]
MarkFailed --> UpdateStatus
UpdateStatus --> MonitorTasks[启动监控]
MonitorTasks --> CheckComplete{所有任务完成?}
CheckComplete --> |否| Wait[等待5分钟]
Wait --> MonitorTasks
CheckComplete --> |是| Complete[标记完成]
```

**图表来源**
- [backend/auto_rerun_service.py:233-282](file://backend/auto_rerun_service.py#L233-L282)
- [backend/auto_rerun_service.py:590-641](file://backend/auto_rerun_service.py#L590-L641)

#### 4. 超时和重试机制

**超时策略：**
- 固定5小时超时（18000秒）
- 不受脚本数量影响
- 超时后标记为失败

**重试策略：**
- 最大重试次数：3次
- 重试间隔：10分钟
- 仅对失败或超时的脚本进行重试

**章节来源**
- [backend/auto_rerun_service.py:518-589](file://backend/auto_rerun_service.py#L518-L589)
- [backend/auto_rerun_service.py:642-685](file://backend/auto_rerun_service.py#L642-L685)

### 数据模型设计

#### 1. 重跑任务表结构

```mermaid
erDiagram
RERUN_TASK {
int id PK
string task_type
string status
string itc_task_id
int total_scripts
int completed_scripts
int passed_scripts
int failed_scripts
int retry_count
datetime created_at
datetime updated_at
datetime completed_at
}
RERUN_TASK_SCRIPT {
int id PK
int rerun_task_id FK
int script_id FK
string script_path
string status
datetime created_at
datetime updated_at
}
TEST_SCRIPT {
int id PK
int point_id FK
string version
string script_name
string script_path
string status
float execution_time
datetime last_run
datetime created_at
datetime updated_at
}
SCRIPT_EXECUTION {
int id PK
int script_id FK
string status
float execution_time
string task_id
string itc_script_id
string itc_feature_name
datetime executed_at
datetime created_at
datetime updated_at
}
RERUN_TASK ||--o{ RERUN_TASK_SCRIPT : contains
TEST_SCRIPT ||--o{ RERUN_TASK_SCRIPT : referenced_by
TEST_SCRIPT ||--o{ SCRIPT_EXECUTION : has
```

**图表来源**
- [backend/models.py:95-160](file://backend/models.py#L95-L160)

#### 2. 任务状态流转

| 状态 | 描述 | 允许的操作 |
|------|------|------------|
| pending | 待执行 | 取消 |
| running | 执行中 | 取消 |
| completed | 已完成 | 重试 |
| failed | 已失败 | 重试 |
| retry_pending | 重试待执行 | 无 |

**章节来源**
- [backend/models.py:95-160](file://backend/models.py#L95-L160)

### 配置管理

#### 1. ITC API配置

**关键配置项：**
- `ITC_SUBMIT_API_URL`: 任务提交API地址
- `ITC_SUBMIT_PARAMS`: 请求参数映射
- `ITC_RESPONSE_TASK_ID_KEY`: 响应任务ID字段名

#### 2. 重跑服务配置

**核心参数：**
- `CHECK_INTERVAL`: 查询间隔（秒），默认300秒
- `TASK_TIMEOUT`: 任务超时时间（秒），固定5小时
- `MAX_RETRY_COUNT`: 最大重试次数，3次
- `MAX_CONCURRENT_TASKS`: 最大并发任务数，5个
- `MIN_FAIL_RATE`: 最小失败率阈值，50%

#### 3. 数据清理配置

**保留策略：**
- 执行记录：最近10条
- 重跑任务：最近90天
- 自动清理：每天凌晨4点

**章节来源**
- [backend/rerun_config.py:1-102](file://backend/rerun_config.py#L1-L102)

## 依赖关系分析

```mermaid
graph TB
subgraph "API层"
RerunAPI[Rerun API]
TaskAPI[Task Management API]
end
subgraph "服务层"
AutoRerun[AutoRerun Service]
Scheduler[Scheduler]
SyncResults[Sync Results]
end
subgraph "数据层"
Models[Models]
DB[(Database)]
end
subgraph "外部系统"
ITC[ITC API]
SVN[SVN API]
end
RerunAPI --> AutoRerun
TaskAPI --> AutoRerun
AutoRerun --> Models
AutoRerun --> ITC
AutoRerun --> SVN
Scheduler --> AutoRerun
SyncResults --> ITC
Models --> DB
AutoRerun --> DB
Scheduler --> DB
SyncResults --> DB
```

**图表来源**
- [backend/rerun_api.py:1-232](file://backend/rerun_api.py#L1-L232)
- [backend/auto_rerun_service.py:1-811](file://backend/auto_rerun_service.py#L1-L811)
- [backend/scheduler.py:1-95](file://backend/scheduler.py#L1-L95)

### 外部依赖

**ITC API集成：**
- 任务查询：`/api/consumer/sec/RdTestiTCTaskManageService_no/tasks`
- 脚本查询：`/api/consumer/sec/RdTestiTCTaskManageService_no/task/scripts`
- 任务详情：`/api/consumer/sec/RdTestiTCTaskManageService_no/task/info`

**SVN集成：**
- 脚本内容获取：支持SVN命令行和HTTP访问两种方式
- 文件权限：用户名密码认证

**章节来源**
- [backend/itcApi.py:32-94](file://backend/itcApi.py#L32-L94)
- [backend/sync_itc_results.py:1-432](file://backend/sync_itc_results.py#L1-L432)

## 性能考虑

### 1. 并发控制

系统实现了严格的并发控制机制：
- 最大并发任务数：5个
- 任务状态检查：每5分钟一次
- 数据库连接池：最大10个连接

### 2. 内存优化

**批量处理：**
- 脚本执行记录批量更新
- 任务统计批量写入
- 减少数据库往返次数

**内存限制：**
- 单个脚本最多保留10条执行记录
- 重跑任务最多保留90天数据

### 3. 网络优化

**连接复用：**
- ITC API请求使用持久连接
- 超时时间合理设置（30秒）

**错误重试：**
- 网络异常自动重试
- 重试间隔指数增长

## 故障排查指南

### 1. 常见问题诊断

**问题1：任务状态一直显示"运行中"**
- 检查监控服务是否启动
- 查看auto_rerun.log日志
- 验证ITC API连通性

**问题2：重跑任务无法提交到ITC**
- 检查ITC_SUBMIT_API_URL配置
- 验证网络访问权限
- 检查SVN路径格式

**问题3：脚本状态不更新**
- 确认ITC任务已完成
- 检查任务ID映射关系
- 验证数据库连接

### 2. 日志分析

**Web应用日志：**
- 任务创建和状态变更
- API请求和响应
- 错误信息和异常堆栈

**监控服务日志：**
- 任务监控循环
- ITC API调用
- 数据库更新操作

### 3. 性能监控

**关键指标：**
- 任务完成率
- 平均执行时间
- ITC API响应时间
- 数据库查询延迟

**监控方法：**
- 使用系统自带的统计接口
- 定期检查日志文件
- 监控数据库连接数

**章节来源**
- [HOW_TO_USE_RERUN.md:103-247](file://HOW_TO_USE_RERUN.md#L103-L247)

## 结论

重跑任务API是一个功能完整、架构清晰的测试自动化系统。系统通过合理的模块划分、完善的错误处理机制和灵活的配置管理，为测试团队提供了可靠的重跑解决方案。

**主要优势：**
- 完整的任务生命周期管理
- 灵活的脚本识别策略
- 强大的ITC集成能力
- 可扩展的配置体系
- 详细的监控和日志支持

**适用场景：**
- 自动化测试脚本重跑
- 测试结果异常处理
- 质量保证流程集成
- CI/CD流水线集成

## 附录

### 1. API使用示例

**创建重跑任务：**
```bash
curl -X POST http://localhost:5000/api/rerun/start \
  -H "Content-Type: application/json" \
  -d '{
    "version": "V9",
    "task_type": "failed",
    "script_ids": [1, 2, 3]
  }'
```

**获取任务状态：**
```bash
curl http://localhost:5000/api/rerun/tasks/1
```

### 2. 配置文件说明

**数据库配置：**
```python
class Config:
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3306))
    MYSQL_USER = os.getenv('MYSQL_USER', 'test')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'password')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'test_dashboard')
```

### 3. 启动脚本

**启动Web应用：**
```bash
cd backend
python app.py
```

**启动监控服务：**
```bash
cd backend
python auto_rerun_service_with_scheduler.py
```