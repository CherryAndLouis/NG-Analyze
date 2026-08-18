---
name: manual-testcase-converter
description: 将手工编写的测试用例(txt格式)或自由文本功能描述转换为标准的testCase.md和testCase.json格式，输出格式与testcase-auto-gen完全一致，可直接用于script-auto-gen生成脚本。支持结构化test_case格式和自由文本描述两种输入模式。
---

# 手工测试用例转换器

## 目标
将人工编写的测试用例（txt格式）或自由文本功能描述转换为与 testcase-auto-gen 生成的格式**完全一致**的 testCase.md 和 testCase.json 文件。

**核心原则**：
- 结构化输入（包含 `test_case N:` 标记）：不对用例进行扩展或新生成，只进行格式转换和标准化。
- 自由文本输入（功能描述）：自动搜索 cmd_ke 命令行参考资料，调用 AI 生成测试用例。

## 注意事项
如果bash下执行程序等待超时，请不要主动关闭程序

## 功能特点
- 支持多种手工用例格式（txt）
- **支持自由文本功能描述输入**（自动搜索 cmd_ke 命令参考并调用AI生成）
- 可同时提供命令行介绍和模块参考资料
- 输出格式与 testcase-auto-gen 完全一致（字段名、结构均对齐）
- 结构化模式下不扩展用例，只进行格式转换和标准化
- 支持模块级结构（test_background共享）
- 转换结果可直接作为 script-auto-gen 的输入
- 自动检测输入格式：有 `test_case N:` 标记走结构化解析，否则走AI生成

## 输出格式

### testCase.json（3个顶层字段，无metadata）
```json
{
  "module_name": "模块名",
  "test_background": {
    "topology": {"type": "...", "devices": [...]},
    "interface_connectivity": [],
    "base_config": {}
  },
  "test_cases": [
    {
      "id": "TC001",
      "description": "描述",
      "from_input": "来源",
      "L6_name": [],
      "preconditions": "前置条件",
      "steps": [
        {"action": "操作", "expected": "预期"}
      ],
      "test_background": {}
    }
  ]
}
```

### testCase.md
人类可读的Markdown文档，包含：
- 模块名称
- 测试背景（拓扑、接口、配置）
- 测试用例列表（含步骤）

## 快速开始

### 场景1：转换单个手工用例文件（推荐）

```bash
/opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/convert_v3.py --manual_cases /path/to/test_case.txt --workspace 输出目录
```

### 场景2：同时提供命令行介绍和模块资料

```bash
/opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/convert_v3.py \
  --manual_cases /path/to/test_case.txt \
  --cmd_docs /path/to/cmd_docs.txt \
  --module_docs /path/to/module.md \
  --workspace 输出目录
```

### 场景3：批量转换（指定文件夹）

```bash
/opt/coder/venvs/comware-test/bin/python {当前skill_path}/script/convert_v3.py \
  --manual_folder /path/to/manual_cases_folder \
  --workspace 输出目录
```

### 场景4：指定模块名称

```bash
/opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/convert_v3.py \
  --manual_cases /path/to/test_case.txt \
  --module_name "自定义模块名" \
  --workspace 输出目录
```

### 场景5：自由文本功能描述（AI生成模式）

```bash
/opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/convert_v3.py \
  --input_text "dhcp C-R-S中继组网，授权地址池组，地址池组下有两个地址池，一个为远端池，一个为本地池..." \
  --workspace 输出目录 \
  --module_name "dhcp_relay_pool_group"
```

> 注：自由文本模式会自动从输入文本提取关键词，搜索 cmd_ke 命令行知识库获取相关命令参考，然后调用 AI 生成测试用例。也可以将自由文本写入 txt 文件，程序会自动检测内容是否包含 `test_case N:` 标记，若不包含则自动走AI生成模式。

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--manual_cases` | 手工用例文件路径（单个文件） | - |
| `--manual_folder` | 手工用例文件夹路径（批量处理） | - |
| `--input_text` | 自由文本功能描述（直接输入文本） | - |
| `--cmd_docs` | 命令行参考文档路径 | 可选 |
| `--module_docs` | 模块参考文档路径 | 可选 |
| `--workspace` | 输出目录 | `./output` |
| `--module_name` | 模块名称（不指定则从文档或文件名提取） | 自动提取 |

> 注：`--manual_cases`、`--manual_folder`、`--input_text` 三选一，必须指定其一。当文件中无 `test_case N:` 标记时，也会自动走自由文本AI生成模式。

## 输入文件格式

手工用例文件应包含以下三个字段：
```
test_case 1:
测试背景：
relay双server组网...
测试标题：
一体化v4普通池组不配置远端优先
测试步骤：
1.缺省情况...
2.在DUT1上将地址池3lock...
```

## 使用流程

### 结构化模式
1. 准备手工用例 txt 文件（包含 `test_case N:` 标记）
2. （可选）准备命令行参考文档和模块参考文档
3. 运行转换命令
4. 输出目录下生成 testCase.json 和 testCase.md
5. 转换结果可直接用于 `/script-auto-gen` 生成测试脚本

### 自由文本模式
1. 准备功能描述文本（中文或英文均可）
2. 使用 `--input_text` 参数直接传入文本，或将描述写入 txt 文件（无需 `test_case N:` 格式）
3. 运行转换命令（自动搜索命令参考并调用AI生成）
4. 输出目录下生成 testCase.json 和 testCase.md
5. 生成结果可直接用于 `/script-auto-gen` 生成测试脚本

## 注意事项

1. 不会对原始用例进行扩展或修改
2. 保持原始测试逻辑和步骤完整
3. 仅进行格式标准化和结构化输出
4. 支持从用例中提取 test_background
5. 输出字段名与 main_testcase.py 的输出格式完全一致：`steps`（含 `action` 和 `expected`）、`preconditions`、`description`、`from_input`、`L6_name`、`test_background`
