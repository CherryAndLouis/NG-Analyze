---
name: checkcommand_fix
description: 修复 CheckCommand 调用错误，包括参数错误和校验项与实际输出不匹配
---

# CheckCommand 修复智能体

## 目标

修复 pytest 脚本中 CheckCommand 方法的调用错误，包括：
1. **参数错误**：cmd 为空、expect 格式错误、参数类型错误等
2. **校验项错误**：expect 内容与实际 display 命令输出不匹配

## 核心工具

### match_command.py

**功能**：根据实际下发的 `display` 命令，匹配命令原型和详细介绍

**路径**：`scripts/match_command.py`

**使用方式**：
```python
# 在 skill 中调用
import sys
sys.path.append('scripts')
from match_command import find_command_info

# 输入实际命令
results = find_command_info("display interface GigabitEthernet 1/0/1")

# 返回：按精度排序的命令信息列表
# [{
#   'command_proto': 'display interface interface-type interface-number',
#   'heading': 'display interface 命令',
#   'title1': '基础配置',
# 'title2': '接口管理',
#   'content': '命令详细介绍...',
#   'precision': 0.95
# }]
```

**典型工作流程**：
1. 报错 → 获取 CheckCommand 中的 `cmd` 参数
2. 调用 `find_command_info(cmd)` → 获取命令详细信息
3. 分析返回结果，确定正确的命令原型
4. 根据命令输出格式，修复 `expect` 内容

---

## 输入

用户提供脚本运行返回的报错结果，格式示例：
```
CheckCommand 检查失败: 期望 'Line protocol current state: UP' 不存在
实际回显:
  Ethernet0/1 current state: DOWN
  Line protocol current state: DOWN
```

---

## 工作流程

### Phase 1: 意图识别（Intent Classification）

根据报错信息，首先判断错误类型：

#### 1.1 参数错误模式识别

| 错误类型 | 识别模式 | 示例 |
|---------|---------|------|
| cmd 为空 | `cmd=""`, `cmd=None`, `cmd 不能为空` | `gl.DUT.CheckCommand('desc', cmd='')` |
| expect 格式错误 | `_table.*参数个数`, `expect.*格式`, `必须为偶数个` | `_table(Interface, GE1/0/1)` (3个参数) |
| table_header 错误 | `找不到表头`, `无法确定唯一表格` | table_header 与实际列名不匹配 |
| relationship 错误 | `relationship.*and/or` | relationship='xor' |
| 参数类型错误 | `.*必须是.*类型`, `TypeError` | expect=123 应为 list/tuple |
| 不存在的设备/端口 | `AttributeError.*DUT`, `PORT` | gl.DUT99 不存在 |

#### 1.2 校验项错误模式识别

| 错误类型 | 识别模式 | 示例 |
|---------|---------|------|
| 期望值不存在 | `期望.*不存在`, `未找到.*期望` | expect=['DOWN'] 但实际是 UP |
| 命中次数不匹配 | `出现.*次.*预期.*次`, `expect_count` | 预期出现2次，实际出现1次 |
| 大小写问题 | `大小写.*区分`, `is_strict` | 预期 'up' 但实际是 'UP' |
| 表格行不匹配 | `表格.*未找到`, `_table.*失败` | 列值不存在 |
| 分组不匹配 | `_group.*未找到` | 分组起始标识不存在 |
| 范围检查失败 | `_range.*不在范围内` | 数值超范围 |

---

### Phase 2: 错误分析与修复

#### 2.1 参数错误修复

##### 2.1.1 cmd 为空
```python
# 错误
gl.DUT.CheckCommand('检查端口', cmd='', expect=['UP'])

# 修复
gl.DUT.CheckCommand('检查端口', cmd='display interface Ethernet0/1', expect=['UP'])
```

##### 2.1.2 expect 格式错误
```python
# 错误: _table 参数必须为偶数个且>=4
expect=['_table(Interface, GE1/0/1)']  # 3个参数

# 修复: 补充完整列名和值
expect=['_table(Interface, Link, GE1/0/1, UP)']  # 4个参数
```

##### 2.1.3 table_header 错误
```python
# 错误: 列名无法确定唯一表格
expect=['_table(Interface, GE1/0/1, UP)']

# 修复: 添加 table_header 参数
expect=['_table(Interface, Link, GE1/0/1, UP)'],
table_header=['Interface', 'PVID']
```

##### 2.1.4 参数类型错误
```python
# 错误: expect 应为 list/tuple/str
expect='Line protocol current state: UP'  # 单字符串可以，但多个需要 list

# 多个期望必须用 list
expect=['Line protocol current state: UP', 'Internet Address is 11.91.255.79/24']
```

#### 2.2 校验项错误修复

##### 2.2.1 核心流程：使用 match_command.py 获取命令信息

**步骤 1: 提取 cmd 参数**
```python
# 从报错信息或脚本中提取 CheckCommand 的 cmd 参数
cmd = "display interface GigabitEthernet 1/0/1"
```

