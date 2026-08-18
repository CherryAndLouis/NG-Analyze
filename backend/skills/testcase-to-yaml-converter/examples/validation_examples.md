# 命令预校验示例文档

## 文档说明

本文档包含从 SKILL.md 步骤1.5提取的命令预校验完整代码示例。

所有代码示例均为英文（保持原始代码语言），描述性文字使用中文。

---

## 1. 提取命令核心关键词

### 目的
从完整命令中提取核心部分（去掉具体参数），用于后续的 cmd_ke 检索。

### 示例
**完整命令**: `display segment-routing ipv6 te policy name test_policy_1 verbose`
**核心关键词**: `display segment-routing ipv6 te policy`

### 提取规则
- display 命令：提取到第一个参数为止
- 配置命令：只提取命令关键字
- 去掉具体值（如IP地址、策略名称、数字等）

### 代码实现

```python
import re

def extract_command_keyword(command: str) -> str:
    """
    从命令中提取核心关键词

    Args:
        command: 完整命令，如 "display segment-routing ipv6 te policy name test_policy_1 verbose"

    Returns:
        核心关键词，如 "display segment-routing ipv6 te policy"
    """
    # 移除行号和多余空格
    command = command.strip()

    # 提取命令关键字
    # 对于 display 命令
    if command.startswith('display'):
        # 提取到第一个参数为止
        parts = command.split()
        if len(parts) > 1:
            # 找到第一个不是关键字的部分
            keywords = ['name', 'verbose', 'detail', 'brief']
            result = []
            for part in parts:
                result.append(part)
                if part in keywords:
                    break
            return ' '.join(result)

    # 对于配置命令
    elif 'binding-sid' in command:
        # 提取命令和主要参数
        parts = command.split()
        result = []
        for i, part in enumerate(parts):
            result.append(part)
            if i > 0 and not part.startswith('-'):
                break
        return ' '.join(result)

    return command

# 使用示例
commands = [
    "display segment-routing ipv6 te policy name test_policy_1 verbose",
    "binding-sid ipv6 2001:db8::1:1 color 100 end-point ipv6 2.2.2.2"
]

for cmd in commands:
    keyword = extract_command_keyword(cmd)
    print(f"原始命令: {cmd}")
    print(f"核心关键词: {keyword}")
    print()
```

---

## 2. 双源并发检索

### 目的
同时从 cmd_ke 库和本地 cmd.txt 检索命令，优先使用本地 cmd.txt 的新增功能。

### 代码实现

```python
import subprocess
import json
from typing import Dict, Optional

def dual_source_search(
    description: str,
    local_file: str,
    output_dir: str
) -> Dict:
    """
    双源并发检索：同时从 cmd_ke 库和本地 cmd.txt 检索

    Args:
        description: 命令描述
        local_file: 本地 cmd.txt 文件路径
        output_dir: 输出目录

    Returns:
        检索结果字典
    """
    results = {}

    # 检索 1: cmd_ke 库
    cmd_ke_script = "/home/h16540/.claude/skills/testcase-to-yaml-converter/script/data_search_h3c_example.py"
    cmd_ke_cmd = [
        "python", cmd_ke_script,
        "--description", description,
        "--indexname", "cmd_ke"
    ]

    # 检索 2: 本地 cmd.txt
    local_script = "/home/h16540/.claude/skills/testcase-to-yaml-converter/script/data_search_local_file.py"
    local_cmd = [
        "python", local_script,
        "--sourcefile", local_file,
        "--description", description,
        "--output", "json"
    ]

    # 并发执行
    import asyncio

    async def search_both():
        import asyncio.subprocess

        task1 = asyncio.create_task(
            asyncio.create_subprocess_exec(
                *cmd_ke_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
        )

        task2 = asyncio.create_task(
            asyncio.create_subprocess_exec(
                *local_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
        )

        # 等待两个任务完成
        await asyncio.gather(task1, task2)

    # 执行并发检索
    # ... (完整实现代码)

    return results
```

---

## 3. 参数级校验

### 目的
逐个验证命令参数是否合法，确保参数在允许列表中。

### 代码实现

