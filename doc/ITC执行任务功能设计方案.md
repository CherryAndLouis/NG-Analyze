# ITC执行任务功能设计方案

## 一、需求概述

在任务管理中心添加"ITC执行任务"功能，相比现有"触发重跑任务"功能，增加：
1. **更多过滤条件**：小组、脚本状态、执行状态等
2. **脚本预览和选择**：过滤后显示脚本列表，默认全选，可手动取消
3. **动态Rack选择**：从接口获取可用Rack列表，显示列表供选择
4. **自定义任务名称**：用户可自定义ITC任务名称
5. **结果展示**：与现有rerun_tasks页面展示方式一致，定时刷新

---

## 二、后端API设计

### 2.1 新增API端点

| API | 方法 | 功能 |
|-----|------|------|
| `/api/itc-task/get-versions` | GET | 获取数据库中可用的版本列表 |
| `/api/itc-task/filter-scripts` | POST | 根据过滤条件获取脚本列表 |
| `/api/itc-task/get-racks` | GET | 获取可用的Rack列表 |
| `/api/itc-task/create` | POST | 创建自定义ITC任务 |
| `/api/itc-task/task-scripts/<task_id>` | GET | 获取任务关联的脚本列表 |

### 2.2 `/api/itc-task/get-versions` 接口设计

**请求：** GET `/api/itc-task/get-versions`

**返回结果：**
```json
{
  "success": true,
  "versions": [
    {"version": "V9", "script_count": 17969},
    {"version": "VPP", "script_count": 1234},
    {"version": "CR", "script_count": 500}
  ]
}
```

### 2.3 `/api/itc-task/filter-scripts` 接口设计

**请求参数：**
```json
{
  "version": ["V9", "VPP", "CR"],     // 版本号（可选，支持多选，从数据库动态获取可用版本列表）
  "team_name": "ROUTE",               // 小组名称（可选，支持多选）
  "status": ["NG", "ERROR"],          // 脚本状态（可选，支持多选）
  "execution_status": "never_run",    // 执行状态（可选）
  "is_flaky": false,                  // 是否flaky（可选）
  "keyword": "bfd",                   // 关键词搜索（可选）
  "limit": 100                        // 返回数量限制（可选，默认1000）
}
```

**返回结果：**
```json
{
  "success": true,
  "total": 150,
  "scripts": [
    {
      "script_id": 123,
      "script_name": "test_bfd_1_1",
      "script_path": "ROUTE/BFD/test_bfd_1_1.py",
      "team_name": "ROUTE",
      "status": "NG",
      "last_run": "2026-05-10 10:00:00",
      "is_flaky": false
    }
  ]
}
```

### 2.4 `/api/itc-task/get-racks` 接口设计

**请求：** GET `/api/itc-task/get-racks`

**返回结果：**
```json
{
  "success": true,
  "racks": [
    {
      "id": 168,
      "rack_name": "CloudSimware_test15",
      "lab_name": "Comware_合肥_特性组件_CenSimware9",
      "server_ip": "10.144.42.164",
      "status": "available",
      "purpose": "给zhoutianyi用+V7同源",
      "manager": "wangwei"
    }
  ]
}
```

### 2.5 `/api/itc-task/create` 接口设计

**请求参数：**
```json
{
  "task_name": "自定义重跑_20260515",  // 任务名称
  "version": "V9",                     // 版本号（从选中的脚本中提取主要版本）
  "script_ids": [123, 456, 789],      // 选中的脚本ID列表
  "rack_ids": [168, 169],             // 选中的Rack ID列表
  "description": "测试BFD相关脚本"     // 任务描述（可选）
}
```

**返回结果：**
```json
{
  "success": true,
  "task_id": 12345,                   // 本地任务ID
  "itc_task_ids": ["253300", "253301"], // ITC任务ID列表
  "total_scripts": 50,
  "message": "已提交50个脚本到ITC执行"
}
```

---

## 三、数据库模型调整

### 3.1 RerunTask表新增字段

| 字段 | 类型 | 说明 |
|------|------|------|
| task_name | String(100) | 自定义任务名称 |
| description | Text | 任务描述 |
| rack_info | Text | 选中的Rack信息（JSON格式） |
| task_source | String(20) | 任务来源：'auto'/ 'manual'/'custom' |

### 3.2 数据库迁移脚本

```sql
ALTER TABLE rerun_tasks ADD COLUMN task_name VARCHAR(100);
ALTER TABLE rerun_tasks ADD COLUMN description TEXT;
ALTER TABLE rerun_tasks ADD COLUMN rack_info TEXT;
ALTER TABLE rerun_tasks ADD COLUMN task_source VARCHAR(20) DEFAULT 'auto';
```

---

## 四、前端页面设计

### 4.1 task_management.html 新增按钮

在快速操作区添加：
```html
<button class="btn" onclick="showITCTaskDialog()" style="background: #3F51B5;">
    <span style="margin-right: 5px;">🎯</span>ITC执行任务
</button>
```

### 4.2 ITC任务配置对话框结构

