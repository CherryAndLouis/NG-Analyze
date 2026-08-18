# 任务同步API

<cite>
**本文档引用的文件**
- [itcApi.py](file://backend/itcApi.py)
- [sync_itc_results.py](file://backend/sync_itc_results.py)
- [task_management_api.py](file://backend/task_management_api.py)
- [models.py](file://backend/models.py)
- [app.py](file://backend/app.py)
- [config.py](file://backend/config.py)
- [failure_categories.py](file://backend/failure_categories.py)
- [auto_rerun_service.py](file://backend/auto_rerun_service.py)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概览](#架构概览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)

## 简介

本文档详细说明了ITC任务同步功能的API接口，包括任务查询、任务信息获取、任务脚本列表获取等功能。系统提供了完整的任务同步机制，支持手动同步和自动重跑功能，并具备完善的错误处理和重试策略。

## 项目结构

```mermaid
graph TB
subgraph "后端服务"
API[API接口层]
Sync[同步服务]
Models[数据模型]
Config[配置管理]
end
subgraph "ITC接口"
ITC[ITC任务管理API]
Scripts[脚本执行API]
Logs[日志查询API]
end
subgraph "数据库"
DB[(MySQL数据库)]
Tables[数据表结构]
end
API --> Sync
Sync --> ITC
Sync --> Scripts
Sync --> Logs
Sync --> Models
Models --> DB
DB --> Tables
```

**图表来源**
- [app.py:12-28](file://backend/app.py#L12-L28)
- [models.py:1-160](file://backend/models.py#L1-L160)

**章节来源**
- [app.py:12-28](file://backend/app.py#L12-L28)
- [models.py:1-160](file://backend/models.py#L1-L160)

## 核心组件

### ITC API操作类

itcTaskOperation类提供了与ITC系统的交互能力，包含以下核心方法：

- `get_custom_task()`: 查询自定义任务列表
- `get_task_byid()`: 获取任务基本信息
- `get_task_scripts()`: 获取任务脚本列表
- `get_script_result()`: 获取脚本执行结果

### 同步服务

sync_all_results函数实现了完整的任务同步逻辑，支持批量处理和数据更新。

### 任务管理API

task_management_api模块提供了RESTful API接口，支持手动同步、重跑任务管理和AI分析功能。

**章节来源**
- [itcApi.py:32-133](file://backend/itcApi.py#L32-L133)
- [sync_itc_results.py:41-432](file://backend/sync_itc_results.py#L41-L432)
- [task_management_api.py:130-168](file://backend/task_management_api.py#L130-L168)

## 架构概览

```mermaid
sequenceDiagram
participant Client as 客户端
participant API as 任务管理API
participant Sync as 同步服务
participant ITC as ITC系统
participant DB as 数据库
Client->>API : POST /api/task-management/sync
API->>Sync : sync_all_results(version, patterns, count)
Sync->>ITC : get_custom_task(pattern, pageSize)
ITC-->>Sync : 任务列表
Sync->>ITC : get_task_scripts(taskId)
ITC-->>Sync : 脚本列表
Sync->>Sync : 数据处理和映射
Sync->>DB : 批量更新数据
DB-->>Sync : 更新确认
Sync-->>API : 同步完成
API-->>Client : 成功响应
```

**图表来源**
- [task_management_api.py:130-168](file://backend/task_management_api.py#L130-L168)
- [sync_itc_results.py:41-211](file://backend/sync_itc_results.py#L41-L211)
- [itcApi.py:51-94](file://backend/itcApi.py#L51-L94)

## 详细组件分析

### ITC API操作类详解

#### get_custom_task() 方法

该方法用于查询自定义任务列表，支持分页和过滤功能。

**方法签名**: `get_custom_task(taskName, pageSize=2)`

**参数配置**:
- `taskName`: 任务名称模式，支持模糊匹配
- `pageSize`: 每页显示的任务数量，默认2

**分页机制**:
- `pageNum`: 当前页码，默认0
- `pageSize`: 页面大小，默认2
- `sortBy`: 排序字段，默认"taskId"
- `sortOrder`: 排序顺序，默认-1（降序）

**任务过滤条件**:
- `taskNameList`: 任务名称列表
- 支持多任务模式匹配

**返回数据结构**:
```json
[
  {
    "id": "任务ID",
    "taskId": "任务编号",
    "taskName": "任务名称",
    "status": "任务状态",
    "createTime": "创建时间",
    "totalScripts": "脚本总数",
    "passedScripts": "通过脚本数",
    "failedScripts": "失败脚本数"
  }
]
```

#### get_task_byid() 方法

该方法用于获取单个任务的详细信息。

**方法签名**: `get_task_byid(taskId)`

**调用方式**:
- URL参数: `taskId`（必需）
- 支持GET请求

**返回数据结构**:
```json
{
  "basicInfo": {
    "id": "任务ID",
    "taskId": "任务编号",
    "taskName": "任务名称",
    "status": "任务状态",
    "createTime": "创建时间",
    "executor": "执行器",
    "executorIp": "执行器IP",
    "logFile": "日志文件路径"
  }
}
```

#### get_task_scripts() 方法

该方法用于获取任务中所有脚本的列表。

**方法签名**: `get_task_scripts(taskId)`

**参数配置**:
- `taskId`: 任务ID（必需）
- `pageNum`: 页码，默认0
- `pageSize`: 页面大小，默认100

**脚本结果筛选逻辑**:
- `resultTypeName`: 脚本结果类型
  - "OK": 通过
  - "NG": 失败
  - "ERROR": 错误
  - "SKIP": 跳过

**返回数据结构**:
```json
{
  "result": [
    {
      "id": "脚本ID",
      "scriptName": "脚本名称",
      "featureName": "特性名称",
      "resultTypeName": "结果类型",
      "totalRunTime": "总运行时间",
      "unclearConfig": "未清除配置标记",
      "ngReason": "NG原因",
      "executor": "执行器",
      "executorIp": "执行器IP",
      "beginTime": "开始时间",
      "endTime": "结束时间",
      "logFile": "日志文件路径"
    }
  ]
}
```

**章节来源**
- [itcApi.py:51-94](file://backend/itcApi.py#L51-L94)

### 同步服务实现

#### sync_all_results() 函数

该函数实现了完整的任务同步逻辑，支持批量处理和数据更新。

**核心功能**:
1. **任务模式匹配**: 支持多个任务名称模式
2. **批量任务获取**: 获取最近N次任务
3. **脚本结果处理**: 解析脚本执行状态
4. **数据库批量更新**: 优化数据写入性能

**数据处理流程**:
```mermaid
flowchart TD
Start([开始同步]) --> GetTasks[获取任务列表]
GetTasks --> CheckTasks{任务是否存在?}
CheckTasks --> |否| Continue[继续下一个任务]
CheckTasks --> |是| GetScripts[获取脚本列表]
GetScripts --> ProcessScripts[处理脚本结果]
ProcessScripts --> UpdateDB[更新数据库]
UpdateDB --> NextTask[下一个任务]
NextTask --> CheckTasks
Continue --> NextTask
UpdateDB --> End([同步完成])
```

**图表来源**
- [sync_itc_results.py:41-211](file://backend/sync_itc_results.py#L41-L211)

**章节来源**
- [sync_itc_results.py:41-432](file://backend/sync_itc_results.py#L41-L432)

### 任务管理API

#### 手动同步接口

**端点**: `POST /api/task-management/sync`

**请求参数**:
```json
{
  "version": "V9",
  "task_patterns": ["模式1", "模式2"],
  "recent_count": 10
}
```

**响应格式**:
```json
{
  "success": true,
  "message": "同步任务已启动，请稍后查看结果"
}
```

**章节来源**
- [task_management_api.py:130-168](file://backend/task_management_api.py#L130-L168)

### 数据模型设计

系统使用SQLAlchemy ORM定义了完整的数据模型：

```mermaid
classDiagram
class TestScript {
+int id
+string script_name
+string status
+float execution_time
+string error_message
+datetime last_run
+int execution_count
}
class ScriptExecution {
+int id
+int script_id
+string status
+float execution_time
+string task_id
+string itc_script_id
+string itc_feature_name
+datetime executed_at
}
class ITCTask {
+int id
+string task_id
+string version
+string status
+int total_scripts
+int passed_scripts
+int failed_scripts
}
TestScript "1" --> "*" ScriptExecution : "has many"
TestScript "1" --> "*" RerunTaskScript : "has many"
```

**图表来源**
- [models.py:35-160](file://backend/models.py#L35-L160)

**章节来源**
- [models.py:35-160](file://backend/models.py#L35-L160)

## 依赖关系分析

```mermaid
graph TB
subgraph "外部依赖"
Requests[requests库]
SQLAlchemy[SQLAlchemy]
Flask[Flask框架]
end
subgraph "内部模块"
ITC[itcApi.py]
Sync[sync_itc_results.py]
TaskAPI[task_management_api.py]
Models[models.py]
Config[config.py]
end
ITC --> Requests
Sync --> ITC
Sync --> Models
TaskAPI --> Sync
TaskAPI --> Models
TaskAPI --> Flask
Models --> SQLAlchemy
Config --> Flask
```

**图表来源**
- [itcApi.py:7-31](file://backend/itcApi.py#L7-L31)
- [sync_itc_results.py:6-14](file://backend/sync_itc_results.py#L6-L14)
- [task_management_api.py:4-12](file://backend/task_management_api.py#L4-L12)

**章节来源**
- [itcApi.py:7-31](file://backend/itcApi.py#L7-L31)
- [sync_itc_results.py:6-14](file://backend/sync_itc_results.py#L6-L14)
- [task_management_api.py:4-12](file://backend/task_management_api.py#L4-L12)

## 性能考虑

### 批量处理优化

系统采用批量处理策略来优化性能：

1. **批量数据库更新**: 使用`commit()`批量提交，减少数据库往返
2. **内存优化**: 使用`defaultdict`存储脚本执行记录
3. **索引优化**: 在关键字段上建立适当的数据库索引

### 缓存策略

- **任务统计缓存**: 避免重复查询相同任务信息
- **脚本匹配缓存**: 缓存脚本名称到ID的映射关系
- **配置缓存**: 缓存ITC API配置信息

### 异步处理

- **后台线程**: 手动同步在独立线程中执行，避免阻塞主线程
- **定时任务**: 自动重跑服务使用调度器定期检查任务状态

## 故障排除指南

### 常见错误类型

1. **网络连接错误**: ITC API无法访问
2. **认证失败**: API密钥或权限不足
3. **数据格式错误**: ITC返回的数据格式不符合预期
4. **数据库连接错误**: 数据库连接池耗尽

### 错误处理机制

```mermaid
flowchart TD
Request[API请求] --> Validate[参数验证]
Validate --> Valid{验证通过?}
Valid --> |否| ErrorResp[返回错误响应]
Valid --> |是| CallAPI[调用ITC API]
CallAPI --> APISuccess{API调用成功?}
APISuccess --> |否| HandleError[处理错误]
APISuccess --> |是| ProcessData[处理数据]
ProcessData --> UpdateDB[更新数据库]
UpdateDB --> Success[返回成功响应]
HandleError --> Retry{需要重试?}
Retry --> |是| RetryAPI[重试API调用]
Retry --> |否| ReturnError[返回错误]
RetryAPI --> APISuccess
```

**章节来源**
- [itcApi.py:60-94](file://backend/itcApi.py#L60-L94)
- [sync_itc_results.py:19-40](file://backend/sync_itc_results.py#L19-L40)

### 重试策略

系统实现了多层次的重试机制：

1. **API调用重试**: 对网络错误和临时故障进行重试
2. **数据库操作重试**: 对死锁和连接错误进行重试
3. **任务状态检查**: 定期检查任务执行状态

**重试配置**:
- 最大重试次数: 3次
- 重试间隔: 5秒
- 超时时间: 30秒

### 日志记录

系统提供了完整的日志记录机制：

- **请求日志**: 记录所有API请求和响应
- **错误日志**: 详细记录错误信息和堆栈跟踪
- **性能日志**: 记录关键操作的执行时间
- **调试日志**: 提供详细的调试信息

**章节来源**
- [auto_rerun_service.py:58-68](file://backend/auto_rerun_service.py#L58-L68)
- [app.py:10-11](file://backend/app.py#L10-L11)

## 结论

ITC任务同步API提供了完整的任务查询、数据同步和状态管理功能。系统具有良好的扩展性和可靠性，支持大规模任务的高效处理。通过合理的错误处理和重试机制，确保了系统的稳定运行。

主要特点：
- 支持多任务模式匹配和批量处理
- 提供完整的错误处理和重试机制
- 优化的数据库操作和缓存策略
- 灵活的配置管理和环境适配
- 完善的日志记录和监控功能