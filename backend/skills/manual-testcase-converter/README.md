# 手工测试用例转换器

将手工编写的测试用例(txt格式)或自由文本功能描述转换为标准的testCase.md和testCase.json格式，输出格式与 testcase-auto-gen 完全一致，可直接用于 script-auto-gen 生成测试脚本。

## 输入模式

### 模式1：结构化手工用例（包含 `test_case N:` 标记）

手工用例文件应包含以下三个字段：
```
test_case 1:
测试背景：
relay双server组网...
测试标题：
一体化v4普通池组不配置远端优先
测试步骤：
1.缺省情况...
2.在DUT1上...
```

### 模式2：自由文本功能描述（AI生成）

直接输入功能描述文本，程序会自动搜索 cmd_ke 命令行知识库获取参考，然后调用 AI 生成测试用例。

## 使用方法

### 场景1：转换单个手工用例文件
```bash
/opt/coder/venvs/comware-test/bin/python ~/.claude/skills/manual-testcase-converter/script/convert_v3.py \
  --manual_cases /path/to/test_case.txt \
  --workspace 输出目录
```

### 场景2：同时提供命令行介绍和模块资料
```bash
/opt/coder/venvs/comware-test/bin/python ~/.claude/skills/manual-testcase-converter/script/convert_v3.py \
  --manual_cases /path/to/test_case.txt \
  --cmd_docs /path/to/cmd_docs.txt \
  --module_docs /path/to/module_docs.md \
  --workspace 输出目录 \
  --module_name "模块名称"
```

### 场景3：批量转换
```bash
/opt/coder/venvs/comware-test/bin/python ~/.claude/skills/manual-testcase-converter/script/convert_v3.py \
  --manual_folder /path/to/manual_cases_folder \
  --workspace 输出目录
```

### 场景4：自由文本功能描述（AI生成模式）
```bash
/opt/coder/venvs/comware-test/bin/python ~/.claude/skills/manual-testcase-converter/script/convert_v3.py \
  --input_text "dhcp C-R-S中继组网，授权地址池组，地址池组下有两个地址池，一个为远端池，一个为本地池..." \
  --workspace 输出目录 \
  --module_name "dhcp_relay_pool_group"
```

> 注：也可以将自由文本写入 txt 文件，程序会自动检测内容是否包含 `test_case N:` 标记，若不包含则自动走AI生成模式。

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--manual_cases` | 手工用例文件路径（单个文件） | - |
| `--manual_folder` | 手工用例文件夹路径（批量处理） | - |
| `--input_text` | 自由文本功能描述（直接输入文本） | - |
| `--cmd_docs` | 命令行参考文档路径 | 可选 |
| `--module_docs` | 模块参考文档路径 | 可选 |
| `--workspace` | 输出目录 | `./output` |
| `--module_name` | 模块名称（不指定则自动提取） | 自动提取 |

> 注：`--manual_cases`、`--manual_folder`、`--input_text` 三选一。

## 输出格式

### testCase.json（3个顶层字段）
```json
{
  "module_name": "模块名称",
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
      "steps": [{"action": "操作", "expected": "预期"}]
    }
  ]
}
```

### testCase.md
人类可读的Markdown文档，包含模块名称、测试背景（拓扑、接口、配置）、测试用例列表（含步骤）。

## 注意事项

- 结构化模式：不对原始用例进行扩展或修改，只进行格式转换和标准化
- 自由文本模式：自动搜索 cmd_ke 命令行知识库获取参考，调用 AI 生成测试用例
- 输出字段名与 main_testcase.py 的输出格式完全一致
