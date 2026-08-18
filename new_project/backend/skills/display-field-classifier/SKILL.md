---
name: display-field-classifier
description: 解析 H3C display 命令 cmd_ke JSON，自动对字段做 must/recommend/optional/exclude 四级分类，识别输出格式（table/key_value），生成 syntax_demo 模板。agent 按需使用分类结果生成 expected 或 CheckCommand，不得修改覆写配置。输入为 h3c-knowledge-query 的 cmd_ke JSON 输出，多 result 时需用 --result-index 指定。
type: data_processing
best_for: display 命令字段分类, expected 字段修复, CheckCommand 验证信息校验, 输出格式识别
triggers:
  - "当需要验证 display 命令输出时 - 必须使用此技能，避免盲目猜测检查字段"
  - "当需要知道哪些字段是必须检查的时"
  - "当需要生成 _table() 格式的 expect 参数时"
  - "当不确定命令输出是 table 还是 key_value 格式时"
  - "当已获取 cmd_ke JSON 需要字段分类时"
  - "当需要修复 testCase.json/test_cases.json 中的 expected 字段时 - 使验证描述精确对应分类后的字段名"
  - "当需要确定验证 display 命令 expected 应该包含哪些字段时"
priority: "HIGH - 在编写或修复 display 命令的验证信息和测试用例时使用。此技能消除字段猜测，确保验证覆盖关键字段，避免 expected 中遗漏或写错检查字段。"
allowed-tools: Bash(python3 *)
argument-hint: [input-json-file]
arguments: [input-json-file]
scenarios:
  - "❌ 错误：手动猜测需要检查的字段，遗漏关键字段或检查了无关字段"
  - "✅ 正确：使用此技能获取字段四级分类，基于分类结果编写 expected 或 CheckCommand"
  - "❌ 错误：用简单字符串匹配验证表格输出，忽略输出格式差异"
  - "✅ 正确：使用此技能识别 table/key_value 格式，选择正确的 expect 模板"
  - "❌ 错误：同一个命令在不同变体下字段不同却混用同一套验证"
  - "✅ 正确：使用此技能的多段解析能力，各变体独立验证"
  - "❌ 错误：testCase.json 中 expected 写'检查表项信息正确'，无法定位具体字段"
  - "✅ 正确：使用分类结果将 expected 改写为'必须：IP Address、MAC Address；推荐：Interface、VLAN'"
references:
  - REFERENCE.md: "字段分类体系、配置详解、多段解析、故障排除"
  - config/field_overrides.yaml: "人工覆写配置，调优分类结果"
  - ../h3c-knowledge-query/SKILL.md: "前置技能，获取 cmd_ke JSON"
---

# Display Field Classifier 字段分类

## 概述

解析 H3C display 命令的 cmd_ke JSON，自动对字段做四级分类（must/recommend/optional/exclude），识别输出格式（table/key_value），生成 syntax_demo 模板。

**职责边界：此技能只做分类，不做代码生成。** 调用方 agent 根据分类结果和上下文自行生成最终的验证代码或 expected 描述。

## 输入规范

本技能解析 **h3c-knowledge-query 输出的 cmd_ke JSON**，对字段做四级分类。

### 输入格式

```json
{
  "query": "display segment-routing ipv6 te policy verbose",
  "results": [
    {
      "cmd": "display segment-routing ipv6 te policy",     // 命令名称
      "display_info_table": [...],                          // 字段定义（必含）
      "examples": "...",                                    // 输出示例（必含）
      "variant_analysis": {...}                             // 命令变种（必含）
    }
  ]
}
```

### 关键说明

- **输入必须是 h3c-knowledge-query 的输出**，不是任意 JSON
- **必含字段**：`results[].cmd`、`results[].display_info_table`、`results[].examples`
- **多结果处理**：当 `query` 匹配非第一个 `result` 时，使用 `--result-index` 参数指定索引

### query 与 results[].cmd 的关系

`query` 是用户的原始查询（可能带修饰词如 verbose/detail），`results[].cmd` 是 cmd_ke 中的命令名称。两者可能不同：

| query | 匹配的 result[].cmd | 说明 |
|-------|---------------------|------|
| `display segment-routing ipv6 te policy verbose` | `display segment-routing ipv6 te policy` | verbose 是修饰词，不影响核心命令 |
| `display ospf lsdb summary` | `display ospf lsdb` | summary 是子命令修饰 |

调用方需要根据 `query` 判断哪个 `result` 匹配，然后用 `--result-index` 指定。

