---
name: display-field-classifier
description: display-field-classifier 高级参考：字段分类体系、覆写配置、多段解析、格式识别算法、故障排除
---

# Display Table Fields 高级参考

## 字段分类体系

| 级别 | 优先级 | 含义 | 使用场景 |
|------|--------|------|---------|
| **must** | 最高 | 必须检查，不可或缺 | IP、MAC、Type 等唯一标识字段 |
| **recommend** | 高 | 推荐检查，大多数场景需要 | Interface、VLAN 等关键辅助信息 |
| **optional** | 中 | 可选检查，通常不需要 | Probe count、Scan time 等次要信息 |
| **exclude** | 最低 | 排除，不检查 | Total entries、Slot 等元数据 |

## 格式类型识别

### table 格式

- **特征**：输出包含列名行和对齐的数据行
- **验证方式**：使用 `_table()` 格式，参数为偶数（≥4），前半部分是列名，后半部分是对应的值
- **示例**：
  ```
  IP Address      MAC Address       Type       Interface       VLAN
  192.168.1.1     aa-bb-cc-dd-ee-ff Static     GE1/0/1         10
  ```

### key_value 格式

- **特征**：输出包含 "字段名: 值" 的键值对模式
- **验证方式**：使用连续字符串匹配，一行一个 expect 项
- **示例**：
  ```
  IPv4 address: 192.168.1.1
  MAC address: aa-bb-cc-dd-ee-ff
  ```

**注意**：如果一行包含多个 KV 对（如 "IPv4 address: 192.168.1.1 MAC address: aa-bb-cc-dd-ee-ff"），整行作为一个 expect 项。

### 自动识别算法

使用行级投票：
1. 遍历 examples 中的输出行
2. 对每行判断匹配 table 还是 key_value 特征
3. 选择匹配更多的格式类型
4. 平局时 key_value 优先

可通过 `field_overrides.yaml` 的 `cmd_type` 覆写强制指定格式类型。

## 多段解析（multi-segment）

某些 display 命令（如 `display ospf routing`）在 cmd_ke 中包含多个命令变体的输出和字段描述。脚本会自动检测并分段处理。

### 触发条件

- examples 中包含多个 `<Sysname>command` 执行行
- display_info_table 中出现重复字段名（表示进入下一个命令变体的字段）

### 分段效果

每个 segment 独立分类、独立检测格式类型、独立生成 syntax_demo：

```json
{
  "cmd": "display ospf routing",
  "segments": [
    {
      "cmd": "display ospf routing",
      "format_type": "table",
      "must_fields": ["Destination", "Nexthop", "Interface"],
      "recommend_fields": ["Preference", "Cost"]
    },
    {
      "cmd": "display ospf routing verbose",
      "format_type": "key_value",
      "must_fields": ["Destination", "Nexthop"],
      "recommend_fields": ["Interface", "BkInterface"]
    }
  ]
}
```

### 纯覆写命令

