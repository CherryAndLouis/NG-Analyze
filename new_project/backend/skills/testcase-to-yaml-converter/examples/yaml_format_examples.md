# YAML 格式示例文档

## 文档说明

本文档包含从 SKILL.md 步骤2.X提取的 YAML 格式完整示例。
所有 YAML 示例保持英文，描述性文字使用中文。

---

## 1. 正确的 YAML 结构

### 完整示例

```yaml
# =====================================================================
# 元数据定义（必须）
# =====================================================================

metadata:
  test_case_id: "TC001"
  test_case_name: "测试用例名称"
  description: "测试用例描述"
  topology: "拓扑类型"
  devices:
    - "RT1"
    - "RT2"

# =====================================================================
# Schema 定义（必须）
# =====================================================================

schema:
  name: test_function_name
  parameters:
    parameter_name:
      type: string
      required: true
      description: "参数描述"
      default: "默认值"

# =====================================================================
# 测试背景（必须）
# =====================================================================

test_background:
  topology:
    type: "双机组网"
    devices:
      - "RT1"
      - "RT2"

# =====================================================================
# 执行步骤（必须）
# =====================================================================

tasks:
  - name: "配置接口"
    action: send_cmd
    device: "RT1"
    commands:
      - "system-view"
      - "interface {{ interface_name }}"
      - "return"
```

### 关键要点
- ✅ 所有顶层键使用英文：metadata, schema, test_background, tasks
- ✅ 所有嵌套键使用英文
- ✅ 不使用中文键名
- ✅ 包含所有必需的 YAML 段

---

## 2. 常见错误示例

### 错误 1: 使用中文键名

```yaml
# ❌ 错误示例
测试背景:
  拓扑网：双机组网
  设备：RT1, RT2
```

**问题**: 使用了中文键名 `测试背景`、`拓扑网`、`设备`
**修正**: 改用英文键名 `test_background`、`topology`、`devices`

---

### 错误 2: 孤立的文本内容

```yaml
# ❌ 错误示例
行为
验证接口B借用接口A时，重新配置未指定sub-ip的行为
# from_input: ...

test_background:
  topology: "双机组网"
```

**问题**: 存在孤立的中文文本行 `行为`
**修正**: 删除孤立文本，所有内容放入正确的 YAML 结构中

---

### 错误 3: 缺少必需段

```yaml
# ❌ 错误示例
schema:
  name: test
# 缺少 metadata, test_background, tasks
```

**问题**: 缺少必需的 YAML 段
**修正**: 补充所有必需段（metadata, schema, test_background, tasks）

---

## 3. 键名语言检查清单

生成 YAML 后必须检查：

- [ ] 所有顶层键都是英文
  - ✅ 正确: `metadata:`, `schema:`, `test_background:`, `tasks:`
  - ❌ 错误: `测试背景:`, `拓扑网:`, `行为:`

- [ ] 所有嵌套键都是英文
  - ✅ 正确: `topology:`, `devices:`, `interface:`
  - ❌ 错误: `拓扑:`, `设备:`, `接口:`

- [ ] 没有中文键名
  - 检查方法: 在 YAML 文件中搜索中文冒号 `：`

- [ ] 包含所有必需的 YAML 结构
  - metadata（必须）
  - schema（必须）
  - test_background（必须）
  - tasks（必须）
  - teardown（可选，但推荐）

---

## 使用说明

本文档中的 YAML 示例可以直接参考使用。所有 YAML 保持英文格式，符合规范。

如需了解更多细节，请参考 SKILL.md 中的步骤2.X。
