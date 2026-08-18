> 创建日期: 2026-05-11
> 更新日期: 2026-05-11
> 状态: **最终版 - 待实现**

---

## 一、项目背景

当前系统存在两套 AI 分析实现：
1. **线上实现**：使用智谱 API，通过 `integrated_ai_analysis.py` 入口
2. **本地实现**：使用 MiniMax API，通过 `integrated_ai_analysis_forlocal.py` + Excel 输出

目标：将本地实现的 MiniMax API 和日志解析逻辑整合到线上系统，替换智谱 API。

---

## 二、已确认的决策

| 序号 | 决策项 | 结论 | 说明 |
|------|--------|------|------|
| 1 | API 选择 | **MiniMax API** | 直接替换智谱 API |
| 2 | 分析流程 | **规则优先 → AI兜底** | 沿用现有的分析流程 |
| 3 | 规则置信度阈值 | **< 0.9** | 规则分析置信度低于0.9时触发AI分析 |
| 4 | 分析范围 | **test_scripts 中 NG/ERROR 脚本** | 从 test_scripts 表查询 status IN ('NG', 'ERROR') |
| 5 | 数据存储 | **只写入 ai_analysis_results 表** | 不写入 ng_analyses 表 |
| 6 | TCL 脚本处理 | **直接跳过** | TCL 脚本跳过整个 AI 分析流程，原有逻辑不变 |
| 7 | 数据迁移 | **不需要** | 不迁移现有 Excel 数据 |
| 8 | 数据库表字段 | **现有字段足够** | ai_analysis_results 表现有字段已满足需求 |
| 9 | 分析触发方式 | **定时任务** | 暂不实现手动触发按钮 |
| 10 | 定时任务时间 | **每天8点** | 每天8点触发分析 |
| 11 | 定时任务批次 | **每天多次，每次最多400个** | 直到前一天的所有NG都被分析完成 |
| 12 | AI分析结果通知 | **不需要** | 分析完成后不通知相关人员 |
| 13 | 日志文件不存在 | **跳过** | 日志读取不到时跳过该脚本 |
| 14 | 重复分析 | **重新分析** | 不排除已有分析结果的脚本，更新为最新结果 |
| 15 | 待分析页面显示 | **复用现有字段** | 从 ai_analysis_results 表 JOIN 获取 category 和 reason |
| 16 | AI category 字段 | **直接使用 AI 返回值** | 不做分类映射 |

---

## 三、数据表说明

### 3.1 核心表关系

| 表名 | 说明 | 关键字段 |
|------|------|----------|
| `test_scripts` | 脚本主表 | status (NG/ERROR 表示失败) |
| `ng_analyses` | 待分析/已分析记录 | assignee (空=待分析，有值=已分析) |
| `ai_analysis_results` | AI分析结果 | category, reason, suggestion, confidence, status |

### 3.2 脚本状态判断逻辑

```
待分析脚本：
  从 test_scripts 表查询 status IN ('NG', 'ERROR') 的脚本
  （排除 ng_analyses 表中已有 assignee 的脚本，即已分析的脚本）

待分析 vs 已分析（通过 ng_analyses 表区分）：
  ng_analyses.assignee 为空或 NULL → 待分析
  ng_analyses.assignee 有值 → 已分析
```

---

## 四、日志目录结构

### 4.1 日志目录

```
{项目根目录}\log\{version}\
示例：
D:\AI_Script\AIAnasys\qoder_new\qoder\log\V9\
```

### 4.2 日志文件名

- 格式：`{script_name}.log`
- 特殊字符处理：`, /, \, :, *, ?, ", <, >, |` 会被替换为 `_`
- 文件名长度限制：200字符

### 4.3 日志查找逻辑

```python
def find_log_file(script_name: str, log_base_dir: str) -> Optional[str]:
    """
    查找对应的日志文件

    尝试顺序：
    1. {script_name}.log
    2. 模糊匹配（以 script_name 开头）
    """
    safe_name = script_name.replace('/', '_').replace('\\', '_').replace(':', '_')
    safe_name = safe_name.replace('*', '_').replace('?', '_').replace('"', '_')
    safe_name = safe_name.replace('<', '_').replace('>', '_').replace('|', '_')

    log_file = os.path.join(log_base_dir, f"{safe_name}.log")
    if os.path.exists(log_file):
        return log_file

    # 模糊匹配
    base_name = os.path.splitext(safe_name)[0]
    try:
        for f in os.listdir(log_base_dir):
            if f.startswith(base_name) and f.endswith('.log'):
                return os.path.join(log_base_dir, f)
    except Exception:
        pass

    return None
```