### 调用方匹配逻辑

当 `query` 不等于 `results[0].cmd` 时，调用方需要判断匹配哪个 result：

```python
# 示例：调用方的匹配逻辑
import json

# 1. 读取 h3c-knowledge-query 输出
with open("cmd_display_xxx.json") as f:
    data = json.load(f)

query = data["query"]  # 例如："display segment-routing ipv6 te policy verbose"
results = data["results"]

# 2. 找到匹配的 result
selected_index = 0  # 默认第一个
for i, r in enumerate(results):
    # 去除常见修饰词后匹配
    cmd_clean = r["cmd"]
    query_clean = query.replace(" verbose", "").replace(" detail", "").replace(" summary", "")

    if cmd_clean == query_clean:
        selected_index = i
        break

# 3. 调用技能
# 方式A：预处理（提取单个 result）
single_result_json = {"query": query, "results": [results[selected_index]]}
# echo "$single_result_json" | python scripts/classify_display_fields.py --stdin

# 方式B：使用 --result-index 参数
# python scripts/classify_display_fields.py --input cmd_display_xxx.json --result-index $selected_index
```

**常见修饰词**：verbose、detail、summary、statistics、brief 等

## 快速开始

### 快速模式（已有 cmd_ke JSON 文件）

当 `$0` 参数提供了 cmd_ke JSON 文件路径时，跳过 `h3c-knowledge-query` 步骤，直接执行字段分类。**运行命令前请确保在技能根目录执行**：

```bash
# 方式 1：从文件读取（$0 传入文件路径）
python scripts/classify_display_fields.py \
    --input $0 \
    --output_file classification_result.json

# 当 query 匹配非第一个 result 时（如 verbose 修饰词）
python scripts/classify_display_fields.py \
    --input $0 \
    --result-index 1 \
    --output_file classification_result.json
```

```bash
# 方式 2：从标准输入读取（数据已在内存中，避免写临时文件）
echo "$json_data" | python scripts/classify_display_fields.py \
    --stdin --output_file classification_result.json
```

适用场景：用户已有命令的 cmd_ke JSON（如 `cmd_display_xxx.json`），或 agent 已将 JSON 数据加载到变量中。

### 完整模式（需要先获取 JSON）

从零开始，需先使用 `h3c-knowledge-query` 技能获取 display 命令的 cmd_ke JSON，然后再回到本技能目录执行字段分类：

**Step 1**: 在 `h3c-knowledge-query` 技能目录执行查询（具体用法参考该技能的 SKILL.md）生成 cmd_ke JSON 文件。

**Step 2**: 回到本技能目录，对 JSON 文件执行字段分类：

```bash
python scripts/classify_display_fields.py \
    --input cmd_display_ip_source.json \
    --output_file classification_result.json

# 或从标准输入读取（管道传递 JSON 数据）
cat cmd_display_ip_source.json | python scripts/classify_display_fields.py \
    --stdin --output_file classification_result.json
```

输出包含：字段分类列表、格式类型、table_header、syntax_demo。

### Step 2: 调优分类（可选）

**重要**：`config/field_overrides.yaml` 由人工维护，agent 不得修改。
按以下规则处理分类结果：

| 自动分类 | agent 在 expected 中的使用方式 | 是否需要告警 |
|---------|----------------------------|-------------|
| must | 必须包含 | 否 |
| recommend | 按需选择是否包含 | 否 |
| optional | 按需选择是否包含 | 否 |
| **exclude** | **不应使用** | **是：如果测试确实需要此字段** |

**告警触发条件**：当测试必须验证的字段在自动分类中为 exclude 时，在返回结果中添加告警信息，说明哪些关键字段被 exclude，并建议联系覆写配置维护者调整规则。

**示例**：
```json
{
  "warnings": [
    "字段 'SID' 被分类为 exclude，但 SRv6 strict-sid-only 测试需要验证此字段。建议联系覆写配置维护者调整规则。"
  ]
}
```

