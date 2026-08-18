# NG分析系统

<cite>
**本文档引用的文件**
- [failure_categories.py](file://backend/failure_categories.py)
- [models.py](file://backend/models.py)
- [app.py](file://backend/app.py)
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [ng_analysis.html](file://templates/ng_analysis.html)
- [init_db.py](file://backend/init_db.py)
- [config.py](file://backend/config.py)
- [README.md](file://README.md)
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)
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
本系统为测试脚本管理与分析平台的核心子系统，专注于NG（失败）分析能力，提供失败原因分类体系、趋势分析算法与统计报表生成功能。系统通过统一的数据模型与RESTful API，结合前端可视化组件，实现对失败脚本的分类统计、趋势分析、日志查看与智能分析结果展示。同时，系统支持版本筛选、分页加载、失败率计算与交互式详情查看，帮助测试团队快速定位问题、优化测试策略并提升测试效率。

## 项目结构
系统采用前后端分离的典型Web架构，后端基于Flask提供RESTful API，前端通过HTML模板与JavaScript实现交互式UI。数据库采用SQLAlchemy ORM映射，核心实体包括规格点、测试点、测试脚本、脚本执行历史、ITC任务与AI分析结果等。

```mermaid
graph TB
subgraph "前端"
TPL["模板: ng_analysis.html"]
JS["脚本: ng_analysis.js"]
CSS["样式: style.css"]
end
subgraph "后端"
APP["应用: app.py"]
MODELS["模型: models.py"]
CAT["分类: failure_categories.py"]
CFG["配置: config.py"]
end
subgraph "数据库"
DB["MySQL/SQLite"]
end
TPL --> JS
JS --> APP
APP --> MODELS
MODELS --> DB
APP --> CAT
APP --> CFG
```

**图表来源**
- [ng_analysis.html](file://templates/ng_analysis.html)
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [app.py](file://backend/app.py)
- [models.py](file://backend/models.py)
- [failure_categories.py](file://backend/failure_categories.py)
- [config.py](file://backend/config.py)

**章节来源**
- [README.md](file://README.md)
- [app.py](file://backend/app.py)

## 核心组件
- 失败原因分类体系：内置断言失败、超时、连接错误、环境问题、数据问题、脚本错误、未知错误等分类，并提供自动分类与名称映射。
- 数据模型与API：统一的脚本、执行历史、ITC任务与AI分析结果模型，配套NG分析与分类统计API。
- 前端NG分析页面：版本筛选、分类统计、失败脚本列表、分页、详情弹窗、日志查看与高亮显示。
- 智能分析集成：AI分析服务对接智谱AI，提供失败原因分类、原因描述与修复建议，并存储至AI分析结果表。
- 统计与报表：失败率计算、分类占比、分页统计与交互式展示。

**章节来源**
- [failure_categories.py](file://backend/failure_categories.py)
- [models.py](file://backend/models.py)
- [app.py](file://backend/app.py)
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [ng_analysis.html](file://templates/ng_analysis.html)
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)

## 架构总览
系统通过Flask路由暴露RESTful API，前端通过ng_analysis.js发起异步请求，后端根据查询参数与分页策略返回数据。失败原因分类由failure_categories模块提供，数据持久化由SQLAlchemy模型完成。

```mermaid
sequenceDiagram
participant Browser as "浏览器"
participant Frontend as "ng_analysis.js"
participant Backend as "app.py"
participant DB as "models.py(SQLAlchemy)"
participant Cat as "failure_categories.py"
Browser->>Frontend : 打开NG分析页面
Frontend->>Backend : GET /api/versions
Backend-->>Frontend : 版本列表
Frontend->>Backend : GET /api/failure-categories?version=V9
Backend->>Cat : 获取分类映射
Backend->>DB : 查询失败脚本分类统计
DB-->>Backend : 分类计数
Backend-->>Frontend : 分类统计(JSON)
Frontend->>Backend : GET /api/ng-analysis?version=V9&page=1&per_page=100
Backend->>DB : 分页查询失败脚本并聚合执行历史统计
DB-->>Backend : 脚本列表与失败率
Backend-->>Frontend : 分页数据(JSON)
Frontend->>Browser : 渲染分类统计与表格
```

**图表来源**
- [app.py](file://backend/app.py)
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [failure_categories.py](file://backend/failure_categories.py)
- [models.py](file://backend/models.py)

## 详细组件分析

### 失败原因分类体系
- 分类定义：系统内置七种失败原因分类，涵盖断言、超时、连接、环境、数据、脚本与未知错误。
- 自动分类：根据错误信息关键词进行模糊匹配，返回对应分类代码。
- 名称映射：提供分类代码到中文名称的映射，便于前端展示。
- 分类统计：按版本与分类代码统计失败脚本数量，支持排序与筛选。

```mermaid
flowchart TD
Start(["输入错误信息"]) --> CheckEmpty{"是否为空?"}
CheckEmpty --> |是| SetUnknown["设置分类为未知错误"]
CheckEmpty --> |否| Lower["转为小写"]
Lower --> MatchAssert["匹配断言相关关键词"]
MatchAssert --> |命中| Assert["分类: 断言失败"]
MatchAssert --> |未命中| MatchTimeout["匹配超时相关关键词"]
MatchTimeout --> |命中| Timeout["分类: 超时"]
MatchTimeout --> |未命中| MatchConn["匹配连接相关关键词"]
MatchConn --> |命中| ConnErr["分类: 连接错误"]
MatchConn --> |未命中| MatchEnv["匹配环境相关关键词"]
MatchEnv --> |命中| EnvErr["分类: 环境问题"]
MatchEnv --> |未命中| MatchData["匹配数据相关关键词"]
MatchData --> |命中| DataErr["分类: 数据问题"]
MatchData --> |未命中| MatchScript["匹配脚本相关关键词"]
MatchScript --> |命中| ScriptErr["分类: 脚本错误"]
MatchScript --> |未命中| Unknown["分类: 未知错误"]
SetUnknown --> End(["输出分类代码"])
Assert --> End
Timeout --> End
ConnErr --> End
EnvErr --> End
DataErr --> End
ScriptErr --> End
Unknown --> End
```

**图表来源**
- [failure_categories.py](file://backend/failure_categories.py)

**章节来源**
- [failure_categories.py](file://backend/failure_categories.py)

### 数据模型与API
- 数据模型：包含规格点、测试点、测试脚本、脚本执行历史、ITC任务、重跑任务与AI分析结果等实体，支持版本、状态、失败分类、执行计数与时间戳等字段。
- NG分析API：提供按版本与分类筛选的失败脚本列表，支持分页；聚合执行历史统计计算失败率。
- 分类统计API：按版本与分类统计失败脚本数量，返回排序后的分类列表。
- 日志获取API：支持Python与TCL脚本的日志获取与结构化解析，提供高亮显示与复制功能。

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
+datetime created_at
+datetime updated_at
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
+string itc_feature_id
+string itc_feature_name
+string itc_log_file
+string itc_executor
+string itc_executor_ip
+int itc_begin_time
+int itc_end_time
+string itc_ng_reason
+string itc_topo_file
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
class AIAnalysisResult {
+int id
+int script_id
+int execution_id
+string category
+string reason
+string suggestion
+float confidence
+string error_message
+string log_excerpt
+string ai_response
+string status
+datetime created_at
+datetime analyzed_at
}
Specification "1" --> "many" TestPoint : "包含"
TestPoint "1" --> "many" TestScript : "包含"
TestScript "1" --> "many" ScriptExecution : "执行历史"
RerunTask "1" --> "many" RerunTaskScript : "包含"
TestScript "1" --> "many" AIAnalysisResult : "AI分析结果"
ScriptExecution "1" --> "1" AIAnalysisResult : "关联"
```

**图表来源**
- [models.py](file://backend/models.py)

**章节来源**
- [models.py](file://backend/models.py)
- [app.py](file://backend/app.py)

### NG分析页面与交互
- 页面布局：版本选择器、失败脚本总数与平均失败率统计、失败原因分类统计（带百分比条形图）、失败脚本表格（含失败率、最近失败次数、最后运行时间与操作按钮）。
- 交互功能：切换版本、按分类筛选、分页浏览、查看详情弹窗、查看测试点详情、查看执行日志（支持高亮与复制）。
- 数据展示：分类统计以卡片形式展示，条形图直观反映占比；表格列头包含脚本名称、所属规格点/测试点、失败原因、失败率、最近失败次数、最后运行时间与操作按钮。

```mermaid
sequenceDiagram
participant User as "用户"
participant Page as "ng_analysis.html"
participant JS as "ng_analysis.js"
participant API as "app.py"
participant DB as "models.py"
User->>Page : 选择版本/筛选分类
Page->>JS : 触发变更事件
JS->>API : GET /api/failure-categories?version=V9
API->>DB : 查询分类统计
DB-->>API : 分类计数
API-->>JS : 返回分类统计
JS->>Page : 渲染分类统计与筛选器
JS->>API : GET /api/ng-analysis?version=V9&page=1&per_page=100
API->>DB : 分页查询失败脚本并聚合统计
DB-->>API : 脚本列表与失败率
API-->>JS : 返回分页数据
JS->>Page : 渲染表格与分页信息
User->>Page : 点击“查看详情”
Page->>JS : 弹窗触发
JS->>API : GET /api/scripts/{id}
API->>DB : 查询脚本详情与执行历史
DB-->>API : 脚本与执行历史
API-->>JS : 返回详情数据
JS->>Page : 展示详情与日志
```

**图表来源**
- [ng_analysis.html](file://templates/ng_analysis.html)
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [app.py](file://backend/app.py)
- [models.py](file://backend/models.py)

**章节来源**
- [ng_analysis.html](file://templates/ng_analysis.html)
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [app.py](file://backend/app.py)

### 趋势分析算法与统计报表
- 失败率计算：基于脚本执行历史的总执行次数与失败次数，计算失败率并四舍五入保留一位小数。
- 分类统计：按版本与分类代码统计失败脚本数量，支持排序与筛选，前端以百分比条形图展示占比。
- 分页策略：NG分析API支持分页，默认每页100条，返回总条数、页码与总页数，前端渲染分页控件。
- 报表生成：前端汇总失败脚本总数与平均失败率，结合分类统计与表格数据形成统计报表。

```mermaid
flowchart TD
LoadData["加载失败脚本数据"] --> Aggregate["聚合执行历史统计<br/>计算总次数与失败次数"]
Aggregate --> CalcFailRate["计算失败率 = 失败次数/总次数*100%"]
CalcFailRate --> BuildTable["构建表格数据<br/>包含脚本信息与失败率"]
BuildTable --> RenderStats["渲染分类统计卡片<br/>显示总数与平均失败率"]
RenderStats --> RenderTable["渲染失败脚本表格<br/>分页与筛选"]
```

**图表来源**
- [app.py](file://backend/app.py)
- [ng_analysis.js](file://static/js/ng_analysis.js)

**章节来源**
- [app.py](file://backend/app.py)
- [ng_analysis.js](file://static/js/ng_analysis.js)

### 智能识别与AI分析
- AI分析服务：封装智谱AI调用，构建提示词，解码日志中的base64内容，解析AI返回的JSON结构，返回分类、原因描述、修复建议与置信度。
- 集成方式：前端AI分析页面可触发分析任务，后端保存AI分析结果至AI分析结果表，前端展示统计与详情。
- 分类扩展：AI分析服务支持更多失败类别，如配置错误、资源不足等，便于后续扩展。

```mermaid
sequenceDiagram
participant User as "用户"
participant Page as "AI分析页面"
participant JS as "ai_analysis.js"
participant API as "task_management_api.py"
participant AIService as "ai_analysis_service.py"
participant DB as "models.py"
User->>Page : 点击“分析失败脚本”
Page->>JS : 触发分析
JS->>API : POST /api/task-management/ai-analysis/trigger
API->>AIService : 调用AI分析服务
AIService->>AIService : 构建提示词/解码日志/调用AI
AIService-->>API : 返回分析结果
API->>DB : 保存AI分析结果
DB-->>API : 保存成功
API-->>JS : 返回任务ID
JS->>Page : 展示分析进度与结果
```

**图表来源**
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)
- [app.py](file://backend/app.py)

**章节来源**
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)
- [app.py](file://backend/app.py)

## 依赖分析
- 前端依赖：ng_analysis.js依赖app.py提供的RESTful API，依赖failure_categories.py的分类映射，依赖模板ng_analysis.html的DOM结构。
- 后端依赖：app.py依赖SQLAlchemy模型进行数据查询与聚合，依赖failure_categories.py提供分类统计，依赖config.py提供数据库与ITC接口配置。
- 数据库依赖：models.py定义的实体间关系支撑NG分析与分类统计的查询与聚合。

```mermaid
graph TB
JS["ng_analysis.js"] --> API["app.py"]
API --> MODELS["models.py"]
API --> CAT["failure_categories.py"]
API --> CFG["config.py"]
JS --> TPL["ng_analysis.html"]
```

**图表来源**
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [app.py](file://backend/app.py)
- [models.py](file://backend/models.py)
- [failure_categories.py](file://backend/failure_categories.py)
- [config.py](file://backend/config.py)
- [ng_analysis.html](file://templates/ng_analysis.html)

**章节来源**
- [ng_analysis.js](file://static/js/ng_analysis.js)
- [app.py](file://backend/app.py)
- [models.py](file://backend/models.py)
- [failure_categories.py](file://backend/failure_categories.py)
- [config.py](file://backend/config.py)
- [ng_analysis.html](file://templates/ng_analysis.html)

## 性能考虑
- 查询优化：使用joinedload一次性加载关联数据，减少N+1查询；使用SQL聚合查询统计执行历史，避免逐个脚本查询。
- 分页策略：NG分析API默认每页100条，降低单次传输与渲染压力；前端仅渲染当前页数据。
- 前端渲染：分类统计采用百分比条形图，避免复杂图表库依赖；日志高亮使用正则替换，限制处理范围。
- 缓存与复用：版本与分类筛选器在前端缓存，减少重复请求；详情弹窗按需加载，避免一次性加载所有数据。

## 故障排查指南
- API请求失败：检查Flask应用是否运行，查看浏览器控制台Network标签确认请求状态；核对后端日志输出。
- 数据库连接失败：确认数据库配置与连接信息，运行数据库初始化脚本创建表结构。
- 日志获取异常：确认ITC日志接口可用性与脚本类型（Python/TCL），检查日志URL与权限。
- 分类统计为空：确认版本参数正确，检查是否存在对应版本的失败脚本；核对failure_categories.py中的分类映射。

**章节来源**
- [README.md](file://README.md)
- [app.py](file://backend/app.py)
- [config.py](file://backend/config.py)

## 结论
NG分析系统通过清晰的失败原因分类体系、高效的查询与聚合算法、直观的前端可视化与交互体验，为测试团队提供了全面的失败数据分析能力。结合AI智能分析与统计报表，能够有效辅助测试策略优化与测试效率提升。建议持续完善分类规则、扩展趋势分析维度，并加强日志解析与智能推荐能力。

## 附录
- 配置选项：数据库连接、ITC接口、API地址等可通过config.py配置，支持环境变量注入。
- 自定义分类规则：可在failure_categories.py中扩展分类映射与关键词匹配逻辑。
- 分析结果解读：结合失败率、分类占比与日志详情，定位高频失败类别与热点脚本，制定针对性修复与重跑策略。

**章节来源**
- [config.py](file://backend/config.py)
- [failure_categories.py](file://backend/failure_categories.py)
- [README.md](file://README.md)