---

## 五、分析流程

### 5.1 定时任务流程

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          定时任务流程 (每天 8:00)                        │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  1. 定时任务触发                                                        │
│         │                                                                │
│         ▼                                                                │
│  2. 用户手动执行 export_ng_logs 脚本导出日志                             │
│         │                                                                │
│         ▼                                                                │
│  3. 日志文件保存到 log/{version}/ 目录                                  │
│         ││
│         ▼                                                                │
│  4. 从 test_scripts 表查询 NG/ERROR 脚本                                │
│     (排除 ng_analyses 表中已有 assignee 的脚本)                          │
│         │                                                                │
│         ▼                                                                │
│  5. 遍历每个待分析脚本（每次最多400个）                                   │
│         │                                                                │
│         ▼                                                                │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  5.1  查找日志文件 log/{version}/{script_name}.log            │   │
│  │  5.2  日志文件不存在? ──是──> 跳过该脚本                       │   │
│  │  5.3  规则分析                                                  │   │
│  │  5.4  置信度 >= 0.9?                                            │   │
│  │       ├── 是 ──> 保存规则结果到 ai_analysis_results           │   │
│  │       └── 否 ──> 继续                                          │   │
│  │  5.5  TCL脚本?                                                  │   │
│  │       ├── 是 ──> 跳过（不做任何操作）                          │   │
│  │       └── 否 ──> 调用 MiniMax AI 分析                          │   │
│  │  5.6  保存结果到 ai_analysis_results 表                        │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│         │                                                                │
│         ▼                                                                │
│  6. 完成分析                                                            │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 5.2 分析决策树

```
脚本执行失败
    ↓
查找日志文件 log/V9/{script_name}.log
    ↓
日志存在？
    ├── 否 → 跳过
    └── 是 → 继续
         ↓
    规则分析
         ↓
    置信度 >= 0.9？
    ├── 是 → 保存规则结果到 ai_analysis_results
    └── 否 → 继续
         ↓
    是 TCL 脚本？
    ├── 是 → 跳过（不做任何操作）
    └── 否 → 调用 MiniMax AI 分析
         ↓
    保存 AI 结果到 ai_analysis_results
```

---

## 六、AI分析结果写入

### 6.1 目标表

**ai_analysis_results** 表（只写入此表，不写入 ng_analyses）

### 6.2 写入字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| script_id | INT | 脚本ID |
| execution_id | INT | 执行记录ID（可选） |
| category | VARCHAR | AI分析分类 |
| reason | TEXT | 分析原因 |
| suggestion | TEXT | 修复建议 |
| confidence | FLOAT | 置信度 (0-1) |
| ai_response | TEXT | AI原始响应 |
| error_message | TEXT | 错误信息 |
| status | VARCHAR | pending/analyzing/completed/fail |
| created_at | DATETIME | 创建时间 |
| analyzed_at | DATETIME | 分析完成时间 |

### 6.3 数据更新策略

- 不排除已有分析结果的脚本
- 重复分析时更新为最新结果（UPDATE 而非 INSERT）

---

## 七、前端待分析页面显示

### 7.1 修改内容

`/api/ng-analysis` API 增加 LEFT JOIN `ai_analysis_results` 表

### 7.2 显示逻辑

待分析页面复用现有的"原因分类"和"详细原因"字段：
- **原因分类**：从 `ai_analysis_results.category` 获取
- **详细原因**：从 `ai_analysis_results.reason` 获取

### 7.3 API 返回字段增加

```json
{
  "items": [
    {
      "script_id": 123,
      "script_name": "xxx.py",
      "status": "NG",
      // ... 原有字段 ...

      // 新增字段（来自 ai_analysis_results）
      "ai_category": "参数错误",
      "ai_reason": "测试用例中缺少必填参数 username",
      "ai_confidence": 0.85
    }
  ]
}
```

---

## 八、定时任务配置

### 8.1 配置参数

- **触发时间**：每天 08:00
- **执行频率**：每天多次
- **批次大小**：每次最多分析 400 个脚本
- **终止条件**：直到前一天所有待分析的 NG 都被分析完成

### 8.2 实现方式

使用 Flask-APScheduler 或系统 cron

---

## 九、TCL 脚本处理

### 9.1 处理原则

