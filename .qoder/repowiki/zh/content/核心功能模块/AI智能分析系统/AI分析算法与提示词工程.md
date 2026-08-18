# AI分析算法与提示词工程

<cite>
**本文引用的文件**
- [ai_analysis_service.py](file://backend/ai_analysis_service.py)
- [failure_categories.py](file://backend/failure_categories.py)
- [models.py](file://backend/models.py)
- [config.py](file://backend/config.py)
- [test_ai_analysis.py](file://backend/test_ai_analysis.py)
- [app.py](file://backend/app.py)
- [add_ai_analysis_table.py](file://backend/add_ai_analysis_table.py)
- [init_db.py](file://backend/init_db.py)
- [ai_analysis.html](file://templates/ai_analysis.html)
- [ai_analysis.js](file://static/js/ai_analysis.js)
- [AI_ANALYSIS_IMPLEMENTATION_SUMMARY.md](file://AI_ANALYSIS_IMPLEMENTATION_SUMMARY.md)
- [AI_ANALYSIS_PERFORMANCE.md](file://AI_ANALYSIS_PERFORMANCE.md)
- [HOW_TO_USE_AI_ANALYSIS.md](file://HOW_TO_USE_AI_ANALYSIS.md)
- [rerun_api.py](file://backend/rerun_api.py)
</cite>

## 目录
1. [引言](#引言)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考量](#性能考量)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 引言
本文件面向AI分析算法与提示词工程，系统阐述基于智谱AI的测试脚本失败原因分析能力，涵盖算法原理、提示词构建策略、自然语言处理技术、失败原因分类体系、标签映射机制、语义理解算法、提示词模板设计、上下文信息提取与特征工程、模型选择与参数调优、输出格式规范、提示词优化技巧、多轮对话处理与结果一致性保障，以及通过算法改进提升准确性与可靠性的实践建议。

## 项目结构
该项目采用Flask后端 + 原生前端的轻量架构，围绕“AI分析服务”为核心，结合数据库模型、API接口与前端页面，形成完整的失败原因分析闭环。关键模块包括：
- AI分析服务：封装提示词构建、AI调用、响应解析与默认回退
- 失败原因分类：关键词规则驱动的自动分类
- 数据模型：脚本、执行历史与AI分析结果的持久化
- Web接口：触发分析、查询统计与结果列表
- 前端页面：统计概览、类别卡片、筛选器与分页展示
- 工具与文档：数据库初始化、表创建、测试脚本与使用说明

```mermaid
graph TB
subgraph "前端"
TPL["AI分析页面<br/>ai_analysis.html"]
JS["前端交互脚本<br/>ai_analysis.js"]
end
subgraph "后端"
APP["Flask应用<br/>app.py"]
SVC["AI分析服务<br/>ai_analysis_service.py"]
CAT["失败分类规则<br/>failure_categories.py"]
MODELS["数据模型<br/>models.py"]
CFG["配置<br/>config.py"]
INIT["数据库初始化<br/>init_db.py"]
ADDTBL["创建AI分析表<br/>add_ai_analysis_table.py"]
TEST["功能测试<br/>test_ai_analysis.py"]
end
TPL --> JS
JS --> APP
APP --> SVC
SVC --> CAT
APP --> MODELS
APP --> CFG
INIT --> MODELS
ADDTBL --> MODELS
TEST --> SVC
```

**图表来源**
- [ai_analysis.html:1-127](file://templates/ai_analysis.html#L1-L127)
- [ai_analysis.js:1-200](file://static/js/ai_analysis.js#L1-L200)
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [ai_analysis_service.py:1-322](file://backend/ai_analysis_service.py#L1-L322)
- [failure_categories.py:1-62](file://backend/failure_categories.py#L1-L62)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [config.py:1-22](file://backend/config.py#L1-L22)
- [init_db.py:1-205](file://backend/init_db.py#L1-L205)
- [add_ai_analysis_table.py:1-41](file://backend/add_ai_analysis_table.py#L1-L41)
- [test_ai_analysis.py:1-57](file://backend/test_ai_analysis.py#L1-L57)

**章节来源**
- [ai_analysis.html:1-127](file://templates/ai_analysis.html#L1-L127)
- [ai_analysis.js:1-200](file://static/js/ai_analysis.js#L1-L200)
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [ai_analysis_service.py:1-322](file://backend/ai_analysis_service.py#L1-L322)
- [failure_categories.py:1-62](file://backend/failure_categories.py#L1-L62)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [config.py:1-22](file://backend/config.py#L1-L22)
- [init_db.py:1-205](file://backend/init_db.py#L1-L205)
- [add_ai_analysis_table.py:1-41](file://backend/add_ai_analysis_table.py#L1-L41)
- [test_ai_analysis.py:1-57](file://backend/test_ai_analysis.py#L1-L57)

## 核心组件
- AI分析服务（AIAnalysisService）
  - 负责提示词构建、调用智谱AI API、解析响应、默认回退与批量分析
  - 提供失败类别映射、中文名称查询与批量处理能力
- 失败原因分类（failure_categories）
  - 基于关键词的规则分类，覆盖断言失败、超时、连接错误、环境问题、数据问题、脚本错误、未知错误
- 数据模型（models）
  - 定义脚本、执行历史与AI分析结果的表结构，支持外键关联与扩展字段
- Web接口（app + rerun_api）
  - 提供AI分析触发、统计查询、结果列表与分页；重跑任务API便于联动
- 前端页面与交互（ai_analysis.html + ai_analysis.js）
  - 展示统计卡片、类别分布、筛选器、分页与操作按钮，支持重新分析与删除

**章节来源**
- [ai_analysis_service.py:17-322](file://backend/ai_analysis_service.py#L17-L322)
- [failure_categories.py:14-62](file://backend/failure_categories.py#L14-L62)
- [models.py:129-160](file://backend/models.py#L129-L160)
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [rerun_api.py:1-232](file://backend/rerun_api.py#L1-L232)
- [ai_analysis.html:1-127](file://templates/ai_analysis.html#L1-L127)
- [ai_analysis.js:1-200](file://static/js/ai_analysis.js#L1-L200)

## 架构总览
AI分析从“前端触发”到“后端服务”，再到“AI模型推理”与“结果入库”的完整链路如下：

```mermaid
sequenceDiagram
participant UI as "前端页面<br/>ai_analysis.html"
participant FE as "前端脚本<br/>ai_analysis.js"
participant API as "后端接口<br/>app.py"
participant SVC as "AI分析服务<br/>ai_analysis_service.py"
participant CAT as "失败分类规则<br/>failure_categories.py"
participant LLM as "智谱AI API"
participant DB as "数据库模型<br/>models.py"
UI->>FE : 用户点击“分析失败脚本”
FE->>API : POST /api/task-management/ai-analysis/trigger
API->>SVC : 触发批量分析过滤未分析脚本
SVC->>CAT : 生成基础分类备用
SVC->>LLM : 发送提示词含错误信息/日志
LLM-->>SVC : 返回JSON结构化结果
SVC->>DB : 写入AI分析结果类别/原因/建议/置信度
API-->>FE : 返回任务状态与脚本数
FE-->>UI : 刷新统计与列表
```

**图表来源**
- [ai_analysis.html:76-123](file://templates/ai_analysis.html#L76-L123)
- [ai_analysis.js:1-200](file://static/js/ai_analysis.js#L1-L200)
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [ai_analysis_service.py:45-98](file://backend/ai_analysis_service.py#L45-L98)
- [failure_categories.py:14-53](file://backend/failure_categories.py#L14-L53)
- [models.py:129-160](file://backend/models.py#L129-L160)

## 详细组件分析

### AI分析服务（AIAnalysisService）
- 提示词构建策略
  - 固定角色设定：测试脚本失败分析专家
  - 上下文信息提取：脚本名、错误信息、日志内容（支持Base64解码与链接格式化）
  - 输出约束：限定JSON字段与字数上限，确保结构化输出
- AI调用与解析
  - 使用标准Chat Completions接口，设置温度参数
  - 解析choices.message.content，提取首尾JSON片段并校验字段
  - 默认回退：未知类别、默认建议与置信度
- 批量分析
  - 支持脚本列表批量处理，附加脚本标识与结果聚合

```mermaid
classDiagram
class AIAnalysisService {
+string api_url
+string api_key
+string model
+Dict failure_categories
+analyze_failure(script_name, error_message, log_content) Dict
+batch_analyze(scripts) Dict[]
-_build_prompt(script_name, error_message, log_content) str
-_call_ai_api(prompt) str
-_parse_ai_response(response) Dict
-_get_default_result() Dict
+get_category_name(category) str
}
```

**图表来源**
- [ai_analysis_service.py:17-322](file://backend/ai_analysis_service.py#L17-L322)

**章节来源**
- [ai_analysis_service.py:45-314](file://backend/ai_analysis_service.py#L45-L314)

### 失败原因分类体系与标签映射
- 分类体系
  - 断言失败、超时、连接错误、环境问题、数据问题、脚本错误、配置错误、资源不足、未知错误
- 规则映射
  - 基于关键词的模糊匹配，支持中英文关键字
  - 作为AI解析失败时的兜底分类与前端展示名称映射

```mermaid
flowchart TD
Start(["输入错误信息"]) --> Lower["转为小写"]
Lower --> Match1{"包含断言/期望/实际？"}
Match1 --> |是| A["断言失败"]
Match1 --> |否| Match2{"包含超时/超时？"}
Match2 --> |是| B["超时"]
Match2 --> |否| Match3{"包含连接/网络/连接？"}
Match3 --> |是| C["连接错误"]
Match3 --> |否| Match4{"包含环境/配置/权限？"}
Match4 --> |是| D["环境问题"]
Match4 --> |否| Match5{"包含数据/空/null？"}
Match5 --> |是| E["数据问题"]
Match5 --> |否| Match6{"包含语法/导入/属性/名称？"}
Match6 --> |是| F["脚本错误"]
Match6 --> |否| G["未知错误"]
```

**图表来源**
- [failure_categories.py:14-53](file://backend/failure_categories.py#L14-L53)

**章节来源**
- [failure_categories.py:3-62](file://backend/failure_categories.py#L3-L62)

### 数据模型与存储
- AI分析结果表（ai_analysis_results）
  - 关联脚本与执行记录，保存类别、原因、建议、置信度、原始数据与状态
  - 支持按类别与状态筛选、分页查询与统计
- 脚本与执行历史
  - 记录最近失败分类、执行时间、错误信息与ITC相关信息

```mermaid
erDiagram
TEST_SCRIPTS {
int id PK
int point_id FK
string script_name
string status
float execution_time
text error_message
string failure_category
int execution_count
datetime last_run
}
SCRIPT_EXECUTIONS {
int id PK
int script_id FK
string status
float execution_time
text error_message
string failure_category
string task_id
string test_env_ip
datetime executed_at
}
AI_ANALYSIS_RESULTS {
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
TEST_SCRIPTS ||--o{ SCRIPT_EXECUTIONS : "执行历史"
TEST_SCRIPTS ||--o{ AI_ANALYSIS_RESULTS : "AI分析"
SCRIPT_EXECUTIONS ||--o{ AI_ANALYSIS_RESULTS : "关联"
```

**图表来源**
- [models.py:35-160](file://backend/models.py#L35-L160)

**章节来源**
- [models.py:129-160](file://backend/models.py#L129-L160)

### Web接口与前端交互
- 接口能力
  - 触发AI分析（按版本/任务/脚本列表）
  - 获取分析结果列表（分页、筛选）
  - 获取统计信息（总数、分析中、失败数、平均置信度、类别统计）
- 前端特性
  - 统计卡片、类别卡片网格、筛选器、分页、重新分析与删除
  - 自动刷新与消息提示

```mermaid
sequenceDiagram
participant FE as "前端脚本<br/>ai_analysis.js"
participant API as "后端接口<br/>app.py"
participant DB as "数据库模型<br/>models.py"
FE->>API : GET /api/task-management/ai-analysis/statistics
API->>DB : 统计总数/分析中/失败数/平均置信度/类别分布
API-->>FE : 返回统计数据
FE->>API : GET /api/task-management/ai-analysis/results?page=&per_page=&category=&status=
API->>DB : 分页查询AI分析结果
API-->>FE : 返回结果列表与分页信息
```

**图表来源**
- [ai_analysis.js:12-121](file://static/js/ai_analysis.js#L12-L121)
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [models.py:129-160](file://backend/models.py#L129-L160)

**章节来源**
- [ai_analysis.js:12-121](file://static/js/ai_analysis.js#L12-L121)
- [app.py:1-1215](file://backend/app.py#L1-L1215)

### 提示词模板设计与自然语言处理
- 设计原则
  - 角色明确：专家身份，聚焦失败原因与修复建议
  - 上下文完备：脚本名、错误信息、日志（Base64解码与链接格式化）
  - 输出约束：固定JSON字段与字数限制，降低歧义
- NLP要点
  - Base64解码：统一HTML/CMD/JSON字段，兼容多编码
  - 链接格式化：将链接占位转换为可读形式
  - JSON提取：从自由文本中定位首尾花括号，避免解析失败

**章节来源**
- [ai_analysis_service.py:99-174](file://backend/ai_analysis_service.py#L99-L174)

### 特征工程与上下文信息提取
- 输入特征
  - 脚本名：区分脚本类型与模块
  - 错误信息：关键词抽取与分类
  - 日志内容：结构化提取、Base64解码、长度截断与摘要
- 输出特征
  - 失败类别（映射至中文）、失败原因（简洁描述）、修复建议（可操作）、置信度（0-1）

**章节来源**
- [ai_analysis_service.py:45-98](file://backend/ai_analysis_service.py#L45-L98)

### 模型选择与参数调优
- 模型选择
  - 使用智谱AI的glm-5模型，适配中文与工程场景
- 参数调优
  - 温度参数：当前为0.2，偏向确定性输出，适合结构化JSON
  - 最大token：建议在提示词模板中控制输出长度
  - 并发与限速：避免触发API速率限制

**章节来源**
- [ai_analysis_service.py:176-245](file://backend/ai_analysis_service.py#L176-L245)

### 输出格式规范与一致性保障
- JSON字段
  - category、reason、suggestion、confidence
- 默认回退
  - 解析失败时返回未知类别与默认建议，置信度为0
- 前端一致性
  - 类别标签颜色、置信度进度条、状态徽章统一风格

**章节来源**
- [ai_analysis_service.py:247-286](file://backend/ai_analysis_service.py#L247-L286)
- [ai_analysis.js:124-182](file://static/js/ai_analysis.js#L124-L182)

### 提示词优化技巧与多轮对话处理
- 优化技巧
  - 明确角色与任务边界，减少歧义
  - 在提示词末尾强调输出格式与约束，提高结构化成功率
  - 控制日志长度，避免超出上下文窗口
- 多轮对话
  - 当前实现为单轮请求；若需多轮，可在服务层维护上下文并分步引导AI输出

**章节来源**
- [ai_analysis_service.py:99-174](file://backend/ai_analysis_service.py#L99-L174)

## 依赖关系分析
- 组件耦合
  - AIAnalysisService与failure_categories弱耦合（分类规则可替换）
  - Web接口与AI服务通过统一方法调用，便于扩展
- 外部依赖
  - 智谱AI API（网络与鉴权）
  - MySQL数据库（SQLAlchemy ORM）
- 循环依赖
  - 未发现循环导入；模块职责清晰

```mermaid
graph LR
SVC["AI分析服务<br/>ai_analysis_service.py"] --> CAT["失败分类规则<br/>failure_categories.py"]
SVC --> LLM["智谱AI API"]
API["Web接口<br/>app.py"] --> SVC
API --> DB["数据模型<br/>models.py"]
FE["前端脚本<br/>ai_analysis.js"] --> API
```

**图表来源**
- [ai_analysis_service.py:1-322](file://backend/ai_analysis_service.py#L1-L322)
- [failure_categories.py:1-62](file://backend/failure_categories.py#L1-L62)
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [ai_analysis.js:1-200](file://static/js/ai_analysis.js#L1-L200)

**章节来源**
- [ai_analysis_service.py:1-322](file://backend/ai_analysis_service.py#L1-L322)
- [failure_categories.py:1-62](file://backend/failure_categories.py#L1-L62)
- [app.py:1-1215](file://backend/app.py#L1-L1215)
- [models.py:1-160](file://backend/models.py#L1-L160)
- [ai_analysis.js:1-200](file://static/js/ai_analysis.js#L1-L200)

## 性能考量
- 当前实现
  - 串行执行，实现简单、稳定，但吞吐较低
- 并发方案
  - 线程池并发（推荐）：平衡速度与稳定性
  - 批量+线程池：批次内并发，批次间限流
  - 异步IO（高级）：理论吞吐最高，实现复杂
- 监控指标
  - 成功率、平均分析时间、API调用失败率、并发数、队列长度

**章节来源**
- [AI_ANALYSIS_PERFORMANCE.md:1-251](file://AI_ANALYSIS_PERFORMANCE.md#L1-L251)

## 故障排查指南
- 常见问题
  - API调用失败：网络、密钥、服务不可用
  - 响应解析失败：格式不符、JSON解析错误
  - 超时问题：串行导致后续脚本超时、数据库连接超时
- 调试步骤
  - 运行调试工具与测试脚本
  - 查看应用日志与数据库状态
  - 单脚本最小化复现
- 建议
  - 先诊断API连通性，再考虑并发优化
  - 限制单次分析数量，避免触发API限制

**章节来源**
- [AI_ANALYSIS_PERFORMANCE.md:154-251](file://AI_ANALYSIS_PERFORMANCE.md#L154-L251)
- [HOW_TO_USE_AI_ANALYSIS.md:233-314](file://HOW_TO_USE_AI_ANALYSIS.md#L233-L314)

## 结论
本项目以“规则分类+AI结构化输出”双轨机制实现测试脚本失败原因的自动分析，具备良好的可扩展性与可维护性。通过提示词模板约束、日志预处理与默认回退策略，提升了鲁棒性；结合前端可视化与API接口，形成完整的分析闭环。建议在保证稳定的前提下，逐步引入并发与异步处理，持续优化提示词与分类规则，以进一步提升准确性与用户体验。

## 附录
- 快速启动与测试
  - 创建AI分析表：python backend/add_ai_analysis_table.py
  - 运行功能测试：python backend/test_ai_analysis.py
  - 启动应用：python backend/app.py 或使用启动脚本
- 使用说明与API参考
  - 参考使用文档获取详细步骤与接口说明

**章节来源**
- [add_ai_analysis_table.py:1-41](file://backend/add_ai_analysis_table.py#L1-L41)
- [test_ai_analysis.py:1-57](file://backend/test_ai_analysis.py#L1-L57)
- [HOW_TO_USE_AI_ANALYSIS.md:1-314](file://HOW_TO_USE_AI_ANALYSIS.md#L1-L314)