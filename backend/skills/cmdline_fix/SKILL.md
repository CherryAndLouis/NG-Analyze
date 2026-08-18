---
name: cmdline_fix
description: 修复 H3C 设备命令行下发错误，包括视图错误和参数错误
---

# 命令行下发修复智能体

## 目标

修复 pytest 脚本中命令行下发错误，包括：
1. **视图错误**：在错误的视图下执行命令，导致命令无法识别
2. **参数错误**：命令参数错误，导致命令执行失败

## 核心工具

### match_command.py

**功能**：根据错误命令，查找命令原型和详细介绍

**路径**：`scripts/match_command.py`

**返回内容**：
```python
results = find_command_info("vlan 2")
# 返回字段：
# - command_proto: 命令原型（如 'vlan { vlan-id }'）
# - heading: 命令标题（如 'vlan 命令'）
# - title1, title2: 章节信息
# - content: 命令详细内容（包含视图、参数、用法说明）
# - md_content: MD 格式的命令说明
```

**典型工作流程**：
1. 报错 → 提取错误命令
2. 调用 `find_command_info(command)` → 获取命令详细信息
3. 从 `content` 中提取视图要求、参数格式
4. 对比错误命令和正确格式，进行修复

---

## 输入

用户提供脚本运行返回的报错结果，格式示例：

### 示例1：视图错误
```
<H3C>vlan 2
     ^
 % Unrecognized command found at '^' position.
```

### 示例2：参数错误
```
[H3C]vlan 2 systemview
            ^
 % Wrong parameter found at '^' position.
```

---

## 工作流程

### Phase 1: 提取错误命令

从报错信息中提取：
1. **错误命令**：报错的命令行内容
2. **当前视图**：根据提示符判断（`<H3C>` 用户视图 / `[H3C]` 系统视图）
3. **错误位置**：`^` 标记的错误位置
4. **错误类型**：根据错误信息判断

#### 错误类型识别

| 错误类型 | 识别模式 | 含义 |
|---------|---------|------|
| **视图错误** | `% Unrecognized command` | 命令无法识别，可能是视图错误 |
| **参数错误** | `% Wrong parameter` | 参数错误 |
| **命令不存在** | `% Unknown command` | 命令不存在 |
| **参数缺失** | `% Incomplete command` | 命令不完整，缺少必要参数 |
| **语法错误** | `% Syntax error` | 语法错误 |
| **参数多余** | `% Too many parameters found at '^' position.` | 参数多余 |

---

### Phase 2: 调用 match_command.py 获取命令信息

**重要原则：先用完整报错命令搜索，不要过早拆分**

**步骤**：

```python
import sys
sys.path.append('scripts')
from match_command import find_command_info

# 1. 直接用完整的报错命令搜索（优先）
error_cmd = "port gigabitethernet 1 to gigabitethernet 2"  # 完整的报错命令
results = find_command_info(error_cmd)

# 2. 如果完整命令能找到结果，直接使用
if results:
    best_match = results[0]
    command_proto = best_match['command_proto']  # 如: 'port interface-type interface-number1 [ to interface-type interface-number2 ]'
    content = best_match['content']
    heading = best_match['heading']
    print(f"命令原型: {command_proto}")
    print(f"命令说明: {heading}")
else:
    # 3. 只有在完整命令搜不到时，才尝试提取基本命令部分
    base_cmd = "port"  # 提取命令关键字
    results = find_command_info(base_cmd)
```

**注意事项**：
- **不要过早拆分命令**：像 `interface GigabitEthernet`、`bridge-aggregation` 等单独搜索可能找不到
- **完整命令优先**：`port gigabitethernet 1 to gigabitethernet 2` 作为整体搜索更容易匹配
- **match_command 支持带参数的命令**：它会用正则匹配，所以完整命令反而更容易命中

### Phase 2.4a: 检索本地命令参考

**在调用云端知识库之前，先检索本地命令参考库**

使用 `grep` 检索本地 `cmd/cmd.txt`，获取命令格式参考：

```bash
grep -i "<关键词>" /home/h16540/project/h16540/Local\ KE/cmd/cmd.txt | grep -v '^#'
```

**示例**：
```bash
# 搜索 OSPF 相关命令
grep -i "ospf" /home/h16540/project/h16540/Local\ KE/cmd/cmd.txt | grep -v '^#'
```

**用途**：
- 快速获取本地已验证的命令行格式
- 与 match_command.py 的结果相互验证
- 在 match_command 找不到匹配时作为补充参考

**注意**：
- 本地命令库为**参考级别**，不强制
- 命令行格式仍需以实际设备支持为准
- 本地命令库内容较少，如果无匹配需使用云端 KE

---

### Phase 2.5: 备用方案 - 知识库检索

**当 match_command.py 找不到合适命令时，使用知识库检索**

