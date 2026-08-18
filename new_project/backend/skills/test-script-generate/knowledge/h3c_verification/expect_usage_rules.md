# expect参数使用规范

**基于pypilot框架文档（`/home/h16540/project/pypilot/6_.rst`）**

---

## 核心规则

**pypilot框架的expect参数支持**：
- 字符串（精确匹配，自动忽略空格差异、默认忽略大小写）
- `re.compile`对象（正则表达式，用于复杂场景）
- 元组（按行不连续字符串检查）
- 列表（混合多种检查方式）

**关键原则**：
1. **禁止在字符串中使用正则表达式语法**
2. **优先使用精确字符串匹配**
3. **复杂场景使用 `_table`、`_group`、`_range` 等方法**
4. **正则表达式必须使用 `re.compile()` 编译**

---

## ✅ 正确用法

### 1. 字符串匹配（推荐）

**适用场景**：大多数场景，精确匹配

```python
# ✅ 正确：精确字符串匹配
gl.DUT.CheckCommand('验证ISIS邻居状态为UP',
    cmd='display isis peer',
    expect=['State: Up'],
    not_expect=[],
    stop_max_attempt=15,
    wait_fixed=4)
```

**特点**：
- 自动忽略空格差异
- 默认忽略大小写
- 简单可靠

---

### 2. 表格检查（推荐用于表格数据）

**适用场景**：检查路由表、接口表等表格数据

```python
# ✅ 正确：使用_table检查
gl.DUT.CheckCommand('检查路由表信息',
    cmd='display ip routing-table',
    expect=['_table(Destination/Mask, NextHop, Interface, 0.0.0.0/32, 127.0.0.1, InLoop0)'],
    stop_max_attempt=3,
    wait_fixed=2)
```

**特点**：
- 使用列名和行内容定位
- 支持多值检查（等价路由）
- 支持 `|`（或）、`&`（与）关系

---

### 3. 分组检查（推荐用于多行数据）

**适用场景**：检查多行统计数据、配置信息

```python
# ✅ 正确：使用_group检查
gl.DUT.CheckCommand('检查cfd ais的信息',
    cmd='display cfd ais',
    expect=['_group(Service instance: 20, AIS level: 3, AIS period: 60s)'],
    stop_max_attempt=3,
    wait_fixed=2)
```

**特点**：
- 按空行或缩进分组
- 支持顺次出现的多行检查

---

### 4. 范围检查（推荐用于数字范围）

**适用场景**：检查统计数字在某个范围内

```python
# ✅ 正确：使用_range检查
gl.DUT.CheckCommand('检查ip statistics的信息',
    cmd='display ip statistics',
    expect=['_group(Input:, sum _range(270,280), flag=indent)'],
    stop_max_attempt=3,
    wait_fixed=2)
```

**特点**：
- 检查数字在指定范围
- 只支持整数，不支持小数

---

### 5. 正则表达式对象（谨慎使用）

**适用场景**：复杂的模式匹配，其他方法无法满足需求

```python
# ✅ 正确：使用re.compile对象（来自pypilot文档示例）
import re

pattern1 = re.compile(r'Area: 0.0.0.0(?!Area:).*LS ID\s+: 192.168.0.2', re.S)
pattern2 = re.compile(r'Area: 0.0.0.1(?!Area:).*LS ID\s+: 192.168.1.2', re.S)
gl.DUT.CheckCommand('期望LS ID:192.168.0.2信息在Area：0.0.0.0里',
    cmd='display ospf 1 lsdb network',
    expect=[pattern1, pattern2],
    stop_max_attempt=3,
    wait_fixed=2)
```

**注意**：
- 必须使用 `re.compile()` 编译
- 需要保证正则表达式的正确性
- 大多数场景不需要使用

---

## ❌ 常见错误

### 错误1：在字符串中使用通配符

```python
# ❌ 错误：* 会被当作字面量
gl.DUT.CheckCommand('验证路由存在',
    cmd='display ip routing-table',
    expect=['192.168.*'])
```

**修正**：
```python
# ✅ 正确：精确匹配
gl.DUT.CheckCommand('验证路由存在',
    cmd='display ip routing-table',
    expect=['192.168.1.0'])
```

---

### 错误2：在字符串中使用正则表达式元字符

```python
# ❌ 错误：.+/等不会被解释为正则表达式
gl.DUT.CheckCommand('验证接口状态',
    cmd='display interface GigabitEthernet1/0/1',
    expect=['State: .+'])
```

**修正**：
```python
# ✅ 正确：精确匹配
gl.DUT.CheckCommand('验证接口状态',
    cmd='display interface GigabitEthernet1/0/1',
    expect=['Line protocol current state: UP'])
```

---

### 错误3：混淆Shell通配符与正则表达式

```python
# ❌ 错误：误以为可以匹配 "Up" 或 "Down"
gl.DUT.CheckCommand('验证邻居状态',
    cmd='display isis peer',
    expect=['State: Up', 'Down'])
```

**修正**：
```python
# ✅ 正确：使用relationship参数
gl.DUT.CheckCommand('验证邻居状态',
    cmd='display isis peer',
    expect=['State: Up', 'State: Down'],
    relationship='or',
    stop_max_attempt=3,
    wait_fixed=2)
```

---

## 📊 方法选择指南

| 场景 | 推荐方法 | 示例 |
|------|---------|------|
| 精确匹配 | 字符串 | `expect=['State: Up']` |
| 表格数据 | `_table` | `expect=['_table(Dest, NextHop, ...)']` |
| 多行数据 | `_group` | `expect=['_group(Input:, sum 100, flag=indent)']` |
| 数字范围 | `_range` | `expect=['_group(Input:, sum _range(90,110))']` |
| 复杂模式 | `re.compile` | `expect=[re.compile(r'Area:.*LS ID', re.S)]` |

---

## 📝 检查清单

生成CheckCommand后，检查以下项目：

**基本检查**：
- [ ] expect中不包含 `*`、`+`、`?`、`$`、`^` 等正则表达式元字符（除非是re.compile对象）
- [ ] 优先使用字符串精确匹配
- [ ] 复杂场景优先使用 `_table`、`_group`、`_range` 等方法

**正则表达式检查**（如果使用）：
- [ ] 使用了 `re.compile()` 编译
- [ ] 正则表达式语法正确
- [ ] 确实需要使用正则表达式，无法用其他方法替代

---

## 🔗 参考来源

**pypilot框架文档**：
- `/home/h16540/project/pypilot/6_.rst`
- 第101行：expect参数说明
- 第119-166行：连续字符串检查
- 第168-207行：按行不连续字符串检查
- 第234-285行：按表格检查
- 第384-462行：按分组检查
- 第549-599行：基于正则表达式对象检查

---

**文档版本**：1.0
**创建日期**：2026-04-08
**基于**：pypilot框架文档
