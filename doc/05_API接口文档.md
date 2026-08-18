# API接口文档

## 1. API概述

### 1.1 API架构
系统采用Flask蓝图(Blueprint)架构，将不同功能模块的API分离到独立的蓝图模块中。

**蓝图注册**：
```python
# 主应用API
app.register_blueprint(rerun_bp)          # 重跑任务API
app.register_blueprint(task_mgmt_bp)      # 任务管理API  
app.register_blueprint(ai_training_bp)    # AI训练API
app.register_blueprint(assignment_bp)     # 任务指派API
```

### 1.2 API基础路径

| 模块 | 基础路径 | 蓝图文件 |
|-----|---------|---------|
| 主应用 | /api | app.py |
| 重跑任务 | /api/rerun | rerun_api.py |
| 任务管理 | /api/task-management | task_management_api.py |
| AI训练 | /api/ai_training | ai_training_api.py |
| 任务指派 | /api/assignments | assignment_api.py |

### 1.3 响应格式

**成功响应**：
```json
{
    "success": true,
    "data": { ... },
    "message": "操作成功"
}
```

**错误响应**：
```json
{
    "success": false,
    "error": "错误描述",
    "code": 400
}
```

**分页响应**：
```json
{
    "items": [...],
    "total": 100,
    "page": 1,
    "per_page": 20,
    "pages": 5
}
```

---

## 2. 主应用API (app.py)

### 2.1 规格点管理API

#### 2.1.1 获取规格点列表
```
GET /api/specifications
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本筛选 |
| page | int | 否 | 页码，默认1 |
| per_page | int | 否 | 每页数量，默认20 |

**响应示例**：
```json
{
    "items": [
        {
            "id": 1,
            "version": "V9",
            "spec_name": "基础功能测试",
            "module": "基础模块",
            "description": "基础功能规格描述",
            "test_point_count": 5,
            "created_at": "2026-01-01T10:00:00"
        }
    ],
    "total": 50,
    "page": 1,
    "per_page": 20
}
```

#### 2.1.2 创建规格点
```
POST /api/specifications
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 是 | 版本号 |
| spec_name | string | 是 | 规格点名称 |
| module | string | 否 | 所属模块 |
| description | text | 否 | 描述 |

---

### 2.2 测试脚本API

#### 2.2.1 获取脚本列表
```
GET /api/scripts
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本筛选 |
| status | string | 否 | 状态筛选(pass/fail) |
| team_name | string | 否 | 小组筛选 |
| search | string | 否 | 名称搜索 |
| page | int | 否 | 页码 |
| per_page | int | 否 | 每页数量 |

**响应示例**：
```json
{
    "items": [
        {
            "id": 1,
            "script_name": "test_basic.tcl",
            "script_path": "http://svn/...",
            "status": "fail",
            "error_message": "断言失败",
            "failure_category": "assertion_error",
            "execution_count": 5,
            "team_name": "基础组",
            "last_run": "2026-01-08T10:00:00",
            "has_ng_analysis": true,
            "has_ai_analysis": false
        }
    ],
    "total": 1000,
    "page": 1,
    "per_page": 20
}
```

#### 2.2.2 获取脚本详情
```
GET /api/scripts/:id
```

**响应示例**：
```json
{
    "id": 1,
    "script_name": "test_basic.tcl",
    "script_path": "http://svn/...",
    "version": "V9",
    "status": "fail",
    "error_message": "断言失败...",
    "failure_category": "assertion_error",
    "execution_count": 5,
    "team_name": "基础组",
    "last_run": "2026-01-08T10:00:00",
    "needs_rerun": true,
    "last_rerun_result": null,
    "executions": [
        {
            "id": 100,
            "status": "fail",
            "executed_at": "2026-01-08T10:00:00",
            "task_id": "ITC123"
        }
    ],
    "ng_analysis": {
        "category": "断言失败",
        "reason": "期望值不匹配",
        "status": "analyzing"
    },
    "ai_analysis": null
}
```

#### 2.2.3 获取脚本执行历史
```
GET /api/scripts/:id/executions
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| limit | int | 否 | 限制数量，默认10 |

---

### 2.3 执行日志API

#### 2.3.1 获取执行日志
```
GET /api/executions/:id/log
```

**响应示例(TCL脚本)**：
```json
{
    "log_type": "xml",
    "entries": [
        {
            "time": "2026-01-08 10:00:01",
            "origin": "设备A",
            "level": "INFO",
            "message": "开始执行测试"
        },
        {
            "time": "2026-01-08 10:00:05",
            "origin": "设备A",
            "level": "ERROR",
            "message": "断言失败: 期望值1，实际值2"
        }
    ]
}
```