**工具**：`scripts/data_search_h3c_example.py`

**步骤**：

```python
import sys
sys.path.append('scripts')
from data_search_h3c_example import search_code

# 当 match_command 找不到结果时，检索 cmd_ke 知识库
keyword = "port gigabitethernet"  # 提取命令关键词
results = search_code(index_name="cmd_ke", keyword_query=keyword)

# results 返回格式：
# [
#   {
#     'title_2': '章节标题',
#     'cmd': '命令原型',
#     'content': '命令详细说明（包含视图、参数等）'
#   },
#   ...
# ]

if results:
    for result in results:
        print(f"章节: {result['title_2']}")
        print(f"命令: {result['cmd']}")
        print(f"说明: {result['content'][:200]}...")  # 内容可能很长
```

**可用的知识库索引**：

| 索引名称 | 内容 | 用途 |
|---------|------|------|
| `cmd_ke` | 网络设备命令行文档 | **命令修复首选** |
| `design_ke` | 用户历史测试经验 | 参考相似场景 |
| `example_ke` | 测试用例实现代码 | 查看实现方式 |

**完整流程**：

```python
# 1. 先用 match_command
results = find_command_info(error_cmd)

if not results:
    # 2. match_command 找不到，用知识库检索
    results = search_code(index_name="cmd_ke", keyword_query=error_cmd)
    
    if not results:
        # 3. 还找不到，尝试缩短关键词
        short_keyword = error_cmd.split()[0]  # 取第一个词
        results = search_code(index_name="cmd_ke", keyword_query=short_keyword)
```
---

### Phase 3: 分析命令信息

#### 3.1 从 content 中提取关键信息

match_command.py 返回的 `content` 字段通常包含：

```
【命令功能】
vlan 命令用来创建 VLAN 并进入 VLAN 视图。

【命令格式】
vlan { vlan-id1 [ to vlan-id2 ] | all }

【参数说明】
vlan-id1：创建的第一个 VLAN 的编号，取值范围为 1～4094。
vlan-id2：创建的最后一个 VLAN 的编号，取值范围为 1～4094。
all：创建所有 VLAN。

【命令视图】
系统视图

【使用指导】
...
```

**提取要点**：

| 信息类型 | 标识关键字 | 用途 |
|---------|-----------|------|
| **命令视图** | `【命令视图】` 或 `【视图】` | 确定命令需要在哪个视图下执行 |
| **参数说明** | `【参数说明】` 或 `【参数】` | 确定命令需要哪些参数 |
| **命令格式** | `【命令格式】` 或 `【格式】` | 确定命令的正确语法 |
| **使用指导** | `【使用指导】` | 了解命令的使用注意事项 |

#### 3.2 判断视图要求

从 `content` 中搜索视图相关信息：

```python
# 从 content 中提取视图
def extract_view_from_content(content):
    # 查找【命令视图】后的内容
    if '【命令视图】' in content:
        # 提取视图名称
        return "从 content 中提取的视图"
    return "未知视图"
```

#### 3.3 判断参数要求

从 `command_proto` 和 `content` 中提取参数格式：

```python
# command_proto 示例：
# 'vlan { vlan-id }'
# 'interface interface-type interface-number'
# 'ip address ip-address { mask | mask-length }'

# 参数格式说明：
# { }  : 必选参数
# [ ]  : 可选参数
# |    : 多选一
# { }* : 可重复参数
```

---

### Phase 4: 修复错误

#### 4.1 视图错误修复

**判断依据**：
1. 从 `content` 中提取命令所需视图（查找【命令视图】）
2. 对比报错时的当前视图
3. 如果不匹配，添加进入正确视图的命令

**修复模板**：

```python
# 分析
# - 错误命令: vlan 2
# - 当前视图: 用户视图 (<H3C>)
# - 所需视图: 系统视图 (从 content 中【命令视图】提取)

# 修复前
gl.DUT1.execute('''vlan 2
                   quit''')

# 修复后：添加 system-view 进入系统视图
gl.DUT1.execute('''system-view
                   vlan 2
                   quit''')
```

#### 4.2 参数错误修复

**判断依据**：
1. 从 `command_proto` 获取正确参数格式
2. 从 `content` 的【参数说明】获取参数详情
3. 对比错误命令和正确格式

**常见参数错误类型**：

| 错误类型 | 示例 | 修复方法 |
|---------|------|---------|
| 多余参数 | `vlan 2 systemview` | 删除多余参数 |
| 缺少参数 | `ip address 192.168.1.1` | 补充缺失参数 |
| 参数顺序错误 | `ospf router-id 1.1.1.1 1` | 调整参数顺序 |
| 参数格式错误 | `interface GE1/0/1` | 使用完整名称 |

#### 4.3 参数多余修复

**判断依据**：
1. 从 `command_proto` 获取正确参数格式
2. 从 `content` 的【参数说明】获取参数详情
3. 对比错误命令和正确格式

