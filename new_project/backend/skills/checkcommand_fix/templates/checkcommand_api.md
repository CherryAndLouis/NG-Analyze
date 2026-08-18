# CheckCommand API 参考模板

> 来源: pyPilot 用户指导手册 / 命令行回显检查

---

## 1. 基础用法

```python
gl.DUT.CheckCommand('检查描述',
    cmd='display interface Ethernet0/1',
    expect=['期望字符串1', '期望字符串2'],
    relationship='and',
    stop_max_attempt=3,
    wait_fixed=2)
```

### 基本检查示例

**输入回显**:
```
<Sysname>display interface Ethernet0/1
Ethernet0/1 current state: UP
Line protocol current state: UP
Description: Ethernet0/1 Interface
The Maximum Transmit Unit is 1500
Internet Address is 11.91.255.79/24 Primary
```

**代码**:
```python
gl.DUT.CheckCommand('检查端口信息，预期链路状态UP，IP地址正确',
    cmd=f'display interface Ethernet0/1',
    expect=['Line protocol current state: UP', 'Internet Address is 11.91.255.79/24'],
    is_strict=False,
    relationship='and',
    stop_max_attempt=3, wait_fixed=2)
```

---

## 2. 参数说明

| 参数 | 类型 | 必选 | 默认 | 说明 |
|------|------|------|------|------|
| desc | str | 是 | - | 检查描述 |
| cmd | str | 是 | - | 下发命令行 |
| expect | list/tuple/str | 否 | - | 期望存在的字符串 |
| not_expect | list/tuple/str | 否 | - | 期望不存在的字符串 |
| expect_count | int/range | 否 | 1 | 出现次数 |
| table_header | list | 否 | - | 补充表头列名 |
| is_strict | bool | 否 | False | 区分大小写 |
| relationship | str | 否 | 'and' | and/or 关系 |
| ignore_cmd_error | bool | 否 | False | 忽略命令失败 |
| force_attempt | bool | 否 | False | 强制重试表格检查 |
| starts | str | 否 | - | 检查范围开始 |
| ends | str | 否 | - | 检查范围结束 |
| timeout | int | 否 | 15 | 超时(秒) |
| stop_max_attempt | int | 否 | 1 | 最大检查次数 |
| wait_fixed | int | 否 | 0 | 检查间隔(秒) |
| failed_assist | list/str | 否 | - | 失败辅助信息 |

---

## 3. 检查方式

### 3.1 连续字符串检查

**说明**: 期望字符串连续出现（忽略空格数差异）

```python
# 期望 'Line protocol current state: UP'
expect=['Line protocol current state: UP']
```

**等价写法**:
```python
expect=['Line    protocol current state          :          UP']
expect=['Line protocol current state:UP']
```

**不完整单词需要占位符 `%%%%`**:
```python
# 'Pri' 是 'Primary' 的部分内容
expect=['Internet Address is 11.91.255.79/24 Pri%%%%']
```

---

### 3.2 按行不连续字符串检查

**说明**: 同一行，不连续出现，书写为元组

```python
expect=[('Mode: Explicit', 'Request state: Succeeded')]
```

**不完整单词**:
```python
expect=[('Mode: Explicit', 'Request state: Succ%%%%')]
```

**表格列之间需要占位符防止误匹配**:
```python
# 错误写法：可能匹配到 Cost 列的 0
expect=[('0.0.0.0/32', '0')]

# 正确写法：添加占位符
expect=[('0.0.0.0/32', '%%%%', '0')]
```

---

### 3.3 表格检查

**说明**: 使用 `_table(列1, 列2, ..., 值1, 值2, ...)`

```python
# 前2个为列名，后2个为值
expect=['_table(Destination/Mask, NextHop, 0.0.0.0/32, 127.0.0.1)']
```

**多列检查**:
```python
expect=['_table(Destination/Mask, Cost, NextHop, Interface, 0.0.0.0/32, 0, 127.0.0.1, InLoop0)']
```

**等价值检查（& 忽略顺序）**:
```python
expect=['_table(Destination/Mask, NextHop, Interface, 1.1.1.0/24, 192.168.47.4&192.168.47.4, GE1/0/2&GE1/0/1)']
```

**或关系（|）**:
```python
expect=['_table(Destination/Mask, Cost, 0.0.0.0/32, 0|60)']
```

**列名右对齐需要占位符 `%`**:
```python
# AS 列右对齐，内容长度>列名长度
expect=['_table(Peer, %AS, State, 112.1.1.1, 100, Established)']
```

**无法确定唯一表格时使用 table_header**:
```python
expect=['_table(Interface, Link, GE1/0/3, UP)'],
table_header=['Interface', 'PVID']
```