```
┌─────────────────────────────────────────────────────────────────┐
│                    ITC执行任务配置                                │
├─────────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │ 过滤条件                                                     │ │
│ │ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │ │
│ │ │ 小组: [全选]│ │ 状态: [NG] │ │ 执行状态:   │            │ │
│ │ └─────────────┘ └─────────────┘ └─────────────┘            │ │
│ │ ┌─────────────┐ ┌─────────────┐                            │ │
│ │ │ Flaky: [否] │ │ 关键词:     │                            │ │
│ │ └─────────────┘ └─────────────┘                            │ │
│ │ [查询脚本]                                                  │ │
│ └─────────────────────────────────────────────────────────────┘ │
│                                                                 │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │ 脚本列表 (共150个)                           [全选] [取消全选]│ │
│ │ ┌─────────────────────────────────────────────────────────┐ │ │
│ │ │ ☑ test_bfd_1_1.py (NG, ROUTE, 2026-05-10)               │ │ │
│ │ │ ☑ test_bfd_2_1.py (ERROR, ROUTE, 2026-05-09)            │ │ │
│ │ │ ☐ test_mcast_1_1.py (OK, MCAST, 2026-05-10)             │ │ │
│ │ │ ...                                                     │ │ │
│ │ └─────────────────────────────────────────────────────────┘ │ │
│ └─────────────────────────────────────────────────────────────┘ │
│                                                                 │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │ Rack选择 (共20个可用)                        [全选] [取消全选]│ │
│ │ ┌─────────────────────────────────────────────────────────┐ │ │
│ │ │ ☑ CloudSimware_test15 (available, 合肥)                 │ │ │
│ │ │ ☑ nm41163 (available, 合肥V9LAB)                        │ │ │
│ │ │ ☐ nm18650 (busy, 合肥V9LAB)                             │ │ │
│ │ │ ...                                                     │ │ │
│ │ └─────────────────────────────────────────────────────────┘ │ │
│ └─────────────────────────────────────────────────────────────┘ │
│                                                                 │
│ ┌─────────────────────────────────────────────────────────────┐ │
│ │ 任务名称: [ITC重跑_20260515_ROUTE_NG]                       │ │
│ └─────────────────────────────────────────────────────────────┘ │
│                                                                 │
│                         [取消] [提交任务]                        │
└─────────────────────────────────────────────────────────────────┘
```

### 4.3 过滤条件说明

| 过滤项 | 选项 | 说明 |
|-------|------|------|
| 小组 | 全选/ROUTE/MCAST/VXLAN等 | 多选下拉框 |
| 状态 | OK/NG/ERROR/NOT TEST/NOT SUPPORT | 多选下拉框 |
| 执行状态 | 从未执行/超过3天未执行/最近执行失败 | 单选下拉框 |
| Flaky | 是/否/全部 | 单选下拉框 |
| 关键词 | 文本输入 | 脚本名称模糊匹配 |
| 版本 | 动态获取（从数据库） | 多选（默认当前选中版本） |

---

## 五、ITC任务提交流程

### 5.1 任务提交逻辑

```
1. 前端收集参数：
   - 选中的script_ids列表
   - 选中的rack_ids列表
   - 任务名称

2. 后端处理：
   - 创建RerunTask记录（task_source='custom'）
   - 创建RerunTaskScript明细记录
   - 调用allNgRun.py的getScriptTaskId接口（传入动态rack配置）
   
3. ITC接口调用：
   - 构建config_json（动态rack配置）
   - 调用main函数提交任务
   
4. 结果处理：
   - 更新RerunTask状态为running
   - 存储itc_task_id
   - 定时查询任务结果
```

### 5.2 ITC接口调用详情

#### 5.2.1 任务创建接口 - Carbon Server

| 项目 | 值 |
|------|------|
| **服务地址** | `http://{ITC_Carbon_Server}:8250/carbon-server/driver/` |
| **服务ID** | `iTCTaskService` |
| **命令** | `createTask` |
| **请求方式** | POST (通过submit方法) |

**调用流程**：
1. 生成 `taskInfo.xml` 配置文件（包含脚本列表、Rack配置、DUT配置等）
2. 压缩为 `taskInfo.zip`
3. 将zip文件转为十六进制字符串
4. 通过 `CarbonHandle.submit()` 发送请求
5. 返回格式：`OK,1 {taskid}` 或 `OK,ServiceBusy`

**关键代码** (allNgRun.py 第279-303行)：
```python
def create_task(self):
    xml_path = "./taskInfo.xml"
    zip_file(xml_path)
    taskXmlInfo = "./taskInfo.zip"
    xmlInfo = get_file_hex_str(taskXmlInfo)
    res = self.submit(ITC_Carbon_Server, "iTCTaskService", "createTask", xmlInfo)
    # 返回 "OK,1 {taskid}" 格式
    if res.startswith("OK,1"):
        taskid = int(res.split(" ")[1])
        return taskid
```

#### 5.2.2 任务启动接口 - Kong API

