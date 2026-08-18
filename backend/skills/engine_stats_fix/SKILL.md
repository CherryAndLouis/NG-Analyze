---
name: engine_stats_fix
description: 修复 GetPortStats 和 GetStreamStats 返回值类型错误
---

# Engine Statistics 返回值类型修复

## 目标

修复 GetPortStats 和 GetStreamStats 的返回值类型处理错误，确保代码正确处理单个参数/统计项和多个参数/统计项的返回值。

---

## 错误类型识别

### 错误类型 1: GetPortStats 单个参数时直接使用 int()

**错误示例**:
```python
tx_frames_val = int(staEngine1.GetPortStats('TxSignature'))  # ← TypeError!
```

**错误信息**:
```
TypeError: int() argument must be a string, a bytes-like object or a number, not 'list'
```

**根本原因**:
- GetPortStats 单个参数返回 `[value]` 列表
- 代码错误地直接使用 `int()` 而不是 `int(result[0])`

---

### 错误类型 2: GetPortStats 多个参数时使用 [0]

**错误示例**:
```python
tx_rate, tx_frames = engineobj3.GetPortStats('TxRate', 'TxFrames')
tx_frames_val = int(tx_frames[0])  # ← TypeError!
```

**错误信息**:
```
TypeError: 'int' object is not subscriptable
```

**根本原因**:
- GetPortStats 多个参数返回 `(value1, value2, ...)` 元组
- 代码错误地使用了 `tx_frames[0]`

---

### 错误类型 3: GetStreamStats 多个统计项时使用 [0]

**错误示例**:
```python
tx_rate, tx_frames = staEngine1.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
tx_frames_val = int(tx_frames[0])  # ← TypeError!
```

**错误信息**:
```
TypeError: 'int' object is not subscriptable
```

**根本原因**:
- GetStreamStats 多个统计项返回 `(value1, value2, ...)` 元组
- 代码错误地使用了 `tx_frames[0]`

---

## 修复策略

### 策略 1: 识别错误类型

**步骤1: 检查错误日志**

```python
error_msg = str(error_log)

# 检查是否是 GetPortStats/GetStreamStats 返回值类型错误
if 'TypeError' in error_msg:
    if 'int() argument must be a string, not \'list\'' in error_msg:
        # 错误类型 1 或 3: 单个参数/统计项时直接使用 int()
        error_type = 'single_param_direct_int'
    elif '\'int\' object is not subscriptable' in error_msg:
        # 错误类型 2: 多个参数/统计项时使用 [0]
        error_type = 'multi_param_use_index'
    else:
        # 不是返回值类型错误
        return False
else:
    # 不是 TypeError
    return False
```

**步骤2: 定位错误代码**

```python
# 从错误日志中提取错误的文件和行号
import re

pattern = r'File "([^"]+)", line (\d+)'
match = re.search(pattern, error_msg)

if match:
    error_file = match.group(1)
    error_line = int(match.group(2))
else:
    # 无法定位错误位置
    return False
```

---

### 策略 2: 修复单个参数/统计项错误（错误类型 1）

**修复规则**:
```python
# 错误代码
result = api.Call(param)
value = int(result)  # ← 错误

# 修复后
result = api.Call(param)
value = int(result[0]) if result else 0  # ← 正确
```

**实现代码**:
```python
def fix_single_param_direct_int(script_content, error_file, error_line):
    """修复单个参数/统计项时直接使用 int() 的错误"""

    lines = script_content.split('\n')

    # 读取错误行
    if error_line > len(lines):
        return False, "错误行号超出范围"

    error_line_content = lines[error_line - 1]

    # 检查是否是 GetPortStats 或 GetStreamStats
    if 'GetPortStats(' not in error_line_content and 'GetStreamStats(' not in error_line_content:
        return False, "不是 GetPortStats/GetStreamStats 错误"

    # 检查是否是 int(result) 错误
    pattern = r'int\(([^)]+)\)'
    match = re.search(pattern, error_line_content)

    if not match:
        return False, "未找到 int() 调用"

    var_name = match.group(1)

    # 检查 var_name 是否是 GetPortStats/GetStreamStats 的返回值
    # 查找前几行，找到 API 调用
    for i in range(max(0, error_line - 5), error_line):
        if f'{var_name} = ' in lines[i]:
            api_call_line = lines[i]

            # 检查是否是单个参数/统计项
            if 'GetPortStats(' in api_call_line:
                # 检查参数数量
                params = api_call_line.split('GetPortStats(')[1].split(')')[0]
                if params.count(',') == 0:
                    # 单个参数，需要使用 [0]
                    lines[error_line - 1] = error_line_content.replace(
                        f'int({var_name})',
                        f'int({var_name}[0]) if {var_name} else 0'
                    )
                    return True, '\n'.join(lines)

            elif 'GetStreamStats(' in api_call_line:
                # 检查统计项数量
                params = api_call_line.split('GetStreamStats(')[1].split(')')[0]
                if params.count(',') == 1:
                    # 单个统计项，需要使用 [0]
                    lines[error_line - 1] = error_line_content.replace(
                        f'int({var_name})',
                        f'int({var_name}[0]) if {var_name} else 0'
                    )
                    return True, '\n'.join(lines)

    return False, "无法自动修复"
```

