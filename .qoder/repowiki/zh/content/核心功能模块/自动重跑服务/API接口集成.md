# API接口集成

<cite>
**本文引用的文件**
- [app.py](file://backend/app.py)
- [task_management_api.py](file://backend/task_management_api.py)
- [rerun_api.py](file://backend/rerun_api.py)
- [models.py](file://backend/models.py)
- [itcApi.py](file://backend/itcApi.py)
- [auto_rerun_service.py](file://backend/auto_rerun_service.py)
- [sync_itc_results.py](file://backend/sync_itc_results.py)
- [config.py](file://backend/config.py)
- [rerun_config.py](file://backend/rerun_config.py)
- [requirements.txt](file://backend/requirements.txt)
- [README.md](file://README.md)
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
本文件面向API接口集成，围绕“重跑服务”与“ITC执行平台”的对接，系统化梳理任务提交、状态查询与结果获取的API集成方案。内容涵盖：
- API调用协议与数据格式规范
- 认证方式与请求参数构造
- 响应解析与错误处理机制
- 完整使用示例（以路径形式给出）
- 性能优化、重试策略与故障恢复
- 版本兼容性与升级注意事项

## 项目结构
后端采用Flask微服务架构，通过蓝图注册对外API，并通过统一的数据库模型与服务层协调ITC交互。

```mermaid
graph TB
subgraph "前端"
FE["Web界面<br/>dashboard/ng_analysis/specifications/task_management"]
end
subgraph "后端"
APP["Flask应用<br/>app.py"]
TM_API["任务管理API<br/>task_management_api.py"]
RR_API["重跑API<br/>rerun_api.py"]
MODELS["数据模型<br/>models.py"]
ITC["ITC接口封装<br/>itcApi.py"]
ARS["自动重跑服务<br/>auto_rerun_service.py"]
SYNC["ITC结果同步<br/>sync_itc_results.py"]
CFG["配置中心<br/>config.py / rerun_config.py"]
end
FE --> APP
APP --> TM_API
APP --> RR_API
TM_API --> MODELS
RR_API --> MODELS
TM_API --> ITC
RR_API --> ITC
ARS --> ITC
SYNC --> ITC
ARS --> MODELS
SYNC --> MODELS
APP --> CFG
ARS --> CFG
```

图示来源
- [app.py:12-28](file://backend/app.py#L12-L28)
- [task_management_api.py:11-12](file://backend/task_management_api.py#L11-L12)
- [rerun_api.py:10](file://backend/rerun_api.py#L10)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [itcApi.py:32-49](file://backend/itcApi.py#L32-L49)
- [auto_rerun_service.py:71-94](file://backend/auto_rerun_service.py#L71-L94)
- [sync_itc_results.py:16](file://backend/sync_itc_results.py#L16)
- [config.py:3-22](file://backend/config.py#L3-L22)
- [rerun_config.py:11-50](file://backend/rerun_config.py#L11-L50)

章节来源
- [app.py:12-28](file://backend/app.py#L12-L28)
- [README.md:446-538](file://README.md#L446-L538)

## 核心组件
- Flask应用与蓝图
  - 应用入口与CORS配置，注册任务管理与重跑API蓝图。
- 数据模型
  - 统一的数据库模型支撑任务、脚本、执行记录与AI分析结果的持久化。
- ITC接口封装
  - 提供任务查询、脚本列表与任务详情等基础能力。
- 自动重跑服务
  - 负责识别失败/未执行脚本、提交任务、轮询状态、超时与重试处理。
- ITC结果同步
  - 批量拉取ITC任务与脚本结果，写入数据库并清理旧记录。

章节来源
- [app.py:12-28](file://backend/app.py#L12-L28)
- [models.py:35-160](file://backend/models.py#L35-L160)
- [itcApi.py:32-133](file://backend/itcApi.py#L32-L133)
- [auto_rerun_service.py:71-811](file://backend/auto_rerun_service.py#L71-L811)
- [sync_itc_results.py:41-432](file://backend/sync_itc_results.py#L41-L432)

## 架构总览
系统通过API层对外暴露任务管理与重跑能力，内部通过服务层与ITC交互，同时维护本地数据库以支持查询与统计。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant API as "任务管理API"
participant Service as "AutoRerunService"
participant ITC as "ITC执行平台"
participant DB as "数据库"
Client->>API : POST "/api/task-management/rerun/trigger"<br/>Body : {version, task_type, script_ids, min_fail_rate}
API->>Service : 触发重跑逻辑
Service->>Service : 识别失败/未执行脚本
Service->>ITC : 提交任务(脚本路径分组)
ITC-->>Service : 返回任务ID列表
Service->>DB : 写入重跑任务与脚本明细
Service->>DB : 更新任务状态为running
loop 定时轮询
Service->>ITC : 查询任务结果
ITC-->>Service : 脚本执行结果
Service->>DB : 合并结果并更新统计
end
Service->>DB : 标记完成或失败
API-->>Client : 返回任务ID与状态
```

图示来源
- [task_management_api.py:170-317](file://backend/task_management_api.py#L170-L317)
- [auto_rerun_service.py:233-334](file://backend/auto_rerun_service.py#L233-L334)
- [auto_rerun_service.py:590-641](file://backend/auto_rerun_service.py#L590-L641)
- [models.py:95-127](file://backend/models.py#L95-L127)

## 详细组件分析

### 任务提交接口（提交到ITC）
- 接口定位
  - 由任务管理API触发，内部调用自动重跑服务提交任务。
- 请求参数
  - version: 版本号（默认V9）
  - task_type: 任务类型（failed/not_executed/all）
  - script_ids: 指定脚本ID列表（可选）
  - min_fail_rate: 最小失败率阈值（可选，默认0.5）
- 参数构造
  - 若未指定script_ids，则通过服务自动识别失败或未执行脚本。
  - 服务将脚本路径按SVN基础路径分组后提交。
- 响应
  - 成功返回任务ID与提示；失败返回错误信息。
- 示例路径
  - [触发重跑请求示例:170-317](file://backend/task_management_api.py#L170-L317)
  - [提交任务实现示例:233-282](file://backend/auto_rerun_service.py#L233-L282)

章节来源
- [task_management_api.py:170-317](file://backend/task_management_api.py#L170-L317)
- [auto_rerun_service.py:194-282](file://backend/auto_rerun_service.py#L194-L282)

### 状态查询接口（查询ITC任务结果）
- 接口定位
  - 自动重跑服务定时轮询ITC任务状态。
- 请求参数
  - 通过任务ID查询任务详情与脚本列表。
- 响应解析
  - 统计完成数、通过数、失败数，并提取脚本执行详情。
- 示例路径
  - [查询任务结果实现:283-334](file://backend/auto_rerun_service.py#L283-L334)
  - [ITC任务详情与脚本列表:67-94](file://backend/itcApi.py#L67-L94)

章节来源
- [auto_rerun_service.py:283-334](file://backend/auto_rerun_service.py#L283-L334)
- [itcApi.py:67-94](file://backend/itcApi.py#L67-L94)

### 结果获取接口（ITC日志与脚本详情）
- 接口定位
  - 通过任务ID与脚本ID获取日志内容，支持TCL与Python两类脚本。
- 请求参数
  - module: 特性名称
  - taskId: ITC任务ID
  - scriptIds: ITC脚本ID
- 响应解析
  - 支持JSON、文本、Base64编码等多种格式，自动解码并结构化输出。
- 示例路径
  - [获取日志实现（Python脚本）:524-661](file://backend/task_management_api.py#L524-L661)
  - [获取日志实现（TCL脚本）:405-516](file://backend/task_management_api.py#L405-L516)

章节来源
- [task_management_api.py:405-661](file://backend/task_management_api.py#L405-L661)

### 重跑任务管理API
- 接口清单
  - GET /api/rerun/tasks：分页获取重跑任务列表
  - GET /api/rerun/tasks/<id>：获取任务详情与脚本明细
  - POST /api/rerun/tasks/<id>/cancel：取消任务
  - POST /api/rerun/tasks/<id>/retry：手动重试
  - POST /api/rerun/start：手动启动重跑
  - GET /api/rerun/statistics：获取统计信息
- 请求与响应
  - 查询参数与分页控制；响应包含任务状态、进度、脚本明细等。
- 示例路径
  - [重跑任务API实现:13-232](file://backend/rerun_api.py#L13-L232)

章节来源
- [rerun_api.py:13-232](file://backend/rerun_api.py#L13-L232)

### 任务管理API（手动同步、触发重跑、AI分析）
- 接口清单
  - POST /api/task-management/sync：手动同步ITC结果
  - POST /api/task-management/rerun/trigger：手动触发重跑
  - GET /api/task-management/rerun/tasks：获取所有重跑任务
  - GET /api/task-management/rerun/tasks/<id>：获取任务详情
  - POST /api/task-management/ai-analysis/trigger：触发AI分析
  - GET /api/task-management/ai-analysis/results：获取AI分析结果
  - GET /api/task-management/statistics：获取任务管理统计
- 请求与响应
  - 支持过滤、分页与聚合统计；AI分析支持强制重新分析。
- 示例路径
  - [手动同步实现:130-168](file://backend/task_management_api.py#L130-L168)
  - [触发重跑实现:170-317](file://backend/task_management_api.py#L170-L317)
  - [AI分析实现:432-761](file://backend/task_management_api.py#L432-L761)

章节来源
- [task_management_api.py:130-761](file://backend/task_management_api.py#L130-L761)

### 数据模型与关系
```mermaid
classDiagram
class TestScript {
+int id
+string script_name
+string script_path
+string status
+float execution_time
+string error_message
+string failure_category
+int execution_count
+datetime last_run
}
class ScriptExecution {
+int id
+int script_id
+string status
+float execution_time
+string error_message
+string failure_category
+string task_id
+string test_env_ip
+datetime executed_at
+string itc_script_id
+string itc_feature_name
+string itc_log_file
+string itc_executor
+string itc_executor_ip
+int itc_begin_time
+int itc_end_time
+string itc_ng_reason
+string itc_topo_file
}
class RerunTask {
+int id
+string task_type
+string status
+string itc_task_id
+int total_scripts
+int completed_scripts
+int passed_scripts
+int failed_scripts
+int retry_count
+datetime created_at
+datetime updated_at
+datetime completed_at
}
class RerunTaskScript {
+int id
+int rerun_task_id
+int script_id
+string script_path
+string status
+datetime created_at
+datetime updated_at
}
class ITCTask {
+int id
+string task_id
+string version
+string status
+int total_scripts
+int passed_scripts
+int failed_scripts
+datetime created_at
+datetime updated_at
}
class AIAnalysisResult {
+int id
+int script_id
+int? execution_id
+string? category
+string? reason
+string? suggestion
+float confidence
+string? error_message
+string? log_excerpt
+string? ai_response
+string status
+datetime created_at
+datetime analyzed_at
}
TestScript "1" o-- "many" ScriptExecution : "执行历史"
TestScript "1" o-- "many" RerunTaskScript : "重跑关联"
RerunTask "1" o-- "many" RerunTaskScript : "包含"
TestScript "1" ||--o{ AIAnalysisResult : "被分析"
ScriptExecution "1" ||--o{ AIAnalysisResult : "关联"
```

图示来源
- [models.py:35-160](file://backend/models.py#L35-L160)

章节来源
- [models.py:35-160](file://backend/models.py#L35-L160)

## 依赖分析
- 外部依赖
  - Flask、Flask-SQLAlchemy、APScheduler、requests、PyMySQL、Flask-CORS、python-dotenv、openpyxl。
- 内部依赖
  - API蓝图依赖数据模型与服务层；服务层依赖ITC接口封装与配置文件；同步模块依赖ITC接口封装。

```mermaid
graph LR
REQ["requirements.txt"] --> FLASK["Flask"]
REQ --> SQLA["Flask-SQLAlchemy"]
REQ --> APS["APScheduler"]
REQ --> REQMOD["requests"]
REQ --> PYMS["PyMySQL"]
REQ --> CORS["Flask-CORS"]
REQ --> DOTENV["python-dotenv"]
REQ --> XLR["openpyxl"]
APP["app.py"] --> FLASK
APP --> SQLA
APP --> CORS
TM["task_management_api.py"] --> REQMOD
RR["rerun_api.py"] --> SQLA
ARS["auto_rerun_service.py"] --> REQMOD
ARS --> APS
SYNC["sync_itc_results.py"] --> REQMOD
CFG["config.py"] --> PYMS
RCFG["rerun_config.py"] --> APS
```

图示来源
- [requirements.txt:1-9](file://backend/requirements.txt#L1-L9)
- [app.py:1-20](file://backend/app.py#L1-L20)
- [task_management_api.py:1-12](file://backend/task_management_api.py#L1-L12)
- [rerun_api.py:1-10](file://backend/rerun_api.py#L1-L10)
- [auto_rerun_service.py:16-26](file://backend/auto_rerun_service.py#L16-L26)
- [sync_itc_results.py:6-14](file://backend/sync_itc_results.py#L6-L14)
- [config.py:3-22](file://backend/config.py#L3-L22)
- [rerun_config.py:1-50](file://backend/rerun_config.py#L1-L50)

章节来源
- [requirements.txt:1-9](file://backend/requirements.txt#L1-L9)
- [app.py:1-20](file://backend/app.py#L1-L20)

## 性能考虑
- 批量同步与去重
  - 同步模块按任务聚合脚本执行记录，减少重复写入。
- 分页与限制
  - API提供分页参数，避免一次性返回过多数据。
- 定时轮询与并发控制
  - 自动重跑服务限制最大并发任务数，避免ITC过载。
- 数据清理
  - 自动清理旧执行记录，保持数据库规模可控。
- 超时与重试
  - 固定5小时任务超时，失败任务支持有限重试。

章节来源
- [sync_itc_results.py:212-406](file://backend/sync_itc_results.py#L212-L406)
- [auto_rerun_service.py:745-773](file://backend/auto_rerun_service.py#L745-L773)
- [auto_rerun_service.py:518-589](file://backend/auto_rerun_service.py#L518-L589)
- [rerun_config.py:31-50](file://backend/rerun_config.py#L31-L50)

## 故障排查指南
- 重跑按钮无响应
  - 检查Flask应用运行状态、浏览器控制台错误与网络面板请求状态。
- 任务ID为空
  - 检查服务日志、ITC配置、脚本路径格式与Carbon服务器连通性。
- 同步失败
  - 核对ITC服务器地址、任务ID有效性与网络连通性。
- 脚本路径分组失败
  - 确认脚本路径包含完整HTTP URL，检查正则匹配结果。
- 数据库连接失败
  - 运行数据库初始化脚本，检查文件权限与路径配置。
- 日志查看
  - Flask应用日志、重跑服务日志、调度器日志。

章节来源
- [README.md:343-443](file://README.md#L343-L443)

## 结论
本集成方案通过清晰的API边界与服务层抽象，实现了与ITC执行平台的稳定对接。任务提交、状态查询与结果获取形成闭环，配合完善的错误处理、性能优化与故障恢复机制，满足日常运维与自动化重跑需求。建议在生产环境中结合定时调度与日志监控，持续保障系统稳定性。

## 附录

### API调用协议与数据格式规范
- 协议
  - HTTP/HTTPS，JSON请求与响应。
- 认证
  - 当前实现未显式携带认证头；如需认证，请在headers中补充相应字段。
- 请求头
  - Content-Type: application/json；Accept: application/json, text/plain, */*。
- 请求参数构造
  - 任务提交：脚本路径列表按SVN基础路径分组；任务类型与优先级可选。
  - 状态查询：传入任务ID；结果解析包含脚本总数、完成数、通过数、失败数。
  - 日志获取：传入特性名、任务ID与脚本ID；自动解码Base64与结构化输出。
- 响应解析
  - 统一返回JSON；错误时返回错误码与错误信息；成功时返回业务数据。

章节来源
- [itcApi.py:42-49](file://backend/itcApi.py#L42-L49)
- [task_management_api.py:524-661](file://backend/task_management_api.py#L524-L661)
- [auto_rerun_service.py:233-334](file://backend/auto_rerun_service.py#L233-L334)

### 错误处理机制
- ITC接口异常
  - 捕获JSON解析异常与HTTP异常，记录错误并返回空结果或错误信息。
- 数据库事务
  - 失败时回滚，保证一致性。
- 超时与重试
  - 固定5小时超时；失败任务支持最多3次重试。
- 日志与告警
  - 服务日志与应用日志双通道记录，便于定位问题。

章节来源
- [itcApi.py:60-66](file://backend/itcApi.py#L60-L66)
- [auto_rerun_service.py:518-589](file://backend/auto_rerun_service.py#L518-L589)
- [task_management_api.py:294-310](file://backend/task_management_api.py#L294-L310)

### 使用示例（以路径形式）
- 提交重跑任务
  - [触发重跑请求示例:170-317](file://backend/task_management_api.py#L170-L317)
  - [提交任务实现示例:233-282](file://backend/auto_rerun_service.py#L233-L282)
- 查询任务状态
  - [查询任务结果实现:283-334](file://backend/auto_rerun_service.py#L283-L334)
- 获取日志
  - [获取日志实现（Python脚本）:524-661](file://backend/task_management_api.py#L524-L661)
  - [获取日志实现（TCL脚本）:405-516](file://backend/task_management_api.py#L405-L516)
- 重跑任务管理
  - [重跑任务API实现:13-232](file://backend/rerun_api.py#L13-L232)

章节来源
- [task_management_api.py:170-317](file://backend/task_management_api.py#L170-L317)
- [auto_rerun_service.py:233-334](file://backend/auto_rerun_service.py#L233-L334)
- [task_management_api.py:405-661](file://backend/task_management_api.py#L405-L661)
- [rerun_api.py:13-232](file://backend/rerun_api.py#L13-L232)

### 性能优化建议
- 批量处理：同步与重跑均采用批量写入与去重策略。
- 并发控制：限制最大并发任务数，避免ITC压力过大。
- 缓存与索引：为常用查询建立索引，减少数据库压力。
- 超时与重试：固定超时与有限重试，避免长时间占用资源。

章节来源
- [sync_itc_results.py:212-406](file://backend/sync_itc_results.py#L212-L406)
- [auto_rerun_service.py:745-773](file://backend/auto_rerun_service.py#L745-L773)
- [rerun_config.py:31-50](file://backend/rerun_config.py#L31-L50)

### 重试策略与故障恢复
- 重试策略
  - 失败任务最多重试3次；重试前清理失败脚本状态并重新提交。
- 故障恢复
  - 超时任务统一标记为失败；失败脚本状态回写至TestScript表。
- 监控与告警
  - 定时轮询与日志记录，及时发现异常并恢复。

章节来源
- [auto_rerun_service.py:642-685](file://backend/auto_rerun_service.py#L642-L685)
- [auto_rerun_service.py:518-589](file://backend/auto_rerun_service.py#L518-L589)

### 版本兼容性与升级注意事项
- 配置可插拔
  - ITC提交API与响应字段可通过配置文件调整，避免硬编码。
- 兼容性保留
  - 旧格式任务ID与字段名兼容处理，降低升级成本。
- 升级建议
  - 升级前备份数据库；核对配置文件字段名；逐步替换旧接口调用。

章节来源
- [rerun_config.py:11-50](file://backend/rerun_config.py#L11-L50)
- [auto_rerun_service.py:608-615](file://backend/auto_rerun_service.py#L608-L615)