TCL 脚本直接跳过整个 AI 分析流程，不写入任何分析结果。

### 9.2 判断逻辑

```python
def is_tcl_script(script_name: str) -> bool:
    """判断是否为 TCL 脚本"""
    return script_name.lower().endswith('.tcl')
```

### 9.3 处理流程

```
非 TCL 脚本：
  正常规则分析 → 置信度判断 → AI 分析或保存

TCL 脚本：
  正常规则分析 → 置信度判断
                │
                ├── 置信度 >= 0.9 → 保存规则结果
                └── 置信度 < 0.9 → 跳过（不做任何操作）
```

---

## 十、涉及的文件

### 10.1 需要修改的文件

| 文件路径 | 修改内容 |
|----------|----------|
| `backend/app.py` | 修改 `/api/ng-analysis` API JOIN ai_analysis_results 表，注册定时任务 |
| `backend/integrated_ai_analysis.py` | 整合 MiniMax API，添加日志读取和 TCL 判断逻辑 |

### 10.2 需要新建的文件

| 文件路径 | 说明 |
|----------|------|
| `backend/ai_analysis_tasks.py` | 定时任务逻辑 |

### 10.3 可复用的文件

| 文件路径 | 说明 |
|----------|------|
| `backend/ai_analysis_service_minimax.py` | MiniMax API 服务 |
| `backend/smart_batch_analyzer.py` | 日志解析工具 |
| `backend/pytestlog_error_nav.py` | 错误导航工具 |
| `backend/export_ng_logs.py` | 日志导出工具 |

---

## 十一、实现步骤（计划）

### 阶段一：核心功能实现

1. [ ] 创建 `ai_analysis_tasks.py` 定时任务模块
2. [ ] 在 `app.py` 中注册定时任务（每天8点，每次最多400个）
3. [ ] 修改 `integrated_ai_analysis.py` 整合 MiniMax API
   - 支持从本地日志文件 `log/{version}/{script_name}.log` 读取
   - 添加 TCL 脚本跳过逻辑
4. [ ] 修改 `/api/ng-analysis` API，增加 LEFT JOIN `ai_analysis_results` 表

### 阶段二：测试验证

1. [ ] 本地测试
2. [ ] 上线部署

---

## 十二、技术要点

### 12.1 MiniMax API 配置

```python
API_URL = "https://api.minimaxi.com/v1/chat/completions"
MODEL = "MiniMax-M2.6"
```

### 12.2 日志压缩

对于 CheckCommand 重试信息，使用 `compress_retry=True` 压缩：

```python
from pytestlog_error_nav import render_full_error_tree
tree_content, topo_info = render_full_error_tree(log_str, compress_retry=True)
```

### 12.3 日志文件路径

```python
import os

def get_log_file_path(script_name: str, version: str = 'V9') -> str:
    """获取脚本对应的日志文件路径"""
    # 项目根目录/log/{version}/{script_name}.log
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    safe_name = script_name.replace('/', '_').replace('\\', '_').replace(':', '_')
    safe_name = safe_name.replace('*', '_').replace('?', '_').replace('"', '_')
    safe_name = safe_name.replace('<', '_').replace('>', '_').replace('|', '_')
    return os.path.join(project_root, 'log', version, f"{safe_name}.log")
```

### 12.4 数据更新逻辑

```python
def save_ai_analysis_result(script_id: int, result: dict):
    """保存或更新 AI 分析结果"""
    existing = AIAnalysisResult.query.filter_by(script_id=script_id).first()

    if existing:
        # 更新现有记录
        existing.category = result['category']
        existing.reason = result['reason']
        existing.suggestion = result['suggestion']
        existing.confidence = result['confidence']
        existing.ai_response = result.get('ai_response')
        existing.status = 'completed'
        existing.analyzed_at = datetime.now()
    else:
        # 创建新记录
        new_result = AIAnalysisResult(
            script_id=script_id,
            category=result['category'],
            reason=result['reason'],
            suggestion=result['suggestion'],
            confidence=result['confidence'],
            ai_response=result.get('ai_response'),
            status='completed'
        )
        db.session.add(new_result)

    db.session.commit()
```

---

## 十三、备注

- 创建人：Matrix Agent
- 参与人：（待补充）
- API 选择确认时间：2026-05-11
- 定时任务配置确认时间：2026-05-11
- TCL 脚本处理确认时间：2026-05-11
- 数据存储确认时间：2026-05-11
- 前端显示确认时间：2026-05-11