**响应示例(Python脚本)**：
```json
{
    "log_type": "text",
    "content": "执行开始...\n断言失败...\n执行结束"
}
```

---

### 2.4 看板统计API

#### 2.4.1 获取看板统计
```
GET /api/dashboard/stats
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本筛选 |

**响应示例**：
```json
{
    "total_scripts": 1234,
    "pass_scripts": 1050,
    "fail_scripts": 182,
    "skip_scripts": 2,
    "pass_rate": 85.3,
    "pending_ng_analysis": 45,
    "pending_ai_analysis": 120,
    "by_team": [
        {
            "team_name": "基础组",
            "total": 200,
            "pass": 180,
            "fail": 20
        }
    ]
}
```

#### 2.4.2 获取趋势数据
```
GET /api/dashboard/trend
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| days | int | 否 | 天数，默认7 |

---

### 2.5 NG分析API

#### 2.5.1 获取NG脚本列表
```
GET /api/ng/scripts
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本筛选 |
| category | string | 否 | 分类筛选 |
| analyzed | boolean | 否 | 是否已分析 |
| page | int | 否 | 页码 |

#### 2.5.2 创建NG分析记录
```
POST /api/ng/analyses
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| script_id | int | 是 | 脚本ID |
| version | string | 是 | 版本号 |
| category_id | int | 是 | 分类ID |
| analysis_reason | text | 是 | 分析原因 |
| suggestion | text | 否 | 修复建议 |
| assignee | string | 否 | 指派人 |

#### 2.5.3 获取NG分类列表
```
GET /api/ng/categories
```

---

## 3. 重跑任务API (rerun_api.py)

### 3.1 任务管理接口

#### 3.1.1 获取重跑任务列表
```
GET /api/rerun/tasks
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| status | string | 否 | 状态筛选(pending/running/completed/failed) |
| page | int | 否 | 页码，默认1 |
| per_page | int | 否 | 每页数量，默认20 |

**响应示例**：
```json
{
    "items": [
        {
            "id": 1,
            "task_type": "failed",
            "status": "running",
            "itc_task_id": "ITC12345",
            "total_scripts": 50,
            "completed_scripts": 30,
            "passed_scripts": 25,
            "failed_scripts": 5,
            "retry_count": 0,
            "created_at": "2026-01-08T08:00:00",
            "updated_at": "2026-01-08T10:00:00"
        }
    ],
    "total": 10,
    "page": 1,
    "per_page": 20
}
```

#### 3.1.2 获取任务详情
```
GET /api/rerun/tasks/:id
```

**响应示例**：
```json
{
    "id": 1,
    "task_type": "failed",
    "status": "running",
    "itc_task_id": "ITC12345",
    "total_scripts": 50,
    "completed_scripts": 30,
    "passed_scripts": 25,
    "failed_scripts": 5,
    "progress": 60.0,
    "scripts": [
        {
            "id": 101,
            "script_name": "test.tcl",
            "script_path": "http://svn/...",
            "status": "pending",
            "rerun_result": null
        }
    ],
    "created_at": "2026-01-08T08:00:00"
}
```

#### 3.1.3 取消任务
```
POST /api/rerun/tasks/:id/cancel
```

**响应示例**：
```json
{
    "success": true,
    "message": "任务已取消",
    "task_id": 1,
    "status": "cancelled"
}
```

#### 3.1.4 重试任务
```
POST /api/rerun/tasks/:id/retry
```

---

### 3.2 手动启动接口

#### 3.2.1 手动启动重跑
```
POST /api/rerun/start
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本号，默认V9 |
| task_type | string | 否 | 任务类型(failed/not_executed/all)，默认failed |
| script_ids | array | 否 | 指定脚本ID列表 |
| min_fail_rate | float | 否 | 最小失败率阈值，默认0.5 |

**响应示例**：
```json
{
    "success": true,
    "task_id": 123,
    "total_scripts": 50,
    "message": "重跑任务已创建"
}
```

---

### 3.3 统计接口

#### 3.3.1 获取统计信息
```
GET /api/rerun/stats
```

**响应示例**：
```json
{
    "total_tasks": 100,
    "running_tasks": 2,
    "completed_tasks": 95,
    "failed_tasks": 3,
    "total_scripts_rerun": 5000,
    "total_passed": 4500,
    "success_rate": 90.0
}
```

---

## 4. 任务管理API (task_management_api.py)

### 4.1 同步接口