| 项目 | 值 |
|------|------|
| **URL** | `http://rdtest.h3c.com/kong/RdTestiTCSchedulerService/api/schedule/task/start?taskId={taskId}` |
| **方法** | POST |
| **Header** | `x-Authenticated-Userid: {域账号}` |
| **Content-Type** | application/json |

**关键代码** (allNgRun.py 第169-199行)：
```python
def start_task(self, taskid, userid=None):
    url = f"http://rdtest.h3c.com/kong/RdTestiTCSchedulerService/api/schedule/task/start?taskId={taskid}"
    headers = {
        'Content-Type': 'application/json',
        'x-Authenticated-Userid': userid or "l18630"
    }
    response = requests.post(url, headers=headers)
```

#### 5.2.3 完整调用链路

```
┌───────────────────────────────────────────────────────────────────────┐
│                     创建ITC任务完整流程                                  │
├───────────────────────────────────────────────────────────────────────┤
│                                                                        │
│  ① 构建配置                                                            │
│     build_dynamic_config(rack_ids, version, task_name)                 │
│     → 生成rack_list、dut_list、script_list等                           │
│                                                                        │
│  ② 生成XML文件                                                         │
│     convert_info_to_xml(config, scriptDict)                            │
│     → 生成taskInfo.xml（包含任务配置信息）                              │
│                                                                        │
│  ③ 压缩文件                                                            │
│     zip_file("./taskInfo.xml")                                         │
│     → 生成taskInfo.zip                                                  │
│                                                                        │
│  ④ 调用Carbon Server创建任务                                           │
│     http://{server}:8250/carbon-server/driver/                         │
│     serviceId=iTCTaskService, cmd=createTask                           │
│     → 返回taskId                                                        │
│                                                                        │
│  ⑤ 等待任务就绪                                                        │
│     wait_until_task_is_ready(taskid)                                   │
│     → 轮询检查任务状态                                                  │
│                                                                        │
│  ⑥ 调用Kong API启动任务                                                │
│     http://rdtest.h3c.com/kong/.../task/start?taskId={id}             │
│     → 任务开始执行                                                      │
│                                                                        │
│  ⑦ 返回taskId给前端                                                    │
│                                                                        │
└───────────────────────────────────────────────────────────────────────┘
```

### 5.3 Rack配置动态构建

修改`allNgRun.py`或新增函数，支持动态rack配置：

```python
def build_dynamic_config(rack_ids, version, task_name):
    """
    根据选中的rack_ids动态构建config_json
    """
    config = {
        "rack_list": [],  # 动态填充
        "dut_list": [...],  # 保持原有配置
        "script_type": "ACT",
        "version": version,
        "product_info": "simware9",
        "email_list": "18630@h3c.com",
        "username": "l18630"
    }
    
    # 将rack_ids转换为rack_list格式
    for rack_id in rack_ids:
        rack_info = get_rack_info_by_id(rack_id)
        config["rack_list"].append({
            "lab": rack_info["lab_name"],
            "rack": [rack_info["rack_name"]]
        })
    
    return config
```

---

## 六、任务结果展示

### 6.1 展示方式

与现有`/rerun_tasks`页面一致：
- 任务列表展示
- 状态筛选
- 进度显示
- 定时刷新（每30秒）

### 6.2 定时查询机制

复用现有的`auto_rerun_service.py`中的监控机制：
- `monitor_running_tasks()` 定时查询运行中的任务结果
- 更新脚本执行状态
- 更新任务进度

---

## 七、实现步骤

### 7.1 后端实现

1. 新增`/api/itc-task/filter-scripts` API
2. 新增`/api/itc-task/get-racks` API  
3. 新增`/api/itc-task/create` API
4. 修改`allNgRun.py`支持动态rack配置
5. 数据库迁移脚本

### 7.2 前端实现

1. `task_management.html`添加按钮和对话框
2. `static/js/task_management.js`添加交互逻辑
3. 脚本列表选择组件
4. Rack列表选择组件

### 7.3 集成测试

1. 过滤脚本功能测试
2. Rack获取功能测试
3. 任务提交功能测试
4. 结果刷新功能测试

---

## 八、文件清单

### 8.1 需修改的文件

| 文件 | 修改内容 |
|------|---------|
| `backend/app.py` 或新建 `backend/itc_task_api.py` | 新增API端点 |
| `backend/allNgRun.py` | 支持动态rack配置 |
| `backend/models.py` | 新增字段定义 |
| `backend/auto_rerun_service.py` | 扩展支持自定义任务 |
| `templates/task_management.html` | 新增对话框 |
| `static/js/task_management.js` | 新增交互逻辑 |

### 8.2 需新建的文件

| 文件 | 内容 |
|------|------|
| `backend/migrate_add_itc_task_fields.py` | 数据库迁移脚本 |

---

## 九、风险和注意事项

1. **Rack接口稳定性**：需处理接口超时或返回异常的情况
2. **任务数量限制**：避免一次提交过多脚本，建议上限500个
3. **并发任务数**：与现有自动重跑任务共用并发限制
4. **任务命名规范**：建议用户遵循命名规范，便于识别

---

**请确认此方案是否符合需求，确认后我将开始实现。**