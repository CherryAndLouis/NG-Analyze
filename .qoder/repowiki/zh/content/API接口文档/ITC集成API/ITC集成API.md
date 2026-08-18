# ITC集成API

<cite>
**本文档引用的文件**
- [itcApi.py](file://backend/itcApi.py)
- [sync_itc_results.py](file://backend/sync_itc_results.py)
- [models.py](file://backend/models.py)
- [app.py](file://backend/app.py)
- [task_management_api.py](file://backend/task_management_api.py)
- [config.py](file://backend/config.py)
- [test_log_api.py](file://backend/test_log_api.py)
- [diagnose_log_issue.py](file://backend/diagnose_log_issue.py)
- [check_executions.py](file://backend/check_executions.py)
- [check_script_status.py](file://backend/check_script_status.py)
- [failure_categories.py](file://backend/failure_categories.py)
- [rerun_config.py](file://backend/rerun_config.py)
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
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件为ITC执行平台集成的API接口文档，涵盖与ITC系统交互的接口设计、认证机制、数据映射关系、日志解析策略以及错误处理与重试策略。文档面向开发与运维人员，帮助快速理解并集成ITC API，实现任务同步、日志获取与状态更新等功能。

## 项目结构
后端采用Flask框架，主要模块包括：
- ITC API客户端封装：负责与ITC任务管理与脚本执行接口通信
- 数据同步服务：从ITC拉取任务与脚本执行结果，写入本地数据库
- Web API：提供前端访问的REST接口，包括日志获取、任务同步等
- 数据模型：定义数据库表结构，支持任务、脚本与执行历史的持久化
- 辅助工具：日志诊断、状态检查、失败分类等

```mermaid
graph TB
subgraph "后端服务"
FlaskApp["Flask 应用<br/>app.py"]
TaskAPI["任务管理API<br/>task_management_api.py"]
ITCClient["ITC客户端<br/>itcApi.py"]
SyncService["结果同步服务<br/>sync_itc_results.py"]
Models["数据模型<br/>models.py"]
Config["配置<br/>config.py"]
end
subgraph "外部系统"
ITCServer["ITC执行平台"]
end
FlaskApp --> TaskAPI
TaskAPI --> SyncService
SyncService --> ITCClient
ITCClient --> ITCServer
TaskAPI --> Models
SyncService --> Models
FlaskApp --> Config
```

**图表来源**
- [app.py:1-93](file://backend/app.py#L1-L93)
- [task_management_api.py:1-120](file://backend/task_management_api.py#L1-L120)
- [itcApi.py:32-50](file://backend/itcApi.py#L32-L50)
- [sync_itc_results.py:12-17](file://backend/sync_itc_results.py#L12-L17)
- [models.py:35-94](file://backend/models.py#L35-L94)
- [config.py:1-22](file://backend/config.py#L1-L22)

**章节来源**
- [app.py:1-93](file://backend/app.py#L1-L93)
- [task_management_api.py:1-120](file://backend/task_management_api.py#L1-L120)
- [itcApi.py:32-50](file://backend/itcApi.py#L32-L50)
- [sync_itc_results.py:12-17](file://backend/sync_itc_results.py#L12-L17)
- [models.py:35-94](file://backend/models.py#L35-L94)
- [config.py:1-22](file://backend/config.py#L1-L22)

## 核心组件
- ITC客户端类：封装ITC任务查询、脚本列表获取、任务详情查询等HTTP接口
- 结果同步服务：批量获取ITC任务与脚本执行结果，映射到本地数据库表
- Web API：提供日志获取、手动同步、重跑触发等接口
- 数据模型：定义ITC任务、测试脚本、执行历史等表结构
- 配置管理：数据库与ITC接口的基础URL、超时等参数

**章节来源**
- [itcApi.py:32-133](file://backend/itcApi.py#L32-L133)
- [sync_itc_results.py:41-406](file://backend/sync_itc_results.py#L41-L406)
- [app.py:480-679](file://backend/app.py#L480-L679)
- [models.py:35-94](file://backend/models.py#L35-L94)
- [config.py:16-22](file://backend/config.py#L16-L22)

## 架构概览
ITC集成采用“同步+查询”的双通道架构：
- 同步通道：定时或手动触发，从ITC批量拉取任务与脚本执行结果，写入本地数据库
- 查询通道：前端通过Web API按需获取日志、执行历史等信息，支持TCL与Python脚本的不同解析策略

```mermaid
sequenceDiagram
participant Client as "前端/客户端"
participant API as "Web API<br/>app.py"
participant Sync as "同步服务<br/>sync_itc_results.py"
participant ITC as "ITC执行平台"
participant DB as "本地数据库"
Client->>API : GET /api/scripts/{script_id}/executions/{execution_id}/log
API->>DB : 查询执行记录
API->>ITC : 根据脚本类型调用不同日志接口
ITC-->>API : 返回日志内容
API-->>Client : 返回统一格式的日志响应
Client->>API : POST /api/task-management/sync
API->>Sync : 触发同步流程
Sync->>ITC : 获取任务列表与脚本结果
ITC-->>Sync : 返回ITC数据
Sync->>DB : 写入任务与执行历史
Sync-->>API : 返回同步结果
API-->>Client : 返回同步状态
```

**图表来源**
- [app.py:480-679](file://backend/app.py#L480-L679)
- [sync_itc_results.py:41-406](file://backend/sync_itc_results.py#L41-L406)
- [task_management_api.py:130-168](file://backend/task_management_api.py#L130-L168)

## 详细组件分析

### ITC客户端类（itcTaskOperation）
职责：
- 定义ITC任务管理与脚本查询的HTTP端点
- 提供任务列表、任务详情、脚本列表的查询方法
- 统一请求头与基础URL配置

关键接口：
- 获取自定义任务列表：POST /api/consumer/sec/RdTestiTCTaskManageService_no/tasks
- 根据任务ID获取任务详情：GET /api/consumer/sec/RdTestiTCTaskManageService_no/task/info?taskId={taskId}
- 获取任务下的脚本列表：GET /api/consumer/sec/RdTestiTCTaskManageService_no/task/scripts?taskId={taskId}

请求参数与响应：
- 请求头：Accept、Accept-Encoding、Accept-Language、Connection、Content-Type等
- 任务列表查询：pageNum、pageSize、taskNameList、sortBy、sortOrder
- 任务详情查询：taskId
- 脚本列表查询：taskId

错误处理：
- JSON解析失败时返回空结果并打印错误信息

**章节来源**
- [itcApi.py:32-133](file://backend/itcApi.py#L32-L133)

### 结果同步服务（sync_all_results）
职责：
- 批量获取ITC任务与脚本执行结果
- 将ITC字段映射到本地数据库表
- 更新任务统计表与脚本执行历史表
- 控制每次同步的最近N次任务

核心流程：
1) 获取任务模式列表与最近N次任务
2) 遍历任务，获取脚本列表并解析状态
3) 构建脚本执行记录映射
4) 批量更新数据库：删除旧任务记录、更新或创建任务统计、更新脚本状态与执行历史
5) 异步清理旧执行记录（仅保留最近10条）

ITC字段映射：
- 任务级别：task_id、status、total_scripts、passed_scripts、failed_scripts、created_at
- 脚本级别：status、execution_time、error_message、test_env_ip、executed_at
- ITC详细字段：itc_script_id、itc_feature_id、itc_feature_name、itc_log_file、itc_executor、itc_executor_ip、itc_begin_time、itc_end_time、itc_ng_reason、itc_topo_file

状态映射：
- ITC状态：执行完毕→completed，执行中→running，等待执行→pending，执行失败→failed
- ITC脚本结果：OK→pass，NG/ERROR→fail，SKIP→skip

时间戳处理：
- 优先使用脚本的beginTime（毫秒），其次endTime，最后executeTime

**章节来源**
- [sync_itc_results.py:41-406](file://backend/sync_itc_results.py#L41-L406)

### Web API（日志获取与任务管理）
职责：
- 提供日志获取接口，支持TCL与Python脚本的不同解析策略
- 提供手动同步ITC结果的接口
- 提供AI分析相关的日志获取辅助方法

日志获取接口：
- 路径：GET /api/scripts/{script_id}/executions/{execution_id}/log
- 参数：script_id、execution_id
- 响应：统一的JSON结构，包含success、log_content、log_type、script_type、execution_info等

TCL脚本日志解析：
- 直接从itc_log_file下载XML内容
- 若XML解析失败，返回原始内容并标记为xml_raw

Python脚本日志解析：
- 调用ITC日志API：http://rdtest.h3c.com/kong/RdTestiTCExecutorService/task/log
- 支持多种返回格式：JSON、字符串、列表
- 自动base64解码与字符集处理（UTF-8、GBK）

手动同步接口：
- 路径：POST /api/task-management/sync
- 参数：version、task_patterns、recent_count
- 行为：在后台线程启动同步流程，避免阻塞

AI分析日志获取：
- 提供get_log_content_for_ai方法，支持TCL与Python脚本的日志内容提取
- 用于AI分析服务获取原始日志文本

**章节来源**
- [app.py:480-679](file://backend/app.py#L480-L679)
- [task_management_api.py:130-168](file://backend/task_management_api.py#L130-L168)
- [task_management_api.py:15-128](file://backend/task_management_api.py#L15-L128)

### 数据模型（Models）
职责：
- 定义ITC任务、测试脚本、执行历史等表结构
- 支持ITC详细字段的存储与查询

关键表：
- ITCTask：存储ITC任务统计信息（任务ID、版本、状态、脚本总数、通过数、失败数、创建/更新时间）
- TestScript：存储测试脚本信息（脚本名称、路径、状态、执行时间、错误信息、失败分类、执行次数、最后运行时间）
- ScriptExecution：存储脚本执行历史（状态、执行时间、错误信息、失败分类、任务ID、测试环境IP、执行时间、ITC详细字段）

ITC字段：
- itc_script_id、itc_feature_id、itc_feature_name、itc_log_file、itc_executor、itc_executor_ip、itc_begin_time、itc_end_time、itc_ng_reason、itc_topo_file

**章节来源**
- [models.py:35-94](file://backend/models.py#L35-L94)

### 配置管理（Config）
职责：
- 提供数据库连接与ITC接口的基础URL配置
- 支持通过环境变量覆盖默认值

关键配置：
- 数据库：MYSQL_HOST、MYSQL_PORT、MYSQL_USER、MYSQL_PASSWORD、MYSQL_DATABASE
- ITC接口：ITC_API_URL
- 其他API：API_URL_SCRIPTS、API_URL_POINTS

**章节来源**
- [config.py:1-22](file://backend/config.py#L1-L22)

### 辅助工具
- test_log_api：测试日志API返回的数据结构
- diagnose_log_issue：诊断日志显示问题，检查ITC字段填充情况
- check_executions：检查数据库中的脚本执行记录统计
- check_script_status：验证test_scripts表中的状态与最近一次执行结果一致性
- failure_categories：失败原因分类定义与分析

**章节来源**
- [test_log_api.py:1-120](file://backend/test_log_api.py#L1-L120)
- [diagnose_log_issue.py:1-167](file://backend/diagnose_log_issue.py#L1-L167)
- [check_executions.py:1-39](file://backend/check_executions.py#L1-L39)
- [check_script_status.py:1-113](file://backend/check_script_status.py#L1-L113)
- [failure_categories.py:1-62](file://backend/failure_categories.py#L1-L62)

## 依赖关系分析

```mermaid
graph TB
ITC["itcApi.py<br/>itcTaskOperation"]
Sync["sync_itc_results.py<br/>sync_all_results"]
App["app.py<br/>Flask应用"]
TaskAPI["task_management_api.py<br/>任务管理API"]
Models["models.py<br/>数据模型"]
Config["config.py<br/>配置"]
App --> TaskAPI
TaskAPI --> Sync
Sync --> ITC
TaskAPI --> Models
Sync --> Models
App --> Config
```

**图表来源**
- [itcApi.py:32-133](file://backend/itcApi.py#L32-L133)
- [sync_itc_results.py:12-17](file://backend/sync_itc_results.py#L12-L17)
- [app.py:1-27](file://backend/app.py#L1-L27)
- [task_management_api.py:1-11](file://backend/task_management_api.py#L1-L11)
- [models.py:1-5](file://backend/models.py#L1-L5)
- [config.py:1-3](file://backend/config.py#L1-L3)

**章节来源**
- [itcApi.py:32-133](file://backend/itcApi.py#L32-L133)
- [sync_itc_results.py:12-17](file://backend/sync_itc_results.py#L12-L17)
- [app.py:1-27](file://backend/app.py#L1-L27)
- [task_management_api.py:1-11](file://backend/task_management_api.py#L1-L11)
- [models.py:1-5](file://backend/models.py#L1-L5)
- [config.py:1-3](file://backend/config.py#L1-L3)

## 性能考虑
- 批量更新：同步服务采用批量更新策略，减少数据库往返次数
- 异步清理：清理旧执行记录在后台进行，避免阻塞主流程
- 连接池与超时：数据库连接池大小与回收周期配置，ITC日志API设置超时
- 字段映射优化：优先使用ITC提供的beginTime作为执行时间，提升准确性

[本节为通用性能讨论，无需具体文件分析]

## 故障排查指南

常见问题与解决方案：
- 日志显示“无日志”：检查ITC字段是否完整（itc_feature_name、task_id、itc_script_id），可通过诊断工具查看字段填充情况
- TCL日志解析失败：若XML解析异常，系统会回退到原始内容；检查itc_log_file是否可访问
- Python日志获取失败：确认ITC日志API可达，检查模块名、任务ID与脚本ID参数
- 手动同步失败：检查同步接口参数与ITC返回数据结构，查看应用日志中的错误堆栈

调试步骤：
1) 使用诊断工具检查最近执行记录与字段填充情况
2) 通过测试脚本验证日志API返回结构
3) 手动触发同步并观察数据库更新
4) 检查失败分类是否正确，必要时调整分类规则

**章节来源**
- [diagnose_log_issue.py:13-167](file://backend/diagnose_log_issue.py#L13-L167)
- [test_log_api.py:19-120](file://backend/test_log_api.py#L19-L120)
- [task_management_api.py:130-168](file://backend/task_management_api.py#L130-L168)

## 结论
本ITC集成方案通过清晰的模块划分与统一的API设计，实现了任务同步、日志获取与状态更新的完整闭环。通过对TCL与Python脚本的不同解析策略，满足多样化的日志需求；通过批量更新与异步清理机制，保证了系统的高性能与稳定性。配合完善的故障排查工具，能够快速定位并解决集成过程中的问题。

[本节为总结性内容，无需具体文件分析]

## 附录

### API定义与调用方式

- 获取脚本执行历史
  - 方法：GET
  - 路径：/api/scripts/{script_id}/executions
  - 查询参数：limit（默认20）
  - 响应：执行历史数组，包含状态、执行时间、错误信息、失败分类、任务ID、测试环境IP、执行时间、ITC详细信息

- 获取脚本执行日志
  - 方法：GET
  - 路径：/api/scripts/{script_id}/executions/{execution_id}/log
  - 响应：统一JSON结构
    - success: 布尔值
    - log_content: 日志内容（字符串或结构化数据）
    - log_type: 文本类型（text、json、decoded、xml_raw）
    - script_type: 脚本类型（tcl、python）
    - execution_info: 执行信息（脚本名称、状态、执行时间、执行时间、执行器、执行器IP）

- 手动同步ITC结果
  - 方法：POST
  - 路径：/api/task-management/sync
  - 请求体参数：
    - version: 版本号（默认V9）
    - task_patterns: 任务名称模式列表（可选）
    - recent_count: 同步最近N次任务（默认10）
  - 响应：同步任务启动状态

- 获取AI分析结果列表
  - 方法：GET
  - 路径：/api/task-management/ai-analysis/results
  - 查询参数：category、status、page、per_page
  - 响应：分页结果，包含脚本ID、脚本名称、类别、原因、建议、置信度、状态、创建/分析时间

- 获取AI分析统计
  - 方法：GET
  - 路径：/api/task-management/ai-analysis/statistics
  - 响应：总体统计与类别统计

**章节来源**
- [app.py:663-679](file://backend/app.py#L663-L679)
- [app.py:480-679](file://backend/app.py#L480-L679)
- [task_management_api.py:130-168](file://backend/task_management_api.py#L130-L168)
- [task_management_api.py:621-728](file://backend/task_management_api.py#L621-L728)

### 数据映射关系

ITC任务与本地系统的映射：
- ITC任务ID → 本地ITCTask.task_id
- ITC任务状态 → 本地ITCTask.status（执行完毕→completed，执行中→running，等待执行→pending，执行失败→failed）
- ITC脚本执行结果 → 本地ScriptExecution.status（OK→pass，NG/ERROR→fail，SKIP→skip）

ITC字段到本地字段映射：
- itc_script_id → ScriptExecution.itc_script_id
- itc_feature_id → ScriptExecution.itc_feature_id
- itc_feature_name → ScriptExecution.itc_feature_name
- itc_log_file → ScriptExecution.itc_log_file
- itc_executor → ScriptExecution.itc_executor
- itc_executor_ip → ScriptExecution.itc_executor_ip
- itc_begin_time → ScriptExecution.itc_begin_time
- itc_end_time → ScriptExecution.itc_end_time
- itc_ng_reason → ScriptExecution.itc_ng_reason
- itc_topo_file → ScriptExecution.itc_topo_file

**章节来源**
- [sync_itc_results.py:141-204](file://backend/sync_itc_results.py#L141-L204)
- [models.py:55-80](file://backend/models.py#L55-L80)

### TCL脚本与Python脚本的日志解析机制

- TCL脚本
  - 直接从itc_log_file下载XML内容
  - 若XML解析失败，返回原始内容并标记为xml_raw
  - 适用于需要原始XML日志的场景

- Python脚本
  - 调用ITC日志API，传入module、taskId、scriptIds参数
  - 支持多种返回格式：JSON、字符串、列表
  - 自动base64解码与字符集处理（UTF-8、GBK）
  - 适用于结构化日志或需要统一格式的场景

**章节来源**
- [app.py:480-679](file://backend/app.py#L480-L679)
- [task_management_api.py:15-128](file://backend/task_management_api.py#L15-L128)

### 错误处理与重试策略

- ITC客户端
  - JSON解析失败时返回空结果并打印错误信息
  - 建议在上层调用中进行重试与降级处理

- 日志获取
  - TCL：XML解析失败时回退到原始内容
  - Python：多字符集解码与base64解码，失败时返回原文
  - 设置超时时间，避免长时间阻塞

- 手动同步
  - 在后台线程执行，避免阻塞主线程
  - 数据库事务分批提交，异常时回滚

- 自动重跑服务
  - 固定5小时任务超时，超时后标记失败
  - 支持最大重试次数与并发控制
  - 任务状态轮询与超时处理

**章节来源**
- [itcApi.py:60-66](file://backend/itcApi.py#L60-L66)
- [app.py:487-504](file://backend/app.py#L487-L504)
- [app.py:511-515](file://backend/app.py#L511-L515)
- [app.py:531-661](file://backend/app.py#L531-L661)
- [task_management_api.py:150-158](file://backend/task_management_api.py#L150-L158)
- [auto_rerun_service.py:590-589](file://backend/auto_rerun_service.py#L590-L589)
- [rerun_config.py:32-39](file://backend/rerun_config.py#L32-L39)