#### 4.1.1 手动同步ITC结果
```
POST /api/task-management/sync
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本号，默认V9 |
| task_patterns | array | 否 | 任务名称模式列表 |
| recent_count | int | 否 | 同步最近N次，默认10 |

**响应示例**：
```json
{
    "success": true,
    "message": "同步任务已启动，请稍后查看结果"
}
```

---

### 4.2 重跑触发接口

#### 4.2.1 触发重跑任务
```
POST /api/task-management/rerun/trigger
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本号 |
| task_type | string | 否 | 任务类型 |
| script_ids | array | 否 | 指定脚本ID |
| min_fail_rate | float | 否 | 失败率阈值 |

---

### 4.3 AI分析接口

#### 4.3.1 触发AI分析
```
POST /api/task-management/ai-analysis/trigger
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| script_ids | array | 否 | 指定脚本ID列表(为空则分析所有未分析脚本) |
| use_log | boolean | 否 | 是否使用日志内容 |

**响应示例**：
```json
{
    "success": true,
    "message": "AI分析任务已启动",
    "total_scripts": 50
}
```

#### 4.3.2 获取AI分析统计
```
GET /api/task-management/ai-analysis/stats
```

**响应示例**：
```json
{
    "total_analyzed": 500,
    "pending": 120,
    "by_category": [
        {
            "category": "assertion_error",
            "count": 200,
            "avg_confidence": 0.85
        }
    ],
    "avg_confidence": 0.82
}
```

#### 4.3.3 获取AI分析列表
```
GET /api/task-management/ai-analysis/results
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| category | string | 否 | 分类筛选 |
| status | string | 否 | 状态筛选 |
| page | int | 否 | 页码 |

---

### 4.4 导出接口

#### 4.4.1 导出NG报告
```
POST /api/task-management/export/ng-report
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| version | string | 否 | 版本号 |
| format | string | 否 | 格式(xlsx/csv)，默认xlsx |

**响应**：返回文件下载

---

## 5. AI训练API (ai_training_api.py)

### 5.1 训练案例接口

#### 5.1.1 获取训练案例列表
```
GET /api/ai_training/cases
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| category | string | 否 | 分类筛选 |
| source | string | 否 | 来源筛选 |
| page | int | 否 | 页码 |

#### 5.1.2 添加训练案例
```
POST /api/ai_training/cases
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| script_name | string | 是 | 脚本名称 |
| error_message | text | 是 | 错误信息 |
| log_excerpt | text | 否 | 日志摘要 |
| correct_category | string | 是 | 正确分类 |
| correct_reason | text | 是 | 正确原因 |
| correct_suggestion | text | 否 | 正确建议 |
| annotator | string | 否 | 标注人 |

#### 5.1.3 更新训练案例
```
PUT /api/ai_training/cases/:id
```

#### 5.1.4 删除训练案例
```
DELETE /api/ai_training/cases/:id
```

---

### 5.2 反馈接口

#### 5.2.1 提交反馈
```
POST /api/ai_training/feedback
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| analysis_id | int | 是 | 分析结果ID |
| feedback_type | string | 是 | 反馈类型(correct/incorrect/partial) |
| corrected_category | string | 否 | 修正分类 |
| corrected_reason | text | 否 | 修正原因 |
| corrected_suggestion | text | 否 | 修正建议 |
| feedback_comment | text | 否 | 反馈备注 |
| user_name | string | 否 | 用户名 |

---

### 5.3 训练统计接口

#### 5.3.1 获取训练统计
```
GET /api/ai_training/stats
```

**响应示例**：
```json
{
    "total_cases": 200,
    "by_category": [
        {
            "category": "assertion_error",
            "count": 80
        }
    ],
    "by_source": [
        {
            "source": "manual",
            "count": 150
        },
        {
            "source": "feedback",
            "count": 50
        }
    ],
    "avg_used_count": 5.2
}
```

#### 5.3.2 导出训练数据
```
GET /api/ai_training/export
```

#### 5.3.3 导入训练数据
```
POST /api/ai_training/import
```

---

## 6. 任务指派API (assignment_api.py)

### 6.1 指派管理接口

#### 6.1.1 获取指派列表
```
GET /api/assignments/
```

**Query参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| script_id | int | 否 | 脚本ID筛选 |
| assignee | string | 否 | 处理人筛选 |
| status | string | 否 | 状态筛选 |
| page | int | 否 | 页码 |

**响应示例**：
```json
{
    "items": [
        {
            "id": 1,
            "script_id": 100,
            "script_name": "test.tcl",
            "assignee": "张三",
            "assigner": "经理",
            "problem_description": "断言失败问题",
            "priority": "high",
            "status": "pending",
            "assigned_at": "2026-01-08T10:00:00"
        }
    ],
    "total": 20,
    "page": 1
}
```