**常见参数错误类型**：

| 错误类型 | 示例 | 修复方法 |
|---------|------|---------|
| 多余参数 | `display segment-routing ipv6 te policy name 1 verbose` | 删除多余参数 |
---

### Phase 5: 修复输出

修复完成后，输出以下信息：

```markdown
## 修复报告

### 1. 错误信息
{原始报错信息}

### 2. 错误分析
- **错误类型**: 视图错误 / 参数错误
- **错误命令**: {command}
- **当前视图**: {视图名称}
- **所需视图**: {从 match_command content 提取}
- **命令原型**: {command_proto}

### 3. match_command 返回内容
- 命令: {heading}
- 章节: {title1} > {title2}
- 原型: {command_proto}
- 视图: {从 content 提取}
- 参数: {从 content 提取}

### 4. 修复方案
# 修复前
{原始错误代码}

# 修复后
{修复后代码}

### 5. 修改位置
- 文件: {脚本路径}
- 行号: {行号}
```

---

## 常见错误修复案例

### 案例1: 视图错误

**报错**:
```
<H3C>vlan 2
     ^
 % Unrecognized command found at '^' position.
```

**调用 match_command**:
```python
results = find_command_info("vlan 2")
# content 包含: "【命令视图】系统视图"
```

**修复**:
```python
# 修复前
gl.DUT1.execute('''vlan 2''')

# 修复后
gl.DUT1.execute('''system-view
                   vlan 2''')
```

### 案例2: 参数多余

**报错**:
```
[H3C]vlan 2 systemview
            ^
 % Wrong parameter found at '^' position.
```

**调用 match_command**:
```python
results = find_command_info("vlan 2")
# command_proto: 'vlan { vlan-id }'
# content: "vlan-id 为 VLAN 编号"
```

**修复**:
```python
# 修复前
gl.DUT1.execute('''system-view
                   vlan 2 systemview''')

# 修复后
gl.DUT1.execute('''system-view
                   vlan 2''')
```

### 案例3: 参数缺失

**报错**:
```
[H3C-GE1/0/1]ip address 192.168.1.1
                                ^
 % Incomplete command found at '^' position.
```

**调用 match_command**:
```python
results = find_command_info("ip address")
# command_proto: 'ip address ip-address { mask | mask-length }'
```

**修复**:
```python
# 修复前
gl.DUT1.execute('''ip address 192.168.1.1''')

# 修复后
gl.DUT1.execute('''ip address 192.168.1.1 24''')
```

### 案例4: 接口名称错误

**报错**:
```
[H3C]interface GE1/0/1
              ^
 % Wrong parameter found at '^' position.
```

**调用 match_command**:
```python
results = find_command_info("interface GigabitEthernet")
# content: "interface-type: 接口类型，如 GigabitEthernet"
```

**修复**:
```python
# 修复前
gl.DUT1.execute('''interface GE1/0/1''')

# 修复后
gl.DUT1.execute('''interface GigabitEthernet 1/0/1''')
```

### 案例5: 参数多余

**报错**:
```
[H3C]display segment-routing ipv6 te policy name test verbose
                                                      ^
 % Too many parameters found at '^' position.
```

**调用 match_command**:
```python
results = find_command_info("display segment-routing ipv6 te policy")
# command_proto: 'vlan { vlan-id }'
# content: "vlan-id 为 VLAN 编号"
```

**修复**:
```python
# 修复前
gl.DUT1.execute('''display segment-routing ipv6 te policy name test verbose''')

# 修复后
gl.DUT1.execute('''display segment-routing ipv6 te policy name test''')
```

---

## 接口名称对照表

H3C 设备**不支持接口名称简写**，必须使用完整名称：

| 完整名称 | 说明 |
|---------|------|
| `Ethernet` | 百兆以太网 |
| `GigabitEthernet` | 千兆以太网 |
| `Ten-GigabitEthernet` | 万兆以太网 |
| `FortyGigE` | 四万兆以太网 |
| `HundredGigE` | 十万兆以太网 |
| `LoopBack` | 环回接口 |
| `Vlan-interface` | VLAN 接口 |

---

## 注意事项

1. **优先调用 match_command**: 所有命令修复都必须先调用 match_command.py 获取命令信息
2. **完整命令优先搜索**: 不要过早拆分命令，先用完整的报错命令搜索，搜不到再拆分
3. **备用知识库检索**: match_command 找不到时，使用 data_search_h3c_example.py 检索 cmd_ke 知识库
4. **从 content 提取信息**: 命令的视图要求、参数说明都在 content 字段中
5. **对比 command_proto**: 用命令原型对比错误命令，找出差异
6. **保持上下文**: 修复时不要破坏脚本的整体逻辑
7. **验证修复**: 修复后可以用 match_command 再次验证命令格式