# 测试脚本API

<cite>
**本文引用的文件**
- [app.py](file://backend/app.py)
- [models.py](file://backend/models.py)
- [test_log_api.py](file://backend/test_log_api.py)
- [task_management_api.py](file://backend/task_management_api.py)
- [rerun_api.py](file://backend/rerun_api.py)
- [config.py](file://backend/config.py)
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)
- [README.md](file://README.md)
- [HOW_TO_USE_AI_ANALYSIS.md](file://HOW_TO_USE_AI_ANALYSIS.md)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖分析](#依赖分析)
7. [性能考虑](#性能考虑)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件为测试脚本管理功能的完整API接口文档，重点覆盖脚本查询相关接口，包括：
- 获取脚本列表：/api/scripts
- 获取脚本详情：/api/scripts/<int:script_id>
- 获取脚本执行历史：/api/scripts/<int:script_id>/executions
- 获取脚本执行日志：/api/scripts/<int:script_id>/executions/<int:execution_id>/log

文档详细说明分页查询参数、状态过滤参数、版本筛选参数的使用方法；描述响应数据结构，包括脚本基本信息、执行统计、AI分析结果、执行历史等字段；并针对TCL脚本与Python脚本的日志获取差异进行说明；最后提供API使用示例与常见错误处理方法。

## 项目结构
后端采用Flask框架，数据库模型定义在models.py中，业务API集中在app.py中，另有任务管理、重跑、AI分析等子模块。前端模板与静态资源位于templates与static目录。

```mermaid
graph TB
subgraph "后端"
APP["app.py<br/>主应用与脚本API"]
MODELS["models.py<br/>数据库模型"]
TM_API["task_management_api.py<br/>任务管理API"]
RERUN_API["rerun_api.py<br/>重跑API"]
AI_SERVICE["ai_analysis_service.py<br/>AI分析服务"]
CFG["config.py<br/>配置"]
end
subgraph "前端"
TPL["templates/*.html<br/>页面模板"]
JS["static/js/*.js<br/>前端脚本"]
end
APP --> MODELS
APP --> CFG
TM_API --> MODELS
TM_API --> AI_SERVICE
RERUN_API --> MODELS
APP --> TPL
APP --> JS
```

**图示来源**
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [task_management_api.py:1-1027](file://backend/task_management_api.py#L1-L1027)
- [rerun_api.py:1-232](file://backend/rerun_api.py#L1-L232)
- [ai_analysis_service.py:1-322](file://backend/ai_analysis_service.py#L1-L322)
- [config.py:1-22](file://backend/config.py#L1-L22)

**章节来源**
- [README.md:446-513](file://README.md#L446-L513)

## 核心组件
- Flask应用与路由：在app.py中定义脚本相关的API端点，包括脚本列表、详情、执行历史、日志获取等。
- 数据模型：models.py定义了TestScript、ScriptExecution、AIAnalysisResult等核心模型，支撑脚本与执行历史、AI分析结果的数据结构。
- 任务管理与重跑：task_management_api.py与rerun_api.py提供任务管理与重跑相关API，便于触发重跑与查看统计。
- AI分析服务：ai_analysis_service.py封装了调用智谱AI进行失败原因分析的服务逻辑，支持批量分析与结果存储。

**章节来源**
- [app.py:292-686](file://backend/app.py#L292-L686)
- [models.py:35-160](file://backend/models.py#L35-L160)
- [task_management_api.py:130-770](file://backend/task_management_api.py#L130-L770)
- [rerun_api.py:13-232](file://backend/rerun_api.py#L13-L232)
- [ai_analysis_service.py:17-322](file://backend/ai_analysis_service.py#L17-L322)

## 架构总览
下图展示了脚本API的调用链路与数据流，从客户端请求到数据库查询与外部ITC日志获取的完整过程。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant App as "Flask应用(app.py)"
participant DB as "数据库(models.py)"
participant ITC as "ITC日志服务"
Client->>App : GET /api/scripts
App->>DB : 查询TestScript(版本/状态/分页)
DB-->>App : 脚本列表
App-->>Client : JSON响应(分页+脚本信息)
Client->>App : GET /api/scripts/<id>
App->>DB : 查询TestScript与AI分析结果
DB-->>App : 脚本+AI分析
App-->>Client : JSON响应(脚本详情+执行历史)
Client->>App : GET /api/scripts/<id>/executions
App->>DB : 查询ScriptExecution(最近N条)
DB-->>App : 执行历史
App-->>Client : JSON响应(执行历史)
Client->>App : GET /api/scripts/<id>/executions/<eid>/log
App->>DB : 查询ScriptExecution
DB-->>App : 执行记录
alt TCL脚本
App->>ITC : 请求itc_log_file(XML)
ITC-->>App : XML日志
App-->>Client : 结构化日志(JSON)
else Python脚本
App->>ITC : 调用task/log接口
ITC-->>App : 日志内容(可能base64编码)
App-->>Client : 解码后的日志(JSON)
end
```

**图示来源**
- [app.py:292-686](file://backend/app.py#L292-L686)
- [models.py:35-80](file://backend/models.py#L35-L80)

## 详细组件分析

### 脚本查询接口

#### 获取脚本列表 /api/scripts
- 方法与路径：GET /api/scripts
- 查询参数
  - version：版本筛选，默认V9
  - status：状态过滤，可选值：pass/fail/skip
  - page：页码，默认1
  - per_page：每页数量，默认100
- 响应结构
  - items：脚本数组，每项包含
    - id：脚本ID
    - version：版本
    - name：脚本名称
    - path：脚本路径
    - status：状态
    - execution_time：执行耗时
    - failure_category：最近失败分类
    - last_run：最近运行时间
  - total：总数
  - page：当前页
  - per_page：每页数量
  - pages：总页数
- 示例
  - GET /api/scripts?version=V9&status=fail&page=1&per_page=50
- 错误处理
  - 当查询无结果时，返回空数组与total=0

**章节来源**
- [app.py:292-326](file://backend/app.py#L292-L326)

#### 获取脚本详情 /api/scripts/<int:script_id>
- 方法与路径：GET /api/scripts/<id>
- 路径参数
  - script_id：脚本ID
- 响应结构
  - 基本信息：id、version、name、path、status、execution_time、execution_count、error_message、failure_category、last_run
  - test_point：所属测试点（可选）
  - ai_analysis：最近一次AI分析结果（可选）
    - id、category、reason、suggestion、confidence、analyzed_at
  - executions：最近20条执行历史
    - id、status、execution_time、error_message、failure_category、task_id、test_env_ip、executed_at
    - itc_*：ITC相关信息（脚本ID、模块名、日志文件、执行器、执行器IP）
    - has_log：是否具备日志查询条件
- 示例
  - GET /api/scripts/123
- 错误处理
  - 未找到脚本时返回404

**章节来源**
- [app.py:328-385](file://backend/app.py#L328-L385)

#### 获取脚本执行历史 /api/scripts/<int:script_id>/executions
- 方法与路径：GET /api/scripts/<id>/executions
- 查询参数
  - limit：限制返回条数，默认20
- 响应结构
  - 数组，每项包含
    - id、status、execution_time、error_message、failure_category、task_id、test_env_ip、executed_at
    - itc_*：ITC相关信息
    - has_log：是否具备日志查询条件
- 示例
  - GET /api/scripts/123/executions?limit=50
- 错误处理
  - 未找到脚本时返回404

**章节来源**
- [app.py:663-686](file://backend/app.py#L663-L686)

#### 获取脚本执行日志 /api/scripts/<int:script_id>/executions/<int:execution_id>/log
- 方法与路径：GET /api/scripts/<id>/executions/<eid>/log
- 路径参数
  - script_id：脚本ID
  - execution_id：执行ID
- 响应结构（TCL脚本）
  - success：布尔
  - log_entries：结构化日志数组，每项包含
    - time、origin、level、content、content_type
  - log_type：tcl_structured
  - log_file：日志文件URL
  - script_type：tcl
  - execution_info：执行信息
    - script_name、status、executed_at、execution_time、executor、executor_ip
- 响应结构（Python脚本）
  - success：布尔
  - log_content：日志内容（可能为文本、JSON或解码后的文本）
  - log_type：text/json/decoded
  - log_file：ITC日志文件URL
  - script_type：python
  - execution_info：执行信息
- 日志获取差异
  - TCL脚本：直接从itc_log_file字段的URL获取XML，解析为结构化日志entries
  - Python脚本：调用ITC日志API，对返回内容进行base64解码与格式化处理
- 错误处理
  - 缺少日志查询所需信息：返回400
  - ITC日志获取失败：返回500及错误信息
  - XML解析失败：回退为原始XML内容

**章节来源**
- [app.py:387-661](file://backend/app.py#L387-L661)

### 数据模型与字段说明
- TestScript（测试脚本）
  - 字段：id、point_id、version、script_name、script_path、status、execution_time、error_message、failure_category、execution_count、last_run
  - 关系：属于某个测试点，拥有多个执行历史
- ScriptExecution（脚本执行历史）
  - 字段：id、script_id、status、execution_time、error_message、failure_category、task_id、test_env_ip、executed_at、itc_*（ITC相关字段）
  - 关系：属于某个脚本
- AIAnalysisResult（AI分析结果）
  - 字段：id、script_id、execution_id、category、reason、suggestion、confidence、error_message、log_excerpt、ai_response、status、created_at、analyzed_at
  - 关系：属于某个脚本与执行记录

```mermaid
erDiagram
TEST_SCRIPT {
int id PK
int point_id
string version
string script_name
string script_path
string status
float execution_time
text error_message
string failure_category
int execution_count
datetime last_run
}
SCRIPT_EXECUTION {
int id PK
int script_id FK
string status
float execution_time
text error_message
string failure_category
string task_id
string test_env_ip
datetime executed_at
string itc_script_id
string itc_feature_id
string itc_feature_name
string itc_log_file
string itc_executor
string itc_executor_ip
int itc_begin_time
int itc_end_time
text itc_ng_reason
string itc_topo_file
}
AI_ANALYSIS_RESULT {
int id PK
int script_id FK
int execution_id FK
string category
text reason
text suggestion
float confidence
text error_message
text log_excerpt
text ai_response
string status
datetime created_at
datetime analyzed_at
}
TEST_SCRIPT ||--o{ SCRIPT_EXECUTION : "拥有"
TEST_SCRIPT ||--o{ AI_ANALYSIS_RESULT : "被分析"
SCRIPT_EXECUTION ||--o{ AI_ANALYSIS_RESULT : "关联"
```

**图示来源**
- [models.py:35-160](file://backend/models.py#L35-L160)

**章节来源**
- [models.py:35-160](file://backend/models.py#L35-L160)

### AI分析结果集成
- 在获取脚本详情时，同时返回最近一次AI分析结果（若存在），包含类别、原因、建议、置信度等字段。
- AI分析服务基于智谱AI API，支持批量分析与结果存储，便于后续查询与统计。

**章节来源**
- [app.py:339-343](file://backend/app.py#L339-L343)
- [ai_analysis_service.py:45-98](file://backend/ai_analysis_service.py#L45-L98)

### 任务管理与重跑API（补充）
- 任务管理API提供手动同步、重跑触发、AI分析触发等功能，便于在脚本管理之外进行批量操作与监控。
- 重跑API提供任务列表、详情、取消、重试等接口，支持分页与状态筛选。

**章节来源**
- [task_management_api.py:130-770](file://backend/task_management_api.py#L130-L770)
- [rerun_api.py:13-232](file://backend/rerun_api.py#L13-L232)

## 依赖分析
- 组件耦合
  - app.py依赖models.py中的数据模型，用于查询脚本、执行历史与AI分析结果。
  - 日志获取依赖ITC服务，TCL脚本直接请求itc_log_file，Python脚本调用ITC日志API。
  - 任务管理与重跑API依赖models.py中的任务与脚本模型。
- 外部依赖
  - ITC日志服务：用于获取Python脚本日志与TCL脚本XML日志。
  - 智谱AI服务：用于AI分析失败原因。

```mermaid
graph LR
APP["app.py"] --> MODELS["models.py"]
APP --> ITC["ITC日志服务"]
TM_API["task_management_api.py"] --> MODELS
TM_API --> AI["ai_analysis_service.py"]
RERUN["rerun_api.py"] --> MODELS
```

**图示来源**
- [app.py:1-20](file://backend/app.py#L1-L20)
- [task_management_api.py:1-12](file://backend/task_management_api.py#L1-L12)
- [rerun_api.py:1-10](file://backend/rerun_api.py#L1-L10)

**章节来源**
- [app.py:1-20](file://backend/app.py#L1-L20)
- [task_management_api.py:1-12](file://backend/task_management_api.py#L1-L12)
- [rerun_api.py:1-10](file://backend/rerun_api.py#L1-L10)

## 性能考虑
- 分页查询：脚本列表接口支持分页，建议合理设置per_page，避免一次性返回过多数据。
- 关联查询优化：在查询脚本详情时，通过关联AI分析结果与执行历史，减少多次查询。
- ITC日志获取：TCL脚本直接请求XML，Python脚本进行base64解码与格式化，注意网络延迟与超时设置。
- 数据清理：系统自动清理旧执行记录，避免数据库膨胀影响查询性能。

[本节为通用指导，无需特定文件引用]

## 故障排查指南
- 404未找到
  - 脚本或执行记录不存在：检查script_id与execution_id是否正确。
- 400参数错误
  - Python脚本日志查询缺少必要ITC信息（模块名、任务ID、脚本ID）。
- 500服务器错误
  - ITC日志获取失败或XML解析异常；检查网络连通性与ITC服务状态。
- 日志内容异常
  - TCL脚本：若XML解析失败，返回原始XML内容；检查itc_log_file格式。
  - Python脚本：若base64解码失败，尝试不同编码方式；检查ITC返回格式。

**章节来源**
- [app.py:505-515](file://backend/app.py#L505-L515)
- [app.py:651-661](file://backend/app.py#L651-L661)

## 结论
本文档系统梳理了测试脚本管理的API接口，覆盖脚本查询、详情、执行历史与日志获取等核心能力，并对TCL与Python脚本的日志差异进行了说明。通过合理的参数使用与错误处理，可稳定地获取脚本执行状态与日志信息，辅助问题定位与自动化重跑。

[本节为总结，无需特定文件引用]

## 附录

### API使用示例
- 获取脚本列表
  - GET /api/scripts?version=V9&status=fail&page=1&per_page=50
- 获取脚本详情
  - GET /api/scripts/123
- 获取执行历史
  - GET /api/scripts/123/executions?limit=50
- 获取执行日志（TCL）
  - GET /api/scripts/123/executions/456/log
- 获取执行日志（Python）
  - GET /api/scripts/123/executions/456/log

[本节为示例说明，无需特定文件引用]