当命令在 examples 中没有输出回显时，需在 `field_overrides.yaml` 中配置纯覆写命令（指定 `field_list` 和 `cmd_type`），配置格式详见[人工覆写配置](#纯覆写命令-1)。

## 人工覆写配置

> **重要**：`config/field_overrides.yaml` 由人工维护，agent 不得自行编辑。如果自动分类不满足测试需求，按以下规则处理：
> - 如果 must/recommend 字段不足——agent 在 expected 中按需补充 recommend/optional 中的字段
> - 如果测试必须验证的字段被标记为 exclude——在返回结果中添加告警信息，建议联系覆写配置维护者调整

### 配置文件位置

`config/field_overrides.yaml`（本技能目录下）

### 为什么需要覆写

自动分类基于关键词匹配，存在语义歧义、测试重点差异、特殊命名覆盖不全等局限，需要人工通过覆写配置调优。

### 覆写优先级

| 优先级 | 覆写级别 | 配置位置 | 说明 |
|--------|---------|---------|------|
| 1（最高） | 命令级覆写 | `command_overrides` | 作用于特定命令的特定字段 |
| 2 | 全局字段覆写 | `global_overrides` | 按字段名匹配，作用于所有命令 |
| 3 | 规则关键词调参 | `rules` | 调整自动分类的关键词列表 |

### 命令级覆写

```yaml
command_overrides:
  "display ospf routing":
    fields:
      "Destination": must
      "Interface": must
      "BkInterface": must
      "LabelStack": optional
```

### 纯覆写命令

当命令在 examples 中没有输出回显时，需指定 `field_list` 和 `cmd_type`：

```yaml
command_overrides:
  "display ospf lsdb summary":
    cmd_type: "key_value"
    field_list:
      - field: "Type"
        description: "Sum-Net LSA类型"
      - field: "Metric"
        description: "度量值"
    fields:
      "Type": must
```

### 全局字段覆写

```yaml
global_overrides:
  "Total entries": exclude
```

### 规则关键词调参

```yaml
rules:
  must_keywords:
    - "ip address"
    - "mac address"
    - "type"
    - "vlan id"
    - "ipv4 address"

  recommend_keywords:
    - "interface"
    - "vlan"
    - "peer"
    - "neighbor"
    - "state"
    - "status"

  optional_keywords:
    - "probe"
    - "time"
    - "count"
    - "seconds"
    - "packets"
    - "bytes"

  exclude_keywords:
    - "total"
    - "slot"
    - "index"
```

## syntax_demo 使用说明

### table 格式

```python
# 最小检查（仅 must 字段）
expect=['_table(IP Address, MAC Address, Type, <IP>, <MAC>, <Type>)']

# 标准检查（must + recommend 字段）
expect=['_table(IP Address, MAC Address, Type, Interface, VLAN,
                 <IP>, <MAC>, <Type>, <Interface>, <VLAN>)']
```

`_table()` 参数规则：前半部分列名，后半部分值，一一对应。将 `<占位符>` 替换为实际的期望值。

### key_value 格式

```python
# 最小检查（仅 must 字段）
expect=['IPv4 address: <ip> MAC address: <mac>']

# 标准检查（must + recommend 字段）
expect=['IPv4 address: <ip> MAC address: <mac> Interface: <intf>']
```

## 完整示例

### 示例 1：验证 IP Source Guard 绑定表项

**Step 1**: 使用 `h3c-knowledge-query` 技能查询命令信息（在该技能目录执行），生成 cmd_ke JSON 文件：

```bash
python scripts/search_h3c.py \
    --index cmd_ke \
    --description "display ip source binding" \
    --output cmd_display_ip_source.json
```

**Step 2**: 字段分类（回到本技能目录执行）
```bash
python scripts/classify_display_fields.py \
    --input cmd_display_ip_source.json
```

**输出**：
```
格式类型: table

字段分类:
◆  IP Address     → 必须    (绑定表项的IPv4地址)
◆  MAC Address    → 必须    (绑定表项的MAC地址)
◆  Type           → 必须    (绑定表项类型)
◇  Interface      → 推荐    (绑定表项所属的接口)
◇  VLAN           → 推荐    (绑定表项所属的VLAN)
×  Total entries  → 排除    (查询到的绑定表项总数)
```

**Step 3**: 生成验证信息

**场景 A：脚本 CheckCommand**

```python
gl.DUT1.CheckCommand(
    '验证IPSG绑定表项',
    cmd=f'display ip source binding interface {gl.DUT1.PORT1.intf}',
    expect=[f'_table(IP Address, MAC Address, Type, Interface, VLAN, '
            f'{CVarsAndFuncs.dut2_ip}, {CVarsAndFuncs.dut2_mac}, '
            f'IPSG, {gl.DUT1.PORT1.intf}, <vlan>)'],
    is_strict=False
)
```

**场景 B：测试用例 expected** — 提取 must/recommend 字段信息，**按目标格式改写**。以下仅为一种可能的格式举例，实际 expected 格式由项目/测试框架决定：

```json
// 举例格式，非固定模板
{
  "action": "步骤3【功能验证】: 配置完成后验证IPSG绑定表项",
  "expected": "【步骤3验证】display ip source binding\n格式类型: table\n字段验证:\n  必须: IP Address, MAC Address, Type\n  推荐: Interface, VLAN\n期望:\n  IP Address: dut2_ip\n  MAC Address: dut2_mac\n  Type: IPSG\n  Interface: PORT1"
}
```

### 示例 2：验证 ARP 表项（key_value 格式）

Step 1/2 同示例 1（查询命令改为 `display arp`），分类输出：

```
格式类型: key_value

字段分类:
◆  IPv4 address   → 必须    (ARP表项的IP地址)
◆  MAC address    → 必须    (ARP表项的MAC地址)
◇  VLAN/VSI name  → 推荐    (ARP表项所属的公网VLAN ID或VSI名称)
```

**场景 A：脚本 CheckCommand** — key_value 格式用连续字符串匹配，一行一个 expect 项：

```python
gl.DUT1.CheckCommand(
    '验证DUT1上已学习到DUT2的ARP表项',
    cmd=f'display arp | include {CVarsAndFuncs.dut2_ip}',
    expect=[f'IPv4 address: {CVarsAndFuncs.dut2_ip} '
            f'MAC address: {CVarsAndFuncs.dut2_mac}'],
    is_strict=False
)
```

**场景 B：测试用例 expected** — 以下仅为举例，格式由项目/测试框架决定：

```json
{
  "action": "步骤2【功能验证】: DUT2发送ARP请求后验证DUT1学习到ARP表项",
  "expected": "【步骤2验证】display arp | include dut2_ip\n格式类型: key_value\n字段验证:\n  必须: IPv4 address, MAC address\n  推荐: VLAN/VSI name\n期望:\n  IPv4 address: dut2_ip\n  MAC address: dut2_mac\n  VLAN/VSI name: <VLAN>"
}
```

## 故障排除

### 未找到 display_info_table

**问题**：脚本输出中包含 `not_found_display_info: true`，segments 为空

**原因**：输入的 JSON 不是 display 类命令，或者 cmd_ke 索引中该命令没有提取字段信息。

**返回格式**：
```json
{
  "cmd": "display xxx",
  "segments": [],
  "not_found_display_info": true,
  "warnings": [
    "警告: 命令 'display xxx' 的输入JSON中没有找到 display_info_table 字段，该命令可能不是 display 类命令或 cmd_ke 索引未提取字段信息"
  ]
}
```

**解决**：
1. 检查输入 JSON 是否来自 `h3c-knowledge-query` 的 cmd_ke 索引
2. 确认命令是 display 类命令
3. 手动分析输出格式
4. 如确需为无回显的命令生成分类，在 `field_overrides.yaml` 中配置纯覆写命令（详见"纯覆写命令"章节）

### 分类结果不符合预期

**问题**：自动分类的字段级别不对

**解决**：
1. 如果 must/recommend 字段不足——agent 在 expected 中按需补充 recommend/optional 中的字段
2. 如果测试必须验证的字段被标记为 exclude——在返回结果中添加告警信息，说明哪些关键字段被 exclude，并建议联系覆写配置维护者调整
3. field_overrides.yaml 由人工维护，agent 不得自行编辑

### 格式类型识别错误

**问题**：table 识别成 key_value 或反之

**解决**：
1. 在 `field_overrides.yaml` 中使用 `cmd_type` 强制指定格式
2. 检查 examples 是否包含代表性的输出示例

### 覆写配置不生效

**问题**：修改了 field_overrides.yaml 但分类结果没变

**说明**：此场景仅适用于人工维护配置时排查：

1. 命令名不匹配（覆写中的命令名必须与输入 JSON 的 `cmd` 字段完全一致）
2. YAML 格式错误（检查缩进）
3. 字段名大小写不一致

### 输入 JSON 文件不存在或格式错误

**问题**：脚本报错退出，无分类结果

**原因**：`--input` 指定的 JSON 文件路径不存在，或文件内容不是合法的 JSON 格式

**排查步骤**：
1. 确认文件路径是否正确（使用绝对路径或相对工作目录的路径）
2. 检查文件是否为 cmd_ke 索引的输出（`{query, results: [...]}` 结构）
3. 如非 cmd_ke JSON，先用 h3c-knowledge-query 获取正确格式

### YAML 覆写配置解析失败

**问题**：脚本报 YAML 解析错误，无法启动

**说明**：此场景仅适用于人工维护配置时排查：

1. 检查缩进一致性（必须空格缩进，不允许 Tab）
2. 确认字符串值用引号包裹（特别是包含特殊字符的字段名）
3. 可使用 `python -c "import yaml; yaml.safe_load(open('config/field_overrides.yaml'))"` 单独验证 YAML 格式

### 多段解析分段点识别错误

**问题**：字段被分配到错误的 segment，或 segments 数量不符合预期

**原因**：脚本以 examples 中的 `<Sysname>command` 执行行和 display_info_table 中重复字段名为分段依据，如果 examples 格式不规范，分段点可能偏差

**排查步骤**：
1. 检查输入 JSON 的 `examples` 字段，确认各命令的输出回显是否完整
2. 检查 display_info_table 中各 segment 的字段是否被正确分隔
3. 如果分段错误，可在 `field_overrides.yaml` 中为各 segment 配置独立覆写

### 分类结果为空（全部 exclude）

**问题**：segments 存在但 `must_fields` 和 `recommend_fields` 均为空

**原因**：所有字段被规则匹配为 exclude，或覆写配置中过度使用了 exclude

**排查步骤**：
1. 检查 `field_overrides.yaml` 的 exclude_keywords 是否过于宽泛（如单个字母 `s` 或空字符串）
2. 检查全局覆写是否将所有字段错误标记为 exclude
3. 联系覆写配置维护者调整规则

## Python API 参考

### FieldClassifier

```python
from pathlib import Path
import json
import yaml
from scripts.classify_display_fields import FieldClassifier, load_config, print_terminal_output

# 加载输入
with open("cmd_display_arp.json") as f:
    input_data = json.load(f)
cmd_data = input_data["results"][0]

# 加载覆写配置
overrides = load_config(Path("config/field_overrides.yaml"))

# 执行分类
classifier = FieldClassifier(cmd_data, overrides)
result = classifier.classify_all()

# 输出
print_terminal_output(result)
```

### 命令行选项

| 参数 | 必填 | 说明 |
|------|------|------|
| `--input` | 否 | 输入的 cmd_ke JSON 文件路径（与 `--stdin` 二选一） |
| `--stdin` | 否 | 从标准输入读取 JSON 数据（与 `--input` 二选一） |
| `--output_file` | 否 | 输出 JSON 文件路径（agent 可消费） |

## 配置参考

### field_overrides.yaml 完整格式

```yaml
# 命令级覆写：作用于具体命令的特定字段，优先级最高
command_overrides:
  "<命令原文>":
    cmd_type: "table" | "key_value"        # 可选，强制指定格式类型
    fields:
      "<字段名>": must | recommend | optional | exclude
    field_list:                             # 纯覆写时必填（examples 无回显时）
      - field: "<字段名>"
        description: "<字段说明>"

# 全局覆写：按字段名匹配，作用于所有命令，优先级中等
global_overrides:
  "<字段名>": must | recommend | optional | exclude

# 规则调参：调整自动分类的关键词列表，优先级最低
rules:
  must_keywords:
    - "<关键词>"
  recommend_keywords:
    - "<关键词>"
  optional_keywords:
    - "<关键词>"
  exclude_keywords:
    - "<关键词>"
```

## 相关文档

- [SKILL.md](SKILL.md) — 技能主文档，快速入门
- [CheckCommand API 规范](../checkcommand_fix/SKILL.md) — `_table()` 格式的详细规范
- [H3C 知识查询](../h3c-knowledge-query/SKILL.md) — 前置技能，获取 cmd_ke JSON
- `config/field_overrides.yaml` — 覆写配置文件
- `config/output_schema.json` — JSON 输出格式完整定义（JSON Schema）