#### 6.1.2 创建指派
```
POST /api/assignments/
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| script_id | int | 是 | 脚本ID |
| assignee | string | 是 | 处理人 |
| problem_description | text | 是 | 问题描述 |
| priority | string | 否 | 优先级，默认medium |

**响应示例**：
```json
{
    "success": true,
    "id": 1,
    "message": "任务指派成功，企业微信通知已发送"
}
```

#### 6.1.3 更新指派状态
```
PUT /api/assignments/:id
```

**Body参数**：
| 参数 | 类型 | 必填 | 描述 |
|-----|------|-----|------|
| status | string | 是 | 新状态(in_progress/completed/closed) |
| resolution | text | 否 | 处理结果 |
| resolution_type | string | 否 | 结果类型 |

---

## 7. API调用流程图

### 7.1 完整请求处理流程

```mermaid
sequenceDiagram
    participant Client as 客户端
    participant Flask as Flask应用
    participant Blueprint as API蓝图
    participant Service as 业务服务
    participant Model as 数据模型
    participant DB as 数据库
    
    Client->>Flask: HTTP请求
    Flask->>Flask: 解析URL和路由
    Flask->>Blueprint: 调用蓝图处理函数
    Blueprint->>Blueprint: 验证参数
    Blueprint->>Service: 调用业务逻辑
    Service->>Model: 数据操作
    Model->>DB: 执行SQL
    DB-->>Model: 返回结果
    Model-->>Service: ORM对象
    Service-->>Blueprint: 处理结果
    Blueprint->>Blueprint: 序列化JSON
    Blueprint-->>Flask: 返回响应
    Flask-->>Client: HTTP响应
```

### 7.2 同步任务API调用流程

```mermaid
sequenceDiagram
    participant FE as 前端
    participant API as task_management_api
    participant Thread as 后台线程
    participant Sync as sync_itc_results
    participant ITC as ITC API
    
    FE->>API: POST /sync
    API->>Thread: 创建后台线程
    Thread->>Sync: 执行同步
    API-->>FE: 返回任务启动消息
    
    Sync->>ITC: 获取任务列表
    ITC-->>Sync: 返回任务数据
    Sync->>Sync: 处理脚本数据
    Sync->>Sync: 更新数据库
    
    FE->>API: GET /scripts (轮询)
    API-->>FE: 返回更新后的数据
```

---

## 8. 错误码定义

| 错误码 | 描述 | 处理建议 |
|-------|------|---------|
| 400 | 参数错误 | 检查请求参数 |
| 401 | 未授权 | 检查认证信息 |
| 403 | 禁止访问 | 检查权限 |
| 404 | 资源不存在 | 检查资源ID |
| 409 | 冲突 | 检查资源状态 |
| 429 | 请求过多 | 降低请求频率 |
| 500 | 服务器错误 | 查看服务器日志 |
| 503 | 服务不可用 | 检查服务状态 |

---

## 9. API调用示例

### 9.1 Python调用示例
```python
import requests

# 获取脚本列表
response = requests.get(
    'http://localhost:5000/api/scripts',
    params={
        'version': 'V9',
        'status': 'fail',
        'page': 1
    }
)
data = response.json()

# 触发重跑任务
response = requests.post(
    'http://localhost:5000/api/task-management/rerun/trigger',
    json={
        'version': 'V9',
        'task_type': 'failed',
        'min_fail_rate': 0.5
    }
)
result = response.json()
```

### 9.2 JavaScript调用示例
```javascript
// 获取脚本列表
fetch('/api/scripts?version=V9&status=fail&page=1')
    .then(response => response.json())
    .then(data => {
        console.log('脚本总数:', data.total);
        data.items.forEach(script => {
            console.log(script.script_name);
        });
    });

// 创建NG分析
fetch('/api/ng/analyses', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        script_id: 100,
        version: 'V9',
        category_id: 1,
        analysis_reason: '断言失败，期望值不匹配'
    })
})
    .then(response => response.json())
    .then(result => {
        if (result.success) {
            alert('分析记录创建成功');
        }
    });
```

---

## 10. API性能优化建议

### 10.1 分页优化
- 使用适当的per_page值(建议20-50)
- 避免一次性获取大量数据

### 10.2 缓存策略
- 统计数据可缓存5分钟
- 分类列表可缓存1小时

### 10.3 批量操作
- 使用批量接口减少请求次数
- 避免频繁的单个资源查询

### 10.4 异步处理
- 同步和分析任务使用后台线程
- 通过轮询或回调获取结果