详细配置参考 REFERENCE.md 的[覆写配置章节](REFERENCE.md#人工覆写配置)。

### Step 3: 生成验证信息（参考示例）

**核心原则**：分类结果是原始数据，agent 需要提取信息后按目标格式改写，而不是直接附加或套用固定模板。

#### 验证字段选择规范（agent 必须遵循）

| 字段级别 | 在 expected 中的要求 | 说明 |
|-----------|-------------------|------|
| **must** | **必须包含** | 核心验证字段，缺失会导致验证不完整 |
| **recommend** | **按需包含** | 根据测试场景决定是否验证，通常建议包含以提高验证覆盖 |
| **optional** | **可选包含** | 仅在特殊场景需要时才验证，如调试时查看次要信息 |
| **exclude** | **不应包含** | 不用于验证，除非特殊调试目的 |

**验证信息输出规范**：
1. **must 字段必须出现在 expected 中**，否则验证不完整
2. recommend 字段根据测试场景选择是否包含
3. expected 格式由项目/测试框架决定，不使用技能输出的固定格式
4. 不要附加原始的分类表格或 JSON 输出到 expected 中

假设查询 `display segment-routing ipv6 te policy name p1`，分类结果中 `Name/ID`、`Status` 为 must：

✅ **正确的 expected 格式**（简洁描述）：
```json
{
  "expected": "验证 display segment-routing ipv6 te policy name p1：\n必须：Name/ID=p1, Status=Up\n推荐：Color=<color_value>, Endpoint=<endpoint_value>"
}
```

❌ **错误的格式**（附加原始分类输出）：
```json
{
  "expected": "【display-table-fields字段级验证 - SRv6 TE Policy状态（key_value格式）】\n  [格式类型]: key_value\n  [MUST-必验证字段]:\n    ◆ Name/ID → 期望值=<p1> (Policy名称)\n    ◆ Status → 期望值=Up (Policy状态为Up)\n..."
}
```

| 数据源 | 用途 | 不要用于 |
|--------|------|---------|
| 脚本终端输出（字段分类表格） | 理解哪些字段是 must/recommend | 直接复制到 expected |
| JSON 输出（classification 数组） | 获取字段名、描述、级别 | 直接复制到 expected |
| REFERENCE.md 示例（场景 B） | 了解信息改写思路 | 当作唯一格式 |

## 使用指南

- **使用时机**：已通过 h3c-knowledge-query 获取 cmd_ke JSON，需分类 display 命令的检查字段时
- **不使用场景**：非 display 类命令，或无 cmd_ke JSON 输入时

## 输出格式

### 终端输出（人类可读）

```
============================================================
命令: display ip source binding
格式类型: table
============================================================

字段分类:
◆  IP Address     → 必须    (绑定表项的IPv4地址)
◆  MAC Address    → 必须    (绑定表项的MAC地址)
◆  Type           → 必须    (绑定表项类型)
◇  Interface      → 推荐    (绑定表项所属的接口)
◇  VLAN           → 推荐    (绑定表项所属的VLAN)
×  Total entries  → 排除    (查询到的绑定表项总数)

syntax_demo:
  expect=['_table(IP Address, MAC Address, Type, <IP>, <MAC>, <Type>)']

============================================================
```

### JSON 输出（agent 可消费）

完整格式定义见 `config/output_schema.json`。核心结构概览：

```json
{
  "raw_cmd": "display ip source binding",
  "segments": [
    {
      "cmd": "display ip source binding",
      "format_type": "table",
      "classification": [
        {
          "field": "IP Address",
          "description": "绑定表项的IPv4地址",
          "category": "must",
          "source": "auto"
        }
      ],
      "must_fields": ["IP Address", "MAC Address", "Type"],
      "recommend_fields": ["Interface", "VLAN"],
      "optional_fields": [],
      "table_header": ["IP Address", "MAC Address", "Type", "Interface", "VLAN"],
      "syntax_demo": {
        "minimal": "expect=['_table(IP Address, MAC Address, Type, <IP>, <MAC>, <Type>)']",
        "standard": "expect=['_table(IP Address, MAC Address, Type, Interface, VLAN, <IP>, <MAC>, <Type>, <Interface>, <VLAN>)']"
      }
    }
  ],
  "warnings": []
}
```

### 警告信息处理

`warnings` 数组可能包含以下类型警告，调用方需要相应处理：

| 警告类型 | 示例 | agent 处理方式 |
|---------|------|---------------|
| 未找到 display_info_table | `未找到 display_info_table 字段，该命令可能不是 display 类命令` | 停止使用分类结果，建议人工分析输出格式 |
| 覆写项忽略 | `覆写项忽略：字段 'Xxx' 不存在于 display_info_table 中` | 调整覆写配置或忽略 |
|  |  |  |

## 下一步

- [REFERENCE.md](REFERENCE.md) — 字段分类体系、覆写配置详解、多段解析、故障排除、完整示例
- `config/field_overrides.yaml` — 人工覆写配置
- `config/output_schema.json` — JSON 输出格式完整定义（JSON Schema）