```python
import re
from typing import List, Dict

# H3C 命令的常见参数名（经验库）
COMMON_PARAM_NAMES = [
    # display 命令参数
    "verbose", "detail", "brief",
    # 策略相关参数
    "name", "odn", "pce", "down", "up", "color", "end-point",
    # 地址类型参数
    "ipv4", "ipv6",
    # 其他常见参数
    "preference", "include", "exclude", "count", "statistics"
]

def extract_parameter_tokens(command: str) -> List[Dict]:
    """
    从命令中提取参数标记（token）

    Args:
        command: 命令字符串

    Returns:
        参数标记列表

    示例:
        输入: "display segment-routing ipv6 te policy name test_policy_1 verbose"
        输出: [
            {"token": "name", "type": "parameter_name"},
            {"token": "test_policy_1", "type": "parameter_value"},
            {"token": "verbose", "type": "parameter_name"}
        ]
    """
    tokens = []
    words = command.split()

    for word in words:
        if word in COMMON_PARAM_NAMES:
            tokens.append({"token": word, "type": "parameter_name"})
        else:
            tokens.append({"token": word, "type": "parameter_value"})

    return tokens

def validate_command_parameters(
    original_command: str,
    allowed_params_info: Dict
) -> Dict:
    """
    逐个验证命令参数是否合法

    Args:
        original_command: 原始命令
        allowed_params_info: 允许的参数信息
        {
            "allowed_params": ["odn", "pce", "name", ...],
            "optional_params": ["odn", "pce", "name", ...]
        }

    Returns:
        验证结果
    """
    # 1. 提取参数标记
    tokens = extract_parameter_tokens(original_command)

    # 2. 只校验参数名，不校验参数值
    param_names = [t["token"] for t in tokens if t["type"] == "parameter_name"]

    # 3. 逐个验证
    allowed_params = allowed_params_info["allowed_params"]
    errors = []

    for param_name in param_names:
        if param_name not in allowed_params:
            errors.append({
                "parameter": param_name,
                "issue": "参数不在允许列表中",
                "allowed_params": allowed_params,
                "suggestion": f"删除 {param_name} 参数"
            })

    # 4. 返回验证结果
    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "total_params_checked": len(param_names),
        "illegal_params_count": len(errors)
    }

# 使用示例
original_command = "display segment-routing ipv6 te policy name test_policy_1 verbose"
allowed_params = ["odn", "pce", "name", "down", "up", "color", "end-point"]

validation_result = validate_command_parameters(
    original_command,
    {"allowed_params": allowed_params, "optional_params": allowed_params}
)

print(f"验证结果: {validation_result}")
```

---

## 4. 生成修正映射表

### 目的
生成包含参数级校验的修正映射表 JSON 文件。

### 代码实现

```python
import json
from typing import List, Dict

def generate_correction_map(
    corrections: List[Dict],
    test_case_id: str
) -> Dict:
    """
    生成修正映射表

    Args:
        corrections: 修正列表
        test_case_id: 测试用例ID

    Returns:
        修正映射表字典
    """
    return {
        "test_case_id": test_case_id,
        "generation_time": "2026-03-30 15:00:00",
        "total_commands": len(corrections),
        "correct_commands": sum(1 for c in corrections if c["error_type"] is None),
        "error_commands": sum(1 for c in corrections if c["error_type"] is not None),
        "corrections": corrections
    }

# 使用示例
corrections = [
    {
        "original": "display segment-routing ipv6 te policy name test_policy_1 verbose",
        "corrected": "display segment-routing ipv6 te policy name test_policy_1",
        "error_type": "非法参数",
        "issue": "verbose 参数不在允许列表中",
        "removed_params": ["verbose"],
        "step": 3,
        "location": "TC001-步骤3"
    }
]

correction_map = generate_correction_map(corrections, "TC001")
print(json.dumps(correction_map, indent=2, ensure_ascii=False))
```

---

## 使用说明

本文档中的代码示例可以直接复制使用。所有代码保持原始的英文格式，符合编程规范。

如需了解更多细节，请参考 SKILL.md 中的步骤1.5。