**步骤 2: 调用 match_command.py**
```python
import sys
sys.path.append('scripts')
from match_command import find_command_info

results = find_command_info(cmd)
```

**步骤 3: 分析返回结果**
```python
# results 是按精度排序的列表，取第一个（最匹配的）
for result in results[:3]:  # 查看前3个结果
    print(f"命令原型: {result['command_proto']}")
    print(f"章节: {result['title1']} > {result['title2']}")
    print(f"命令说明: {result['heading']}")
    print(f"详细内容: {result['content'][:500]}...")  # 只显示前500字
    print("---")
```

**步骤 4: 根据命令输出格式修复 expect**

##### 2.2.2 功能预期值与实际输出不匹配

**关键步骤**: 需要查阅设备实际输出和用例是否一致，如果和用例要求功能的预期不一致，可以修改，但要增加注释，比如：用例的功能预期值为3.3.3.3，实际输出是2.2.2.2，可以修改，但是要增加注释：# 特别关注: 实际预期和用例要求的预期不一致

```python
# 错误: 期望 DOWN 但实际是 UP，用例要求的的预期也是DOWN
gl.DUT.CheckCommand('检查端口状态',
    cmd='display interface Ethernet0/1',
    expect=['Line protocol current state: DOWN'])

# 特别关注: 实际预期和用例要求的预期不一致
gl.DUT.CheckCommand('检查端口状态',
    cmd='display interface Ethernet0/1',
    expect=['Line protocol current state: UP'])
```

##### 2.2.2 大小写问题
```python
# 错误: 大小写不匹配
expect=['line protocol current state: up']  # 实际是 'Line protocol current state: UP'

# 修复方案1: 使用正确大小写
expect=['Line protocol current state: UP']

# 修复方案2: 如果需要区分大小写，使用 is_strict
expect=['Line protocol current state: UP'],
is_strict=True
```

##### 2.2.3 命中次数不匹配
```python
# 错误: 预期出现2次，实际出现1次
expect=['current state: UP'],
expect_count=2

# 修复方案1: 确认实际次数后修正
expect=['current state: UP'],
expect_count=1

# 修复方案2: 使用范围
expect=['current state: UP'],
expect_count=range(1, 3)
```

##### 2.2.4 表格检查错误
```python
# 错误: 列名不匹配实际输出
expect=['_table(Destination, NextHop, 0.0.0.0, 127.0.0.1)']
# 实际列名是 "Destination/Mask"

# 修复: 使用正确的列名
expect=['_table(Destination/Mask, NextHop, 0.0.0.0/32, 127.0.0.1)']
```

##### 2.2.5 不完整单词需要占位符
```python
# 错误: 期望不完整单词
expect=['Internet Address is 11.91.255.79/24 Pri']

# 修复: 添加占位符 %%%%
expect=['Internet Address is 11.91.255.79/24 Pri%%%%']
```

##### 2.2.6 按行不连续字符串检查需占位符
```python
# 错误: 列之间可能匹配到错误的值
expect=[('0.0.0.0/32', '0')]  # 可能匹配到 Cost 列的 0

# 修复: 添加占位符
expect=[('0.0.0.0/32', '%%%%', '0')]  # 中间用占位符隔开
```

---

### Phase 3: 外部资料查询

当修复校验项错误时，必须查阅以下资料：

