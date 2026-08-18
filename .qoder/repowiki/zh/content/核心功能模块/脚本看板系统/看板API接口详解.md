# 看板API接口详解

<cite>
**本文档引用的文件**
- [backend/app.py](file://backend/app.py)
- [backend/models.py](file://backend/models.py)
- [backend/config.py](file://backend/config.py)
- [backend/task_management_api.py](file://backend/task_management_api.py)
- [static/js/dashboard.js](file://static/js/dashboard.js)
- [templates/dashboard.html](file://templates/dashboard.html)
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

## 简介

本项目是一个基于Flask的测试脚本看板系统，提供了完整的测试执行监控、数据分析和故障诊断功能。系统通过RESTful API接口向前端提供实时的测试数据，包括脚本执行状态、失败分析、重跑任务跟踪等功能。

## 项目结构

项目采用典型的三层架构设计：
- **前端层**: Vue.js + JavaScript + HTML模板
- **后端层**: Flask Web框架 + SQLAlchemy ORM
- **数据层**: MySQL数据库

```mermaid
graph TB
subgraph "前端层"
FE1[Dashboard页面]
FE2[脚本详情页面]
FE3[NG分析页面]
end
subgraph "后端层"
BE1[Flask应用]
BE2[API路由]
BE3[任务管理API]
BE4[数据库模型]
end
subgraph "数据层"
DB1[MySQL数据库]
DB2[测试脚本表]
DB3[执行历史表]
DB4[AI分析结果表]
end
FE1 --> BE1
FE2 --> BE1
FE3 --> BE1
BE1 --> BE2
BE1 --> BE3
BE2 --> BE4
BE3 --> BE4
BE4 --> DB1
DB1 --> DB2
DB1 --> DB3
DB1 --> DB4
```

**图表来源**
- [backend/app.py:12-27](file://backend/app.py#L12-L27)
- [backend/models.py:1-160](file://backend/models.py#L1-L160)

**章节来源**
- [backend/app.py:1-1215](file://backend/app.py#L1-L1215)
- [backend/models.py:1-160](file://backend/models.py#L1-L160)

## 核心组件

### 数据库模型

系统使用SQLAlchemy ORM定义了以下核心数据模型：

```mermaid
erDiagram
SPECIFICATIONS {
int id PK
string version
string spec_name
string module
text description
datetime created_at
datetime updated_at
}
TEST_POINTS {
int id PK
int spec_id FK
string version
string point_name
string priority
boolean is_automated
datetime created_at
datetime updated_at
}
TEST_SCRIPTS {
int id PK
int point_id FK
string version
string script_name
string script_path
string status
float execution_time
text error_message
string failure_category
int execution_count
datetime last_run
datetime created_at
datetime updated_at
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
string itc_script_id
string itc_feature_name
string itc_log_file
string itc_executor
string itc_executor_ip
}
SPECIFICATIONS ||--o{ TEST_POINTS : "包含"
TEST_POINTS ||--o{ TEST_SCRIPTS : "包含"
TEST_SCRIPTS ||--o{ SCRIPT_EXECUTIONS : "执行历史"
```

**图表来源**
- [backend/models.py:6-160](file://backend/models.py#L6-L160)

### API路由结构

系统主要提供以下API接口：

| 接口类型 | HTTP方法 | URL模式 | 功能描述 |
|---------|---------|---------|----------|
| 看板接口 | GET | `/api/dashboard/summary` | 获取看板汇总数据 |
| 看板接口 | GET | `/api/dashboard/recent-failures` | 获取最近失败的脚本 |
| 脚本接口 | GET | `/api/scripts` | 获取脚本列表（支持分页） |
| 脚本接口 | GET | `/api/scripts/{id}` | 获取脚本详情 |
| 日志接口 | GET | `/api/scripts/{id}/executions/{execution_id}/log` | 获取脚本执行日志 |

**章节来源**
- [backend/app.py:196-326](file://backend/app.py#L196-L326)

## 架构概览

系统采用前后端分离的设计模式，前端通过AJAX请求后端API获取数据，后端使用Flask路由处理请求并返回JSON格式的响应。

```mermaid
sequenceDiagram
participant Browser as "浏览器"
participant Frontend as "前端JavaScript"
participant Backend as "Flask后端"
participant Database as "MySQL数据库"
Browser->>Frontend : 加载看板页面
Frontend->>Backend : GET /api/dashboard/summary?version=V9
Backend->>Database : 查询脚本统计
Database-->>Backend : 统计数据
Backend->>Database : 查询测试点统计
Database-->>Backend : 统计数据
Backend-->>Frontend : JSON响应
Frontend->>Backend : GET /api/dashboard/recent-failures?version=V9&limit=10
Backend->>Database : 查询最近失败脚本
Database-->>Backend : 脚本列表
Backend-->>Frontend : JSON响应
Frontend->>Backend : GET /api/scripts?page=1&per_page=100
Backend->>Database : 分页查询脚本
Database-->>Backend : 脚本列表
Backend-->>Frontend : JSON响应
```

**图表来源**
- [backend/app.py:227-326](file://backend/app.py#L227-L326)
- [static/js/dashboard.js:28-180](file://static/js/dashboard.js#L28-L180)

## 详细组件分析

### 看板汇总接口

#### 接口规范

**HTTP方法**: GET  
**URL模式**: `/api/dashboard/summary`  
**请求参数**:

| 参数名 | 类型 | 必填 | 默认值 | 描述 |
|--------|------|------|--------|------|
| version | string | 否 | V9 | 版本号过滤条件 |

**响应格式**:

```json
{
  "scripts": {
    "total": 150,
    "passed": 120,
    "failed": 30,
    "pass_rate": 80.0
  },
  "coverage": {
    "total": 80,
    "automated": 60,
    "automation_rate": 75.0
  },
  "rerun": {
    "id": 1,
    "task_type": "failed",
    "status": "running",
    "itc_task_id": "ITC-20240101-001",
    "total_scripts": 50,
    "completed_scripts": 25,
    "passed_scripts": 20,
    "failed_scripts": 5,
    "retry_count": 1,
    "created_at": "2024-01-01T10:00:00Z",
    "updated_at": "2024-01-01T12:30:00Z",
    "progress": 50.0
  }
}
```

**错误处理**:
- 404: 版本不存在时返回标准错误响应
- 500: 数据库查询异常时返回服务器错误

**使用示例**:

前端JavaScript调用:
```javascript
fetch('/api/dashboard/summary?version=V9')
  .then(response => response.json())
  .then(data => {
    // 更新页面统计数据
    document.getElementById('total-scripts').textContent = data.scripts.total;
    document.getElementById('pass-rate').textContent = data.scripts.pass_rate + '%';
  })
  .catch(error => console.error('加载失败:', error));
```

后端Python调用:
```python
import requests

def get_dashboard_summary(version='V9'):
    url = f'http://localhost:5000/api/dashboard/summary?version={version}'
    response = requests.get(url, timeout=30)
    
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f'API调用失败: {response.status_code}')
```

**章节来源**
- [backend/app.py:227-290](file://backend/app.py#L227-L290)
- [static/js/dashboard.js:28-55](file://static/js/dashboard.js#L28-L55)

### 最近失败脚本接口

#### 接口规范

**HTTP方法**: GET  
**URL模式**: `/api/dashboard/recent-failures`  
**请求参数**:

| 参数名 | 类型 | 必填 | 默认值 | 描述 |
|--------|------|------|--------|------|
| version | string | 否 | V9 | 版本号过滤条件 |
| limit | integer | 否 | 10 | 返回记录数量限制 |

**响应格式**:

```json
[
  {
    "id": 101,
    "name": "test_login.py",
    "status": "fail",
    "error_message": "AssertionError: Expected True but got False",
    "failure_category": "assertion_error",
    "last_run": "2024-01-01T14:30:00Z",
    "test_point": {
      "id": 5,
      "name": "用户登录功能"
    }
  }
]
```

**错误处理**:
- 404: 当查询结果为空时返回空数组而非错误
- 500: 数据库查询异常时返回服务器错误

**使用示例**:

前端JavaScript调用:
```javascript
function loadFailedScripts() {
  fetch(`/api/dashboard/recent-failures?version=${currentVersion}&limit=10`)
    .then(response => response.json())
    .then(data => {
      const container = document.getElementById('failed-scripts-list');
      if (data.length === 0) {
        container.innerHTML = '<p>暂无失败的脚本</p>';
      } else {
        // 渲染失败脚本列表
        container.innerHTML = data.map(script => `
          <div class="failed-script-item" onclick="viewScriptDetail(${script.id})">
            <strong>${script.name}</strong>
            <span class="badge badge-fail">失败</span>
            <small>最后运行: ${script.last_run}</small>
          </div>
        `).join('');
      }
    });
}
```

**章节来源**
- [backend/app.py:196-225](file://backend/app.py#L196-L225)
- [static/js/dashboard.js:139-180](file://static/js/dashboard.js#L139-L180)

### 脚本列表接口

#### 接口规范

**HTTP方法**: GET  
**URL模式**: `/api/scripts`  
**请求参数**:

| 参数名 | 类型 | 必填 | 默认值 | 描述 |
|--------|------|------|--------|------|
| version | string | 否 | V9 | 版本号过滤条件 |
| status | string | 否 | 无 | 状态过滤条件（pass/fail/skip） |
| page | integer | 否 | 1 | 页码 |
| per_page | integer | 否 | 100 | 每页记录数 |

**响应格式**:

```json
{
  "items": [
    {
      "id": 101,
      "version": "V9",
      "name": "test_login.py",
      "path": "/scripts/test_login.py",
      "status": "fail",
      "execution_time": 15.5,
      "failure_category": "assertion_error",
      "last_run": "2024-01-01T14:30:00Z"
    }
  ],
  "total": 1500,
  "page": 1,
  "per_page": 100,
  "pages": 15
}
```

**错误处理**:
- 404: 当page超出范围时返回空数组
- 500: 数据库查询异常时返回服务器错误

**使用示例**:

前端JavaScript调用:
```javascript
function loadScriptList(page = 1, perPage = 100) {
  const params = new URLSearchParams({
    version: currentVersion,
    page: page,
    per_page: perPage
  });
  
  fetch(`/api/scripts?${params}`)
    .then(response => response.json())
    .then(data => {
      // 渲染脚本列表
      renderScriptList(data.items);
      // 更新分页控件
      updatePagination(data);
    });
}
```

**章节来源**
- [backend/app.py:292-326](file://backend/app.py#L292-L326)

### 脚本详情接口

#### 接口规范

**HTTP方法**: GET  
**URL模式**: `/api/scripts/{id}`  
**路径参数**:

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| id | integer | 是 | 脚本ID |

**响应格式**:

```json
{
  "id": 101,
  "version": "V9",
  "name": "test_login.py",
  "path": "/scripts/test_login.py",
  "status": "fail",
  "execution_time": 15.5,
  "execution_count": 3,
  "error_message": "AssertionError: Expected True but got False",
  "failure_category": "assertion_error",
  "last_run": "2024-01-01T14:30:00Z",
  "test_point": {
    "id": 5,
    "name": "用户登录功能"
  },
  "ai_analysis": {
    "id": 1,
    "category": "assertion_error",
    "reason": "用户名或密码验证失败",
    "suggestion": "检查用户凭据配置",
    "confidence": 0.85,
    "analyzed_at": "2024-01-01T15:00:00Z"
  },
  "executions": [
    {
      "id": 1001,
      "status": "fail",
      "execution_time": 16.2,
      "error_message": "AssertionError: Expected True but got False",
      "failure_category": "assertion_error",
      "task_id": "ITC-20240101-001",
      "test_env_ip": "10.0.0.10",
      "executed_at": "2024-01-01T14:30:00Z",
      "itc_script_id": "SCRIPT-001",
      "itc_feature_name": "auth_module",
      "itc_log_file": "http://logs.example.com/script_001.log",
      "itc_executor": "executor-01",
      "itc_executor_ip": "10.0.0.20",
      "has_log": true
    }
  ]
}
```

**错误处理**:
- 404: 当脚本ID不存在时返回404错误
- 500: 数据库查询异常时返回服务器错误

**使用示例**:

前端JavaScript调用:
```javascript
function viewScriptDetail(scriptId) {
  fetch(`/api/scripts/${scriptId}`)
    .then(res => res.json())
    .then(data => {
      // 显示脚本详情模态框
      showScriptDetailModal(data);
    })
    .catch(err => {
      console.error('加载脚本详情失败:', err);
      alert('加载脚本详情失败');
    });
}
```

**章节来源**
- [backend/app.py:328-385](file://backend/app.py#L328-L385)

### 执行日志接口

#### 接口规范

**HTTP方法**: GET  
**URL模式**: `/api/scripts/{id}/executions/{execution_id}/log`  
**路径参数**:

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| id | integer | 是 | 脚本ID |
| execution_id | integer | 是 | 执行记录ID |

**响应格式**:

对于TCL脚本（结构化日志）:
```json
{
  "success": true,
  "log_entries": [
    {
      "time": "14:30:01",
      "origin": "AUTH",
      "level": "error",
      "content": "用户认证失败: 用户名不存在",
      "content_type": "text"
    }
  ],
  "log_type": "tcl_structured",
  "log_file": "http://logs.example.com/script_001.log",
  "script_type": "tcl",
  "execution_info": {
    "script_name": "test_login.tcl",
    "status": "fail",
    "executed_at": "2024-01-01T14:30:00Z",
    "execution_time": 15.5,
    "executor": "executor-01",
    "executor_ip": "10.0.0.20"
  }
}
```

对于Python脚本（普通日志）:
```json
{
  "success": true,
  "log_content": "2024-01-01 14:30:01 - ERROR - 用户认证失败\n2024-01-01 14:30:02 - INFO - 重试机制启动",
  "log_type": "text",
  "log_file": "http://logs.example.com/script_001.log",
  "script_type": "python",
  "execution_info": {
    "script_name": "test_login.py",
    "status": "fail",
    "executed_at": "2024-01-01T14:30:00Z",
    "execution_time": 15.5,
    "executor": "executor-01",
    "executor_ip": "10.0.0.20"
  }
}
```

**错误处理**:
- 404: 当执行记录不存在时返回404错误
- 400: 当缺少日志查询所需信息时返回400错误
- 500: 日志获取失败时返回服务器错误

**使用示例**:

前端JavaScript调用:
```javascript
function viewExecutionLog(scriptId, executionId) {
  fetch(`/api/scripts/${scriptId}/executions/${executionId}/log`)
    .then(res => res.json())
    .then(data => {
      if (data.success) {
        // 显示日志内容
        displayLogContent(data);
      } else {
        // 显示错误信息
        showError(data.error);
      }
    });
}
```

**章节来源**
- [backend/app.py:387-661](file://backend/app.py#L387-L661)

## 依赖分析

系统的主要依赖关系如下：

```mermaid
graph TD
subgraph "外部依赖"
D1[Flask]
D2[SQLAlchemy]
D3[PyMySQL]
D4[requests]
D5[flask-cors]
end
subgraph "内部模块"
M1[app.py]
M2[models.py]
M3[config.py]
M4[task_management_api.py]
end
D1 --> M1
D2 --> M2
D3 --> M3
D4 --> M1
D5 --> M1
M1 --> M2
M1 --> M3
M4 --> M2
M4 --> M1
```

**图表来源**
- [backend/app.py:1-10](file://backend/app.py#L1-L10)
- [backend/models.py:1-4](file://backend/models.py#L1-L4)

**章节来源**
- [backend/app.py:1-27](file://backend/app.py#L1-L27)
- [backend/config.py:1-22](file://backend/config.py#L1-L22)

## 性能考虑

### 数据库优化策略

1. **批量查询优化**: 使用`joinedload`进行关联查询，减少N+1查询问题
2. **分页查询**: 对大量数据使用分页机制，避免一次性加载过多数据
3. **索引优化**: 为常用查询字段建立适当的数据库索引

### 缓存策略

1. **前端缓存**: 前端JavaScript对API响应进行缓存，减少重复请求
2. **会话管理**: Flask应用使用连接池管理数据库连接

### 并发处理

1. **异步任务**: AI分析和重跑任务使用后台线程处理
2. **超时控制**: 所有外部API调用设置合理的超时时间

### 性能特点

- **响应时间**: 一般情况下小于2秒
- **并发能力**: 支持多用户同时访问
- **扩展性**: 可根据需求调整数据库连接池大小

## 故障排除指南

### 常见问题及解决方案

**数据库连接问题**:
- 检查数据库连接字符串配置
- 验证MySQL服务状态
- 确认防火墙设置允许连接

**API响应异常**:
- 检查请求参数格式
- 验证URL路径正确性
- 查看服务器日志获取详细错误信息

**前端页面加载失败**:
- 确认静态文件路径正确
- 检查CORS配置
- 验证JavaScript文件完整性

**章节来源**
- [backend/config.py:3-22](file://backend/config.py#L3-L22)
- [backend/app.py:1-27](file://backend/app.py#L1-L27)

## 结论

本看板API接口系统提供了完整的测试脚本监控和分析功能，具有以下特点：

1. **接口设计**: 采用RESTful风格，参数清晰，响应格式统一
2. **性能优化**: 使用分页查询、批量加载等技术提升性能
3. **错误处理**: 完善的错误处理机制，提供友好的错误信息
4. **扩展性**: 模块化设计，易于功能扩展和维护

系统能够有效支撑测试团队的日常监控工作，提供及时准确的测试执行状态和故障分析信息。