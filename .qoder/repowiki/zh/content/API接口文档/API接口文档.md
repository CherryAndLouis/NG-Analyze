# API接口文档

<cite>
**本文档引用的文件**
- [app.py](file://backend/app.py)
- [models.py](file://backend/models.py)
- [task_management_api.py](file://backend/task_management_api.py)
- [rerun_api.py](file://backend/rerun_api.py)
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)
- [config.py](file://backend/config.py)
- [sync_itc_results.py](file://backend/sync_itc_results.py)
- [auto_rerun_service.py](file://backend/auto_rerun_service.py)
- [dashboard.js](file://static/js/dashboard.js)
- [task_management.js](file://static/js/task_management.js)
- [test_connection.py](file://backend/test_connection.py)
- [test_workbench_api.py](file://backend/test_workbench_api.py)
- [requirements.txt](file://backend/requirements.txt)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构概览](#架构概览)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介

测试脚本管理系统是一个完整的测试脚本管理和自动化重跑平台，提供以下核心功能：

- **脚本看板** - 实时查看脚本执行情况、失败统计、自动化覆盖率
- **NG分析** - 分析失败脚本的原因分类和趋势
- **规格点管理** - 管理测试规格点和测试点
- **自动重跑** - 自动识别并重跑失败或未执行的脚本
- **任务管理** - 手动触发同步、重跑任务
- **AI分析** - 使用智谱AI自动分析失败原因并打标签分类

## 项目结构

系统采用Flask框架构建，采用前后端分离的设计模式：

```mermaid
graph TB
subgraph "前端层"
UI[用户界面]
JS[JavaScript客户端]
end
subgraph "后端层"
APP[Flask应用]
API[API蓝图]
MODELS[数据模型]
end
subgraph "数据层"
DB[(数据库)]
ITC[ITC接口]
SVN[SVN接口]
end
UI --> APP
JS --> API
APP --> MODELS
MODELS --> DB
MODELS --> ITC
MODELS --> SVN
```

**图表来源**
- [app.py:12-27](file://backend/app.py#L12-L27)
- [models.py:1-160](file://backend/models.py#L1-L160)

**章节来源**
- [app.py:1-800](file://backend/app.py#L1-L800)
- [models.py:1-160](file://backend/models.py#L1-L160)

## 核心组件

系统包含以下核心组件：

### 数据模型层
- **Specification** - 规格点表
- **TestPoint** - 测试点表  
- **TestScript** - 测试脚本表
- **ScriptExecution** - 脚本执行历史表
- **ITCTask** - ITC执行任务表
- **RerunTask** - 自动重跑任务表
- **RerunTaskScript** - 重跑任务脚本明细表
- **AIAnalysisResult** - AI分析结果表

### API服务层
- **规格点管理API** - 处理规格点相关的CRUD操作
- **测试脚本API** - 管理测试脚本和执行历史
- **重跑任务API** - 管理自动重跑任务
- **任务管理API** - 提供手动同步、重跑、AI分析功能

### 业务逻辑层
- **AI分析服务** - 使用智谱AI进行失败原因分析
- **自动重跑服务** - 自动识别和重跑失败脚本
- **ITC结果同步** - 从ITC接口同步执行结果

**章节来源**
- [models.py:6-160](file://backend/models.py#L6-L160)
- [ai_analysis_service.py:17-322](file://backend/ai_analysis_service.py#L17-L322)
- [auto_rerun_service.py:71-200](file://backend/auto_rerun_service.py#L71-L200)

## 架构概览

系统采用分层架构设计，各层职责清晰：

```mermaid
graph TB
subgraph "表现层"
WEB[Web界面]
API[RESTful API]
end
subgraph "应用层"
SPEC_API[规格点API]
SCRIPT_API[脚本API]
RERUN_API[重跑API]
TASK_API[任务API]
end
subgraph "服务层"
AI_SERVICE[AI分析服务]
RERUN_SERVICE[重跑服务]
SYNC_SERVICE[同步服务]
end
subgraph "数据访问层"
DB_ACCESS[数据库访问]
ITC_API[ITC接口]
SVN_API[SVN接口]
end
WEB --> API
API --> SPEC_API
API --> SCRIPT_API
API --> RERUN_API
API --> TASK_API
SPEC_API --> DB_ACCESS
SCRIPT_API --> DB_ACCESS
RERUN_API --> DB_ACCESS
TASK_API --> DB_ACCESS
TASK_API --> AI_SERVICE
TASK_API --> RERUN_SERVICE
SCRIPT_API --> SYNC_SERVICE
DB_ACCESS --> ITC_API
DB_ACCESS --> SVN_API
```

**图表来源**
- [app.py:21-27](file://backend/app.py#L21-L27)
- [task_management_api.py:11-12](file://backend/task_management_api.py#L11-L12)
- [rerun_api.py:10](file://backend/rerun_api.py#L10)

## 详细组件分析

### 规格点管理API

#### 端点定义

**获取版本列表**
- **方法**: GET
- **路径**: `/api/versions`
- **功能**: 获取所有可用的版本列表
- **响应**: JSON数组，包含所有版本号

**获取规格点列表**
- **方法**: GET  
- **路径**: `/api/specifications`
- **查询参数**:
  - `version`: 版本号，默认'V9'
  - `module`: 模块名称（可选）
- **响应**: 规格点列表，包含统计信息

**获取规格点详情**
- **方法**: GET
- **路径**: `/api/specifications/{spec_id}`
- **路径参数**: `spec_id` - 规格点ID
- **响应**: 规格点详细信息，包含测试点和脚本列表

**获取测试点详情**
- **方法**: GET
- **路径**: `/api/test-points/{point_id}`
- **路径参数**: `point_id` - 测试点ID
- **响应**: 测试点详细信息，包含关联的脚本

**章节来源**
- [app.py:72-194](file://backend/app.py#L72-L194)

#### 数据模型关系

```mermaid
classDiagram
class Specification {
+int id
+string version
+string spec_name
+string module
+string description
+datetime created_at
+datetime updated_at
+TestPoint[] test_points
}
class TestPoint {
+int id
+int spec_id
+string version
+string point_name
+string priority
+boolean is_automated
+datetime created_at
+datetime updated_at
+TestScript[] scripts
}
class TestScript {
+int id
+int point_id
+string version
+string script_name
+string script_path
+string status
+float execution_time
+string error_message
+string failure_category
+int execution_count
+datetime last_run
+ScriptExecution[] executions
}
Specification "1" --> "many" TestPoint : "包含"
TestPoint "1" --> "many" TestScript : "包含"
```

**图表来源**
- [models.py:6-53](file://backend/models.py#L6-L53)

### 测试脚本API

#### 端点定义

**获取脚本列表**
- **方法**: GET
- **路径**: `/api/scripts`
- **查询参数**:
  - `version`: 版本号，默认'V9'
  - `status`: 脚本状态（可选）
  - `page`: 页码，默认1
  - `per_page`: 每页数量，默认100
- **响应**: 分页的脚本列表

**获取脚本详情**
- **方法**: GET
- **路径**: `/api/scripts/{script_id}`
- **路径参数**: `script_id` - 脚本ID
- **响应**: 脚本详细信息，包含执行历史和AI分析结果

**获取脚本执行历史**
- **方法**: GET
- **路径**: `/api/scripts/{script_id}/executions`
- **路径参数**: `script_id` - 脚本ID
- **查询参数**: `limit`: 限制返回数量，默认20
- **响应**: 脚本执行历史列表

**获取脚本执行日志**
- **方法**: GET
- **路径**: `/api/scripts/{script_id}/executions/{execution_id}/log`
- **路径参数**:
  - `script_id` - 脚本ID
  - `execution_id` - 执行ID
- **响应**: 日志内容，支持TCL和Python脚本

**获取调试文件**
- **方法**: GET
- **路径**: `/api/scripts/{script_id}/executions/{execution_id}/debug-files`
- **路径参数**:
  - `script_id` - 脚本ID
  - `execution_id` - 执行ID
- **响应**: 脚本内容和topo文件内容

**章节来源**
- [app.py:292-690](file://backend/app.py#L292-L690)

#### 执行历史数据流

```mermaid
sequenceDiagram
participant Client as "客户端"
participant API as "脚本API"
participant DB as "数据库"
participant ITC as "ITC接口"
participant SVN as "SVN接口"
Client->>API : GET /api/scripts/{id}
API->>DB : 查询TestScript
DB-->>API : TestScript记录
API->>DB : 查询ScriptExecution历史
DB-->>API : 执行历史列表
alt TCL脚本
API->>ITC : 获取XML日志
ITC-->>API : XML日志内容
API->>API : 解析XML结构
else Python脚本
API->>ITC : 获取JSON日志
ITC-->>API : JSON日志内容
API->>API : 解码base64内容
end
API-->>Client : 完整的脚本详情
Client->>API : GET /api/scripts/{id}/executions/{exec_id}/debug-files
API->>DB : 查询执行记录
DB-->>API : 执行记录
API->>SVN : 获取脚本内容
SVN-->>API : 脚本源码
API->>SVN : 获取topo文件
SVN-->>API : topo内容
API-->>Client : 调试文件内容
```

**图表来源**
- [app.py:387-800](file://backend/app.py#L387-L800)

### 重跑任务API

#### 端点定义

**获取重跑任务列表**
- **方法**: GET
- **路径**: `/api/rerun/tasks`
- **查询参数**:
  - `status`: 任务状态（可选）
  - `page`: 页码，默认1
  - `per_page`: 每页数量，默认20
- **响应**: 分页的重跑任务列表

**获取重跑任务详情**
- **方法**: GET
- **路径**: `/api/rerun/tasks/{task_id}`
- **路径参数**: `task_id` - 任务ID
- **响应**: 任务详细信息，包含脚本执行情况

**取消重跑任务**
- **方法**: POST
- **路径**: `/api/rerun/tasks/{task_id}/cancel`
- **路径参数**: `task_id` - 任务ID
- **响应**: 取消结果

**重试重跑任务**
- **方法**: POST
- **路径**: `/api/rerun/tasks/{task_id}/retry`
- **路径参数**: `task_id` - 任务ID
- **响应**: 重试结果

**手动启动重跑**
- **方法**: POST
- **路径**: `/api/rerun/start`
- **请求体**: 重跑配置信息
- **响应**: 任务创建结果

**获取重跑统计**
- **方法**: GET
- **路径**: `/api/rerun/statistics`
- **响应**: 重跑任务统计信息

**章节来源**
- [rerun_api.py:13-232](file://backend/rerun_api.py#L13-L232)

### 任务管理API

#### 端点定义

**手动同步ITC结果**
- **方法**: POST
- **路径**: `/api/task-management/sync`
- **请求体**: 同步配置
- **响应**: 同步任务启动结果

**手动触发重跑任务**
- **方法**: POST
- **路径**: `/api/task-management/rerun/trigger`
- **请求体**: 重跑配置
- **响应**: 重跑任务创建结果

**获取所有重跑任务**
- **方法**: GET
- **路径**: `/api/task-management/rerun/tasks`
- **查询参数**:
  - `status`: 状态筛选
  - `page`: 页码
  - `per_page`: 每页数量
- **响应**: 重跑任务列表

**获取重跑任务详情**
- **方法**: GET
- **路径**: `/api/task-management/rerun/tasks/{task_id}`
- **路径参数**: `task_id` - 任务ID
- **响应**: 任务详情和脚本执行信息

**触发AI分析**
- **方法**: POST
- **路径**: `/api/task-management/ai-analysis/trigger`
- **请求体**: AI分析配置
- **响应**: AI分析任务启动结果

**获取AI分析结果**
- **方法**: GET
- **路径**: `/api/task-management/ai-analysis/results`
- **查询参数**:
  - `category`: 失败类别筛选
  - `status`: 分析状态筛选
  - `page`: 页码
  - `per_page`: 每页数量
- **响应**: AI分析结果列表

**获取AI分析统计**
- **方法**: GET
- **路径**: `/api/task-management/ai-analysis/statistics`
- **响应**: AI分析统计信息

**获取任务统计**
- **方法**: GET
- **路径**: `/api/task-management/statistics`
- **响应**: 任务管理统计信息

**章节来源**
- [task_management_api.py:130-754](file://backend/task_management_api.py#L130-L754)

#### AI分析流程

```mermaid
flowchart TD
Start([开始AI分析]) --> GetScripts["获取需要分析的脚本"]
GetScripts --> CheckExisting{"检查是否已分析"}
CheckExisting --> |是| Skip["跳过已分析的脚本"]
CheckExisting --> |否| GetLog["获取日志内容"]
GetLog --> LogType{"脚本类型?"}
LogType --> |TCL| GetTCLLog["获取TCL XML日志"]
LogType --> |Python| GetPythonLog["获取Python JSON日志"]
GetTCLLog --> DecodeLog["解码base64内容"]
GetPythonLog --> DecodeLog
DecodeLog --> CallAI["调用智谱AI API"]
CallAI --> ParseResponse["解析AI响应"]
ParseResponse --> SaveResult["保存分析结果"]
SaveResult --> NextScript["处理下一个脚本"]
Skip --> NextScript
NextScript --> MoreScripts{"还有脚本?"}
MoreScripts --> |是| GetScripts
MoreScripts --> |否| End([分析完成])
```

**图表来源**
- [task_management_api.py:429-602](file://backend/task_management_api.py#L429-L602)
- [ai_analysis_service.py:45-98](file://backend/ai_analysis_service.py#L45-L98)

### 看板API

#### 端点定义

**获取最近失败的脚本**
- **方法**: GET
- **路径**: `/api/dashboard/recent-failures`
- **查询参数**:
  - `version`: 版本号，默认'V9'
  - `limit`: 限制数量，默认10
- **响应**: 最近失败的脚本列表

**获取看板汇总数据**
- **方法**: GET
- **路径**: `/api/dashboard/summary`
- **查询参数**: `version`: 版本号，默认'V9'
- **响应**: 综合统计信息

**章节来源**
- [app.py:196-290](file://backend/app.py#L196-L290)

## 依赖分析

系统依赖关系如下：

```mermaid
graph TB
subgraph "核心依赖"
FLASK[Flask 3.0.0]
SQLALCHEMY[Flask-SQLAlchemy 3.1.1]
APSCHEDULER[APScheduler 3.10.4]
end
subgraph "网络请求"
REQUESTS[requests 2.31.0]
CORS[Flask-CORS 4.0.0]
end
subgraph "数据库"
PYMYSQL[PyMySQL 1.1.0]
DOTENV[python-dotenv 1.0.0]
end
subgraph "工具库"
OPENPYXL[openpyxl 3.1.2]
end
FLASK --> SQLALCHEMY
FLASK --> CORS
SQLALCHEMY --> PYMYSQL
APSCHEDULER --> FLASK
REQUESTS --> FLASK
DOTENV --> FLASK
OPENPYXL --> FLASK
```

**图表来源**
- [requirements.txt:1-9](file://backend/requirements.txt#L1-L9)

**章节来源**
- [requirements.txt:1-9](file://backend/requirements.txt#L1-L9)

## 性能考虑

### 数据库优化

系统采用了多种数据库优化策略：

1. **批量查询**: 使用`joinedload`进行关联查询，减少N+1查询问题
2. **分页查询**: 对大量数据使用分页机制，避免一次性加载过多数据
3. **索引优化**: 在常用查询字段上建立适当的索引
4. **连接池**: 配置SQLAlchemy连接池参数，提高数据库连接效率

### 缓存策略

- **前端缓存**: JavaScript客户端对常用数据进行缓存
- **会话缓存**: Flask应用中对频繁访问的数据进行会话级缓存
- **数据库查询缓存**: 对统计查询结果进行缓存

### 异步处理

- **AI分析**: 使用多线程异步处理AI分析任务
- **重跑服务**: 自动重跑服务使用后台调度器
- **同步任务**: ITC结果同步在后台线程执行

## 故障排除指南

### 常见问题及解决方案

**数据库连接问题**
- **症状**: 应用启动时报数据库连接错误
- **解决方案**: 检查数据库配置，确认网络连通性和凭据正确性

**ITC接口访问问题**
- **症状**: 无法从ITC获取脚本执行结果
- **解决方案**: 验证ITC服务器地址配置，检查网络连通性

**SVN访问问题**
- **症状**: 无法从SVN获取脚本源码
- **解决方案**: 确认SVN服务器配置，检查认证信息

**AI分析失败**
- **症状**: AI分析返回默认结果或报错
- **解决方案**: 检查智谱AI API密钥配置，验证网络连接

### 调试工具

系统提供了多种调试工具：

**数据库连接测试**
```python
# 测试MySQL连接
python backend/test_connection.py
```

**工作台API测试**
```python
# 测试工作台API接口
python backend/test_workbench_api.py
```

**章节来源**
- [test_connection.py:1-35](file://backend/test_connection.py#L1-L35)
- [test_workbench_api.py:12-156](file://backend/test_workbench_api.py#L12-L156)

## 结论

测试脚本管理系统提供了完整的测试脚本管理解决方案，具有以下特点：

1. **模块化设计**: 采用清晰的模块划分，便于维护和扩展
2. **高性能架构**: 通过数据库优化和异步处理提升系统性能
3. **智能化分析**: 集成AI分析功能，自动识别和分类失败原因
4. **完善的监控**: 提供详细的统计信息和日志记录
5. **易于集成**: 提供RESTful API，便于第三方系统集成

系统支持版本管理、规格点管理、自动重跑、AI分析等功能，能够满足现代测试团队的需求。

## 附录

### API使用示例

**获取脚本列表**
```javascript
fetch('/api/scripts?version=V9&page=1&per_page=50')
  .then(response => response.json())
  .then(data => console.log(data));
```

**触发重跑任务**
```javascript
fetch('/api/task-management/rerun/trigger', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    version: 'V9',
    task_type: 'failed',
    min_fail_rate: 0.5
  })
})
.then(response => response.json())
.then(data => console.log(data));
```

**获取AI分析结果**
```javascript
fetch('/api/task-management/ai-analysis/results?category=timeout&page=1&per_page=20')
  .then(response => response.json())
  .then(data => console.log(data));
```

### 配置说明

系统主要配置项：

- **数据库配置**: MySQL连接参数
- **ITC接口配置**: ITC服务器地址和端口
- **API配置**: 外部API接口地址
- **重跑配置**: 自动重跑相关参数

**章节来源**
- [config.py:3-22](file://backend/config.py#L3-L22)