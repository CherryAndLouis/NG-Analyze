# AI分析API

<cite>
**本文档引用的文件**
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)
- [task_management_api.py](file://backend/task_management_api.py)
- [models.py](file://backend/models.py)
- [ai_analysis.js](file://static/js/ai_analysis.js)
- [ai_analysis.html](file://templates/ai_analysis.html)
- [debug_ai_api.py](file://backend/debug_ai_api.py)
- [test_ai_analysis.py](file://backend/test_ai_analysis.py)
- [add_ai_analysis_table.py](file://backend/add_ai_analysis_table.py)
- [config.py](file://backend/config.py)
- [HOW_TO_USE_AI_ANALYSIS.md](file://HOW_TO_USE_AI_ANALYSIS.md)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考虑](#性能考虑)
8. [故障排除指南](#故障排除指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件为AI智能分析功能的API接口文档，涵盖触发AI分析、查询AI分析结果、获取分析详情等端点。文档详细说明AI分析的调用方式与参数配置（包括版本号、任务ID、脚本ID列表、强制重新分析等），描述AI分析结果的数据结构（失败分类、原因分析、修复建议、置信度等字段），说明AI分析服务的集成方式与API调用限制，并提供质量评估与结果验证方法、使用示例与最佳实践建议。

## 项目结构
AI分析功能由后端Flask应用提供REST API，前端通过JavaScript与模板渲染页面，AI分析服务封装在独立的服务类中，数据库模型定义了AI分析结果的存储结构。

```mermaid
graph TB
subgraph "前端"
FE_HTML["ai_analysis.html"]
FE_JS["ai_analysis.js"]
end
subgraph "后端"
APP["app.py<br/>注册蓝图"]
TM_API["task_management_api.py<br/>AI分析API"]
AI_SERVICE["ai_analysis_service.py<br/>AI分析服务"]
MODELS["models.py<br/>数据库模型"]
CONFIG["config.py<br/>配置"]
end
subgraph "AI服务"
ZHIPU["智谱AI API<br/>open.bigmodel.cn"]
end
FE_HTML --> FE_JS
FE_JS --> TM_API
TM_API --> AI_SERVICE
TM_API --> MODELS
AI_SERVICE --> ZHIPU
APP --> TM_API
APP --> MODELS
APP --> CONFIG
```

**图表来源**
- [ai_analysis.html:1-127](file://templates/ai_analysis.html#L1-L127)
- [ai_analysis.js:1-666](file://static/js/ai_analysis.js#L1-L666)
- [task_management_api.py:1-1027](file://backend/task_management_api.py#L1-L1027)
- [ai_analysis_service.py:1-322](file://backend/ai_analysis_service.py#L1-L322)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [config.py:1-22](file://backend/config.py#L1-L22)

**章节来源**
- [ai_analysis.html:1-127](file://templates/ai_analysis.html#L1-L127)
- [ai_analysis.js:1-666](file://static/js/ai_analysis.js#L1-L666)
- [task_management_api.py:1-1027](file://backend/task_management_api.py#L1-L1027)
- [ai_analysis_service.py:1-322](file://backend/ai_analysis_service.py#L1-L322)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [config.py:1-22](file://backend/config.py#L1-L22)

## 核心组件
- AI分析服务类：封装与智谱AI的交互、提示词构建、响应解析、批量分析与默认结果处理。
- 任务管理API蓝图：提供触发AI分析、查询分析结果、统计信息、删除分析结果等端点。
- 数据库模型：定义AI分析结果表结构及关联关系。
- 前端页面与脚本：提供AI分析页面、触发分析对话框、结果展示与交互逻辑。
- 调试与测试工具：辅助验证AI API连通性与分析效果。

**章节来源**
- [ai_analysis_service.py:17-322](file://backend/ai_analysis_service.py#L17-L322)
- [task_management_api.py:432-728](file://backend/task_management_api.py#L432-L728)
- [models.py:129-160](file://backend/models.py#L129-L160)
- [ai_analysis.html:1-127](file://templates/ai_analysis.html#L1-L127)
- [ai_analysis.js:1-666](file://static/js/ai_analysis.js#L1-L666)
- [debug_ai_api.py:1-351](file://backend/debug_ai_api.py#L1-L351)
- [test_ai_analysis.py:1-57](file://backend/test_ai_analysis.py#L1-L57)

## 架构总览
AI分析流程从前端触发，后端API收集目标脚本，获取最近执行记录的日志，调用AI分析服务，最终将结果持久化到数据库并返回前端展示。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Front as "ai_analysis.js"
participant API as "task_management_api.py"
participant Service as "ai_analysis_service.py"
participant Zhipu as "智谱AI API"
participant DB as "models.py"
Client->>Front : 打开AI分析页面
Front->>API : POST /api/task-management/ai-analysis/trigger
API->>API : 收集脚本/任务/版本参数
API->>DB : 查询最近执行记录
API->>Service : analyze_failure(script_name, error_message, log_content)
Service->>Zhipu : 调用AI API
Zhipu-->>Service : 返回JSON结果
Service-->>API : 解析并标准化结果
API->>DB : 创建/更新AIAnalysisResult记录
API-->>Front : 返回任务状态
Front->>API : GET /api/task-management/ai-analysis/statistics
Front->>API : GET /api/task-management/ai-analysis/results
API-->>Front : 返回统计与结果列表
```

**图表来源**
- [ai_analysis.js:224-339](file://static/js/ai_analysis.js#L224-L339)
- [task_management_api.py:432-618](file://backend/task_management_api.py#L432-L618)
- [ai_analysis_service.py:45-246](file://backend/ai_analysis_service.py#L45-L246)
- [models.py:129-160](file://backend/models.py#L129-L160)

## 详细组件分析

### AI分析服务类（AIAnalysisService）
- 职责：封装与智谱AI的交互，构建提示词，调用AI API，解析响应，提供批量分析与默认结果。
- 关键方法：
  - analyze_failure：对外分析入口，接收脚本名、错误信息、日志内容，返回标准化结果。
  - _build_prompt：构建提示词，包含脚本名、错误信息、解码后的日志内容与JSON格式约束。
  - _call_ai_api：调用智谱AI API，处理响应格式与异常。
  - _parse_ai_response：从AI返回文本中提取JSON并校验字段。
  - batch_analyze：批量分析脚本列表。
  - get_category_name：类别中文名称映射。
- 失败类别：断言失败、超时、连接错误、环境问题、数据问题、脚本错误、配置错误、资源不足、未知错误。

```mermaid
classDiagram
class AIAnalysisService {
+string api_url
+string api_key
+string model
+Dict failure_categories
+analyze_failure(script_name, error_message, log_content) Dict
+batch_analyze(scripts) Dict[]
+get_category_name(category) string
-_build_prompt(script_name, error_message, log_content) string
-_call_ai_api(prompt) string
-_parse_ai_response(response) Dict
-_get_default_result() Dict
}
```

**图表来源**
- [ai_analysis_service.py:17-322](file://backend/ai_analysis_service.py#L17-L322)

**章节来源**
- [ai_analysis_service.py:17-322](file://backend/ai_analysis_service.py#L17-L322)

### 任务管理API（AI分析相关端点）
- 触发AI分析：POST /api/task-management/ai-analysis/trigger
  - 参数：version、task_id、script_ids、script_id（单个脚本测试）、force_reanalyze（强制重新分析）。
  - 行为：根据参数收集脚本，创建分析记录，后台线程拉起AI分析，返回任务状态。
- 获取分析结果列表：GET /api/task-management/ai-analysis/results
  - 参数：category、status、page、per_page。
  - 返回：分页结果，包含脚本ID、名称、类别、原因、建议、置信度、状态、时间等。
- 删除分析结果：DELETE /api/task-management/ai-analysis/results/:id
  - 行为：删除指定分析记录。
- 获取统计信息：GET /api/task-management/ai-analysis/statistics
  - 返回：已分析总数、分析中数量、失败数量、平均置信度、各类别统计（含类别名、数量、平均置信度）。

```mermaid
flowchart TD
Start(["触发AI分析"]) --> Collect["收集参数<br/>version/task_id/script_ids/script_id/force_reanalyze"]
Collect --> Scripts["确定脚本集合<br/>单个/任务/版本限制"]
Scripts --> CreateRecord["创建AIAnalysisResult记录<br/>状态=analyzing"]
CreateRecord --> GetLog["获取最近执行记录日志"]
GetLog --> CallAI["调用AI分析服务"]
CallAI --> SaveResult["保存分析结果<br/>类别/原因/建议/置信度/状态=completed"]
SaveResult --> End(["返回任务状态"])
```

**图表来源**
- [task_management_api.py:432-618](file://backend/task_management_api.py#L432-L618)
- [task_management_api.py:621-672](file://backend/task_management_api.py#L621-L672)
- [task_management_api.py:675-690](file://backend/task_management_api.py#L675-L690)
- [task_management_api.py:693-728](file://backend/task_management_api.py#L693-L728)

**章节来源**
- [task_management_api.py:432-618](file://backend/task_management_api.py#L432-L618)
- [task_management_api.py:621-672](file://backend/task_management_api.py#L621-L672)
- [task_management_api.py:675-690](file://backend/task_management_api.py#L675-L690)
- [task_management_api.py:693-728](file://backend/task_management_api.py#L693-L728)

### 数据库模型（AI分析结果）
- 表：ai_analysis_results
- 字段：id、script_id、execution_id、category、reason、suggestion、confidence、error_message、log_excerpt、ai_response、status、created_at、analyzed_at
- 关系：与TestScript、ScriptExecution关联，支持按脚本与执行记录查询。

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
string itc_feature_name
string itc_log_file
string itc_executor
string itc_executor_ip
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
TEST_SCRIPT ||--o{ SCRIPT_EXECUTION : "executions"
TEST_SCRIPT ||--o{ AI_ANALYSIS_RESULT : "ai_analyses"
SCRIPT_EXECUTION ||--o{ AI_ANALYSIS_RESULT : "ai_analysis"
```

**图表来源**
- [models.py:129-160](file://backend/models.py#L129-L160)

**章节来源**
- [models.py:129-160](file://backend/models.py#L129-L160)

### 前端交互（AI分析页面）
- 页面：/ai_analysis
- 功能：触发AI分析（批量/单个）、查看统计（总数、分析中、平均置信度、类别分布）、筛选与分页、查看详情、重新分析、删除结果。
- 交互要点：支持强制重新分析、轮询进度、消息提示、模态框详情展示。

**章节来源**
- [ai_analysis.html:1-127](file://templates/ai_analysis.html#L1-L127)
- [ai_analysis.js:1-666](file://static/js/ai_analysis.js#L1-L666)

### 调试与测试工具
- 调试AI API：检查网络连通性、基础API调用、失败分析、AI服务调用、API密钥格式。
- 测试AI分析：提供典型断言失败、超时、连接错误等用例，验证AI分析服务。

**章节来源**
- [debug_ai_api.py:1-351](file://backend/debug_ai_api.py#L1-L351)
- [test_ai_analysis.py:1-57](file://backend/test_ai_analysis.py#L1-L57)

## 依赖关系分析
- 后端应用注册任务管理蓝图，暴露AI分析相关端点。
- AI分析服务依赖智谱AI API，需网络可达。
- 数据库模型定义AI分析结果表，与脚本与执行记录建立外键关联。
- 前端通过AJAX调用后端API，实时刷新统计与结果列表。

```mermaid
graph LR
APP["app.py"] --> BP["task_management_api.py"]
BP --> SVC["ai_analysis_service.py"]
BP --> DB["models.py"]
FE["ai_analysis.html/js"] --> BP
SVC --> ZHIPU["智谱AI API"]
```

**图表来源**
- [app.py:22-27](file://backend/app.py#L22-L27)
- [task_management_api.py:11-12](file://backend/task_management_api.py#L11-L12)
- [ai_analysis_service.py:28-30](file://backend/ai_analysis_service.py#L28-L30)
- [models.py:129-160](file://backend/models.py#L129-L160)
- [ai_analysis.html:125-126](file://templates/ai_analysis.html#L125-L126)

**章节来源**
- [app.py:22-27](file://backend/app.py#L22-L27)
- [task_management_api.py:11-12](file://backend/task_management_api.py#L11-L12)
- [ai_analysis_service.py:28-30](file://backend/ai_analysis_service.py#L28-L30)
- [models.py:129-160](file://backend/models.py#L129-L160)
- [ai_analysis.html:125-126](file://templates/ai_analysis.html#L125-L126)

## 性能考虑
- 批量分析限制：默认限制分析数量，避免一次性占用过多资源与并发冲突。
- 后台线程：分析在独立线程执行，避免阻塞主线程。
- 数据库连接管理：定期提交与关闭会话，减少长事务占用。
- 日志获取：针对不同脚本类型（TCL/Python）采用不同策略，避免不必要的解析开销。
- 前端轮询：定时刷新统计与结果，避免频繁请求造成压力。

[本节为通用指导，无需特定文件引用]

## 故障排除指南
- AI分析一直显示“分析中”：检查网络连通性、确认API密钥有效、查看应用日志中的错误信息、检查智谱AI服务状态。
- 分析结果置信度低：错误信息不够详细时置信度较低，可增加日志内容长度限制或调整提示词模板。
- 无法访问AI分析页面：确认数据库表已创建（运行创建脚本）、应用正常启动、浏览器控制台无错误。
- API调用失败：检查API密钥、确认网络可访问智谱AI服务、查看应用日志中的详细错误、使用测试脚本验证。

**章节来源**
- [HOW_TO_USE_AI_ANALYSIS.md:233-255](file://HOW_TO_USE_AI_ANALYSIS.md#L233-L255)
- [debug_ai_api.py:241-347](file://backend/debug_ai_api.py#L241-L347)

## 结论
AI分析API提供了从触发到结果查询的完整链路，结合数据库模型与前后端交互，实现了对失败脚本的自动分类与建议。通过合理的参数配置、批量限制与后台异步处理，能够在保证稳定性的同时提升分析效率。建议在生产环境中配合监控与日志审计，持续优化提示词与阈值，以提高分析质量与置信度。

[本节为总结性内容，无需特定文件引用]

## 附录

### API端点定义与参数说明
- 触发AI分析
  - 方法：POST
  - 路径：/api/task-management/ai-analysis/trigger
  - 请求体参数：
    - version：版本号（可选）
    - task_id：重跑任务ID（可选）
    - script_ids：脚本ID数组（可选）
    - script_id：单个脚本ID（可选，用于测试）
    - force_reanalyze：是否强制重新分析（默认false）
  - 响应：success、message、scripts_count
- 获取分析结果列表
  - 方法：GET
  - 路径：/api/task-management/ai-analysis/results
  - 查询参数：category、status、page、per_page
  - 响应：items（包含脚本ID、名称、类别、原因、建议、置信度、状态、时间等）、total、page、per_page、pages
- 删除分析结果
  - 方法：DELETE
  - 路径：/api/task-management/ai-analysis/results/:id
  - 响应：success、message
- 获取统计信息
  - 方法：GET
  - 路径：/api/task-management/ai-analysis/statistics
  - 响应：total_analyzed、analyzing、failed、avg_confidence、category_stats（含类别名、数量、平均置信度）

**章节来源**
- [task_management_api.py:432-618](file://backend/task_management_api.py#L432-L618)
- [task_management_api.py:621-672](file://backend/task_management_api.py#L621-L672)
- [task_management_api.py:675-690](file://backend/task_management_api.py#L675-L690)
- [task_management_api.py:693-728](file://backend/task_management_api.py#L693-L728)
- [HOW_TO_USE_AI_ANALYSIS.md:123-203](file://HOW_TO_USE_AI_ANALYSIS.md#L123-L203)

### AI分析结果数据结构
- 字段：script_id、script_name、category、reason、suggestion、confidence、status、analyzed_at、created_at
- 类别：assertion_error、timeout、connection_error、environment_error、data_error、script_error、configuration_error、resource_error、unknown
- 置信度：0.0-1.0之间，数值越高表示AI越确信

**章节来源**
- [models.py:129-160](file://backend/models.py#L129-L160)
- [ai_analysis_service.py:33-43](file://backend/ai_analysis_service.py#L33-L43)

### 调用限制与集成方式
- 调用限制：智谱AI API可能存在调用频率限制，建议分批分析，避免一次性触发过多任务。
- 集成方式：通过任务管理API触发分析；前端页面提供交互界面；数据库持久化分析结果。
- API密钥：可在AI分析服务中配置，或通过环境变量注入。

**章节来源**
- [HOW_TO_USE_AI_ANALYSIS.md:225-231](file://HOW_TO_USE_AI_ANALYSIS.md#L225-L231)
- [ai_analysis_service.py:20-30](file://backend/ai_analysis_service.py#L20-L30)
- [config.py:1-22](file://backend/config.py#L1-L22)

### 质量评估与结果验证
- 质量评估：关注平均置信度、类别分布合理性、建议可操作性。
- 结果验证：使用测试脚本验证典型失败场景；通过调试工具检查网络连通性与API响应格式。
- 最佳实践：提供更详细的错误信息与日志；合理设置分析范围；定期清理与重新分析历史结果。

**章节来源**
- [test_ai_analysis.py:1-57](file://backend/test_ai_analysis.py#L1-L57)
- [debug_ai_api.py:1-351](file://backend/debug_ai_api.py#L1-L351)
- [HOW_TO_USE_AI_ANALYSIS.md:257-303](file://HOW_TO_USE_AI_ANALYSIS.md#L257-L303)

### 使用示例与最佳实践
- 使用示例：通过前端页面触发批量分析或单个脚本测试；通过API触发分析并轮询进度。
- 最佳实践：分批分析、强制重新分析用于验证与更新、定期清理无效结果、监控API调用状态与错误日志。

**章节来源**
- [ai_analysis.html:76-123](file://templates/ai_analysis.html#L76-L123)
- [ai_analysis.js:224-339](file://static/js/ai_analysis.js#L224-L339)
- [HOW_TO_USE_AI_ANALYSIS.md:33-122](file://HOW_TO_USE_AI_ANALYSIS.md#L33-L122)