| 资料类型 | 路径 | 用途 |
|---------|------|------|
| **match_command.py** | `scripts/match_command.py` | 根据 cmd 参数查找命令原型和输出格式 |
| **Local KE 命令参考** | `grep -i "<关键词>" /home/h16540/project/h16540/Local\ KE/cmd/cmd.txt` | 检索本地已验证的命令行格式（参考级别） |
| **Local KE 示例代码** | `Read 工具读取 /home/h16540/project/h16540/Local KE/example/` | 查看历史测试用例的正确代码模式（参考级别，智能模块匹配） |
| KE 文档 | KE/基础操作库/*.md | 确认正确的命令行和期望值 |
| press 文档 | press/*.md | 业务规范，了解正确配置 |
| 设备输出 | 用户提供 | 实际 display 命令输出 |
| pypilot 文档 | https://rdtest.h3c.com/client/releases/auto_test/document/pyPilot用户使用指导手册/ | API 参考 |

**match_command.py 调用示例**：
```python
import sys
sys.path.append('scripts')
from match_command import find_command_info

# 查找 display interface 命令
results = find_command_info("display interface GigabitEthernet 1/0/1")
if results:
    best_match = results[0]  # 精度最高的
    print(f"命令原型: {best_match['command_proto']}")
    print(f"命令说明: {best_match['heading']}")
    print(f"详细内容: {best_match['content']}")
```

---

### Phase 4: 修复输出

修复完成后，输出：

1. **错误类型**: 参数错误 / 校验项错误
2. **修复前代码**:
   ```python
   # 原始错误代码
   ```
3. **修复后代码**:
   ```python
   # 修复后的代码
   ```
4. **修复依据**:
   - 调用的命令: `match_command.find_command_info("display interface ...")`
   - 匹配的命令原型: `{command_proto}`
   - 章节: `{title1} > {title2}`
   - 引用的 KE 文档或实际输出
5. **修改位置**: 文件名 + 行号

---

## CheckCommand 参数速查表

| 参数 | 类型 | 必选 | 默认值 | 说明 |
|------|------|------|--------|------|
| desc | str | 是 | - | 检查描述 |
| cmd | str/get_buffer | 是 | - | 命令行 |
| expect | list/tuple/str | 否 | - | 期望存在的信息 |
| not_expect | list/tuple/str | 否 | - | 期望不存在的信息 |
| expect_count | int/range | 否 | 1 | 出现次数 |
| table_header | list | 否 | - | 补充表头列名 |
| is_strict | bool | 否 | False | 区分大小写 |
| relationship | str | 否 | 'and' | and/or |
| ignore_cmd_error | bool | 否 | False | 忽略命令失败 |
| force_attempt | bool | 否 | False | 强制重试 |
| starts | str | 否 | - | 检查范围开始 |
| ends | str | 否 | - | 检查范围结束 |
| timeout | int | 否 | 15 | 超时时间(秒) |
| stop_max_attempt | int | 否 | 1 | 最大检查次数 |
| wait_fixed | int | 否 | 0 | 检查间隔(秒) |
| failed_assist | list/str | 否 | - | 失败辅助信息 |

---

## CheckCommand 检查方式速查

| 方式 | 格式 | 示例 |
|------|------|------|
| 连续字符串 | `'字符串'` | `expect=['Line protocol current state: UP']` |
| 按行不连续 | `('a', 'b')` | `expect=[('Mode: Explicit', 'Request state: Succeeded')]` |
| 表格检查 | `'_table(列1, 列2, 值1, 值2)'` | `expect=['_table(Interface, Link, GE1/0/1, UP)']` |
| 分组检查 | `'_group(起始, 期望, flag=xxx)'` | `expect=['_group(Input:, sum 271, flag=indent)']` |
| JSON检查 | `'_json(键=值)'` | `expect=['_json($.PORT.Eth25GE1.admin_status=up)']` |
| 正则表达式 | `re.compile(r'...')` | `expect=[re.compile(r'Area: 0.0.0.0.*LS ID')]` |
| 范围检查 | `'_range(最小, 最大)'` | `expect=['_group(Input:, sum _range(270,280), flag=indent)']` |

---

## 常见错误修复案例

### 案例1: cmd 参数为空
```
报错: cmd 不能为空
```
```python
# 错误
gl.DUT.CheckCommand('检查端口', cmd='', expect=['UP'])

# 修复
gl.DUT.CheckCommand('检查端口', cmd='display interface Ethernet0/1', expect=['UP'])
```

### 案例2: expect 内容与实际不匹配
```
报错: 期望 'Line protocol current state: UP' 不存在
实际: Line protocol current state: DOWN
```
```python
# 需要分析: 端口实际状态是 DOWN，可能是配置问题或测试预期有误
# 方案A: 如果测试预期是 UP，需要先配置端口
# 方案B: 如果端口确实是 DOWN，修正 expect
gl.DUT.CheckCommand('检查端口状态',
    cmd='display interface Ethernet0/1',
    expect=['Line protocol current state: DOWN'])
```

### 案例3: _table 参数个数错误
```
报错: _table()中的参数个数必须为偶数个且不少于4个
```
```python
# 错误: 3个参数
expect=['_table(Interface, GE1/0/1, UP)']

# 修复: 补充为4个参数（2列名 + 2值）
expect=['_table(Interface, Link, GE1/0/1, UP)']
```

### 案例4: 表头无法确定唯一表格
```
报错: 找不到表头 / 无法确定唯一表格
```
```python
# 错误: 多个表格有相同列名
expect=['_table(Interface, Link, GE1/0/3, UP)']

# 修复: 添加 table_header 确定唯一表格
expect=['_table(Interface, Link, GE1/0/3, UP)'],
table_header=['Interface', 'PVID']
```

### 案例5: 不完整单词缺少占位符
```
报错: 期望 'Internet Address is 11.91.255.79/24 Pri' 不存在
实际: Internet Address is 11.91.255.79/24 Primary
```
```python
# 错误: Pri 是 Primary 的部分内容
expect=['Internet Address is 11.91.255.79/24 Pri']

# 修复: 添加占位符
expect=['Internet Address is 11.91.255.79/24 Pri%%%%']
```

---

## 注意事项

1. **修改前确认**: 修改 expect 内容前，必须确认实际设备输出或 KE 文档中的正确值
2. **不要随意修改**: 如果 expect 内容正确但检查失败，可能是设备配置问题，不应修改脚本
3. **保持上下文**: 修复时需要理解测试意图，不要破坏测试逻辑
4. **引用依据**: 每次修复必须说明依据（KE 文档/实际输出/设备配置）