---

### 策略 3: 修复多个参数/统计项错误（错误类型 2）

**修复规则**:
```python
# 错误代码
value1, value2 = api.Call(param1, param2)
value1_val = int(value1[0])  # ← 错误

# 修复后
value1, value2 = api.Call(param1, param2)
value1_val = int(value1)  # ← 正确
```

**实现代码**:
```python
def fix_multi_param_use_index(script_content, error_file, error_line):
    """修复多个参数/统计项时使用 [0] 的错误"""

    lines = script_content.split('\n')

    # 读取错误行
    if error_line > len(lines):
        return False, "错误行号超出范围"

    error_line_content = lines[error_line - 1]

    # 检查是否是 [0] 索引错误
    if '[0]' not in error_line_content:
        return False, "未找到 [0] 索引"

    # 提取变量名
    pattern = r'(\w+)\[0\]'
    match = re.search(pattern, error_line_content)

    if not match:
        return False, "未找到变量索引"

    var_name = match.group(1)

    # 检查 var_name 是否来自元组解包
    # 查找前几行，找到元组解包
    for i in range(max(0, error_line - 5), error_line):
        if f'{var_name},' in lines[i] or ', {var_name}' in lines[i] or f'{var_name} =' in lines[i]:
            unpack_line = lines[i]

            # 检查是否是 GetPortStats/GetStreamStats
            if 'GetPortStats(' in unpack_line or 'GetStreamStats(' in unpack_line:
                # 多个参数/统计项，不应该使用 [0]
                lines[error_line - 1] = error_line_content.replace(
                    f'{var_name}[0]',
                    f'{var_name}'
                )
                return True, '\n'.join(lines)

    return False, "无法自动修复"
```

---

### 策略 4: 验证修复后的代码

**验证步骤**:
```python
def verify_fix(fixed_code):
    """验证修复后的代码"""

    # 1. 语法检查
    try:
        compile(fixed_code, 'test_script', 'exec')
    except SyntaxError as e:
        return False, f"语法错误: {e}"

    # 2. 检查是否还有未修复的返回值类型错误
    if 'int(GetPortStats(' in fixed_code or 'int(GetStreamStats(' in fixed_code:
        return False, "仍有未修复的 int() 调用"

    # 3. 检查元组解包后的变量是否还有 [0]
    lines = fixed_code.split('\n')
    for i, line in enumerate(lines):
        if 'GetPortStats(' in line or 'GetStreamStats(' in line:
            # 检查下一行是否有元组解包
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                if '=' in next_line and ',' in next_line:
                    # 元组解包，检查后续行是否错误使用 [0]
                    for j in range(i + 2, min(i + 10, len(lines))):
                        if '[0]' in lines[j]:
                            var_name = lines[j].split('[0]')[0].split()[-1]
                            if var_name in next_line:
                                return False, f"第 {j + 1} 行仍错误使用 [0]"

    return True, "修复验证通过"
```

---

## 使用方式

### 在 script-fix skill 中调用

```python
# 在 script-fix 的步骤4.0中添加

# 检查是否是 GetPortStats/GetStreamStats 返回值类型错误
if 'TypeError' in error_msg:
    if 'int() argument must be a string, not \'list\'' in error_msg or \
       '\'int\' object is not subscriptable' in error_msg:

        print("🔍 [Engine Stats] 检测到 GetPortStats/GetStreamStats 返回值类型错误")

        # 调用 engine_stats_fix skill
        from skill_fix import engine_stats_fix

        fixed_code, fix_log = engine_stats_fix.fix(
            script_content=script_content,
            error_log=error_log
        )

        if fixed_code:
            print("✅ [Engine Stats] 修复成功")
            return fixed_code, fix_log
        else:
            print("❌ [Engine Stats] 修复失败")
            return None, fix_log
```

---

## 参考文档

- `/home/h16540/project/h16540/测试仪操作/HLAPI_协议接口/22_Engine.ke.md`
- `/home/h16540/project/marketplacesback/comware-test-marketplace/plugins/webide-plugin/skills/test-script-generate/examples/engine_stats_examples.md`

---

## 修复示例

### 示例 1: 修复 GetPortStats 单个参数错误

**修复前**:
```python
tx_frames_val = int(staEngine1.GetPortStats('TxSignature'))
```

**修复后**:
```python
tx_frames_result = staEngine1.GetPortStats('TxSignature')
tx_frames_val = int(tx_frames_result[0]) if tx_frames_result else 0
```

---

### 示例 2: 修复 GetStreamStats 多个统计项错误

**修复前**:
```python
tx_rate, tx_frames = staEngine1.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
tx_frames_val = int(tx_frames[0])
```

**修复后**:
```python
tx_rate, tx_frames = staEngine1.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
tx_frames_val = int(tx_frames)
```

---

**创建时间**: 2026-04-23
**状态**: ✅ 完成