**规则**:
- `_table()` 参数个数必须为 **偶数且 >= 4**
- `|` 或关系，`&` 与关系（忽略顺序）
- 表头按实际显示顺序指定

---

### 3.4 分组检查

**说明**: 使用 `_group(起始, 期望, flag=xxx)`

**空行分隔（默认）**:
```python
# 期望 Service instance: 20 中包含 AIS level: 3 和 AIS period: 60s
expect=['_group(Service instance: 20, AIS level: 3, AIS period: 60s)']
```

**缩进分隔**:
```python
expect=['_group(Input:, sum 271, flag=indent)']
```

**同时检查多个分组**:
```python
expect=['_group(Input:, sum 271, bad format 0, flag=indent)',
        '_group(Output:, dropped 0, no route  6, flag=indent)']
```

---

### 3.5 JSON 检查

**说明**: 使用 `_json(键=值)`

```python
# 检查指定节点
expect=['_json($.DEVICE_METADATA.localhost.hostname=TCS81-LA-H3C)']

# 检查多个节点
expect=['_json($.PORT.Eth25GE1.admin_status=up, $.PORT.Eth25GE2.admin_status=up)']

# 检查所有匹配节点
expect=['_json($..admin_status=[up, up, up])']
```

**格式**:
- `$.` 开头：绝对路径
- `$..` 开头：返回所有匹配节点

---

### 3.6 正则表达式检查

```python
import re
pattern = re.compile(r'Area: 0.0.0.0(?!Area:).*LS ID\s+: 192.168.0.2', re.S)
expect=[pattern]
```

---

### 3.7 范围检查

**说明**: 使用 `_range(最小, 最大)`，括号内只能是整数

```python
expect=['_group(Input:, sum _range(270,280), flag=indent)']
```

---

## 4. 高级用法

### 4.1 期望不存在检查

```python
not_expect=['current state: Down']
```

### 4.2 同时检查多个期望

```python
expect=['Line protocol current state: UP',
        ('packets', 'bytes', 'buffers'),
        '_group(Input:, _range(0,3) broadcasts, flag=indent)'],
not_expect=['current state: Down'],
relationship='and'
```

### 4.3 或关系

```python
relationship='or',
expect=['Line protocol current state: UP', 'The Maximum Transmit Unit is 1500']
```

### 4.4 缩减检查范围

```python
starts='Input:',
ends='Output:',
expect=['_range(125,128) packets']
```

### 4.5 命中次数检查

```python
expect=['current state: UP'],
expect_count=2  # 出现2次

# 或范围
expect=['current state: UP'],
expect_count=range(1, 3)  # 1-2次
```

### 4.6 设置超时时间

```python
timeout=200  # 回显信息多时增加超时
```

### 4.7 失败重试机制

```python
stop_max_attempt=3,  # 最多检查3次
wait_fixed=2         # 每次间隔2秒
```

### 4.8 忽略命令下发失败

```python
ignore_cmd_error=True  # 命令失败也继续检查
```

### 4.9 表格强制重试

```python
force_attempt=True  # 表头找不到也强制重试
```

### 4.10 检查多条命令

```python
is_full=True,
cmd='display current-configuration interface g1/0/1\ndisplay current-configuration interface g1/0/2',
expect=['shutdown']
```

### 4.11 失败辅助信息

```python
failed_assist=['display interface GE1/0/3', 'display ospf 1 lsbd brief']
```

---

## 5. 检查规则

1. **边界设置**: 避免包含关系，如预期 `Status:UP` 实际可能是 `AdminStatus:UP`
2. **空格处理**: 多个空格视为一个，`:`,`=` 前后空格忽略
3. **大小写**: 默认忽略大小写（正则除外），使用 `is_strict=True` 区分
4. **命令失败**: 默认检查失败，使用 `ignore_cmd_error=True` 忽略

---

## 6. 常见错误

| 错误 | 原因 | 解决 |
|------|------|------|
| `_table()` 参数个数错误 | 不是偶数或<4 | 确保偶数且>=4 |
| 找不到表头 | 多个表格列名相同 | 使用 table_header |
| 列名右对齐 | 内容长度>列名长度 | 使用 `%` 占位符 |
| 不完整单词匹配失败 | 缺少占位符 `%%%%` | 添加 `%%%%` |
| 表格列误匹配 | 列之间没有占位符 | 添加 `%%%%` |
| 期望值不存在 | 设备配置或命令错误 | 确认设备输出 |
| 大小写问题 | is_strict 设置 | 使用 is_strict=True 或修正大小写 |
| 命中次数不匹配 | expect_count 错误 | 修正为实际次数或范围 |
