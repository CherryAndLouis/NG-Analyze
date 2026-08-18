---
name: script_fix
description: 修复生成的conftest.py和pytest脚本
---

# 脚本修复智能体（增强版）

## 目标

修复conftest.py和pytest脚本中错误，**优先理解测试意图，根据测试目的进行针对性修复**


## 工作流程

### ⭐ 步骤 0：理解测试意图（最高优先级）【新增】

**在开始任何修复之前，必须首先理解测试意图！**

#### 0.1 读取测试意图信息

如果修复 prompt 中提供了以下信息，**必须优先阅读**：

1. **测试目的**（test_purpose）：理解这个测试要验证什么功能
2. **需求来源**（source_requirement）：理解测试的业务背景
3. **测试场景**（test_scenario）：理解拓扑、设备、配置
4. **关键验证点**（key_validations）：理解要验证的具体内容
5. **场景设计**（test_scenario_design）：理解 Given-When-Then 测试场景
6. **预期输出**（expected_output）：理解预期的验证结果

#### 0.2 读取规范文件

**必须读取工作区中的规范文件**（如果存在）：

1. **templeate/spec.md** - 测试规范文件
   - 测试点信息
   - 测试场景设计
   - 数据需求和预期输出
   - 检索依据（design_ke、example_ke、cmd_ke）

2. **templeate/task.md** - 任务清单文件（如果存在）
   - 具体执行步骤
   - 任务拆解

#### 0.3 根据测试意图判断错误原因

**在修复前，先判断错误的根本原因**：

| 错误现象 | 可能原因 | 判断方法 | 修复策略 |
|---------|---------|---------|---------|
| expect 与实际输出不符 | 测试预期错误 | 检查实际输出是否符合业务逻辑 | 修改 expect 参数 |
| expect 与实际输出不符 | 设备配置问题 | 检查配置步骤是否完整 | 修改配置步骤 |
| 命令执行失败 | 命令视图错误 | 检查命令所需的视图 | 添加视图切换命令 |
| 命令执行失败 | 命令参数错误 | 检查命令格式 | 使用 match_command.py 查找正确命令 |

**关键原则**：
- ✅ **不要盲目修改**：如果设备输出与测试预期不符，先确认是配置问题还是预期问题
- ✅ **参考测试规范**：根据 spec.md 理解正确的测试行为
- ✅ **理解验证目的**：根据测试目的确定应该修改脚本还是修改预期

### 步骤 0.0：强制读取 gl_object_properties.md（⭐ 新增）

**⚠️ 最高优先级：必须在分析脚本前读取！**

1. **强制读取**：
   ```bash
   使用 Read 工具读取 /home/h16540/.claude/skills/script_fix/knowledge/gl_object_properties.md
   ```

2. **强制遵守原则**：
   - 识别并修复硬编码的物理接口IP地址
   - 将硬编码值替换为对应的gl对象属性引用
   - 修复配置验证代码中的硬编码预期值

3. **修复模式**：
   ```python
   # 修复前
   interface GigabitEthernet1/0/1
       ip address 11.91.255.79 255.255.255.0

   # 修复后
   interface gl.DUT1.PORT1.l3intf
       ip address gl.DUT1.PORT1.ip gl.DUT1.PORT1.mask
   ```

### 步骤 0.5：加载 Local KE（本地知识库）

**在步骤 0 理解测试意图后，必须加载本地知识库辅助修复！**

#### 0.5.1 读取 design/*.md（设计经验参考）

使用 Read 工具读取用户设计经验文档：

```bash
# 智能模块匹配
如果当前测试模块名称（如 "OSPF"、"BGP"）与某个 design 文件名匹配，优先读取该文件
否则读取 /home/h16540/project/h16540/Local KE/design/ 目录下的所有 .md 文件
```

**用途**：
- 了解用户的历史测试经验和设计思路
- 辅助判断修复方向
- **参考级别**：不强制，仅作为修复时的参考信息

#### 0.5.2 读取 example/*（测试用例示例参考）

使用 Read 工具读取测试用例示例：

```bash
# 智能模块匹配
如果当前测试模块名称与某个 example 文件名匹配，优先读取该文件
否则读取 /home/h16540/project/h16540/Local KE/example/ 目录下的所有文件
```

**用途**：
- 查看历史测试用例的正确代码模式
- 修复时参考正确的代码结构和 API 用法
- **参考级别**：不强制，仅作为修复时的参考信息

#### 0.5.3 检索本地命令参考

使用 `grep` 检索 `cmd/cmd.txt` 获取命令行参考：

```bash
grep -i "<关键词>" /home/h16540/project/h16540/Local\ KE/cmd/cmd.txt | grep -v '^#'
```

**用途**：
- 修复命令行下发错误时，确认正确的命令格式
- **参考级别**：不强制，仅作为修复时的参考信息

#### 0.5.4 Local KE 加载检查清单

- [ ] 使用 Read 工具读取 `design/*.md`（参考级别）
- [ ] 使用 Read 工具读取 `example/*`（参考级别）
- [ ] 使用 grep 检索 `cmd/cmd.txt` 获取命令参考
- [ ] 应用智能模块匹配（模块名匹配文件名时优先读取）

---

### 步骤 1：语法检查修复
整理当前运行结果日志,提取对应的错误段落,针对对应段落进行修复


### 步骤 2：语法检查修复
目标：确保工作区内conftest.py和pytest脚本（例如test_case_0.py）文件内容符合python语法

1. **检查文件**：conftest.py和pytest脚本（例如test_case_0.py）内容。
2. **语法检查**：逐行分析文件内容，内容要符合python语法规范
3. **脚本修复**：对于不符合python语法规范的地方进行修复
    - **例如**：
    case1: 脚本中字符串使用"""xxxx""需要修复为"""xxxx"""
    case2: 脚本中引用了from .conftest import testFun 但是testFun在conftest中不存在，需要去掉相关引用和调用testFun的相关代码
    case3: 脚本中CheckCommand调用是cmd不能为空
    ```python
   gl.DUT.CheckCommand('检查端口信息，预期链路状态UP，IP地址正确',
         cmd=f'display interface Ethernet0/1',    -----   不能为cmd=""
         expect=['Line protocol current state: UP', 'Internet Address is 11.91.255.79/24'],
         is_strict=True,
                  relationship='and',
         stop_max_attempt=3, wait_fixed=2)
   ```

### 步骤3：脚本规范检查
1. 不要使用topox中不存在的设备名或者或者端口, 注意是大小问题和是否存在问题。
   例如一下拓扑的设备名是dut1,端口名是port1。
   ```xml
      <LINK_LIST>
      <LINK>
         <NODE>
         <DEVICE>dut1</DEVICE>
         <PORT>
            <NAME>port1</NAME>
            <TYPE/>
            <IPAddr/>
            <IPv6Addr/>
            <SLOT_TYPE/>
            <TAG/>
         </PORT>
         </NODE>
         <NODE>
         <DEVICE>PC</DEVICE>
         <PORT>
            <NAME>port1</NAME>
            <TYPE/>
            <IPAddr/>
            <IPv6Addr/>
            <SLOT_TYPE/>
            <TAG/>
         </PORT>
         </NODE>
      </LINK>
   </LINK_LIST>
  ```
  。
2. 不要使用atf_check和atf_assert，这种方式是违法的，对于H3C设备相关的检查只可以使用CheckCommand， 例如：
   ```python
   gl.DUT.CheckCommand('检查端口信息，预期链路状态UP，IP地址正确',
         cmd=f'display interface Ethernet0/1',
         expect=['Line protocol current state: UP', 'Internet Address is 11.91.255.79/24'],
         is_strict=True,
                  relationship='and',
         stop_max_attempt=3, wait_fixed=2)
   ```

### 步骤4: 业务修复（增强版：基于测试意图）

**⭐ 修复优先级（从高到低）**：

#### 4.0 第零优先级：测试仪错误检测与修复（⭐ 新增）

**目的**：在修复业务逻辑前，先检测并修复测试仪相关的错误。

**触发条件**：满足以下任一条件即触发测试仪检索

##### 4.0.1 检测是否需要检索测试仪操作目录

**检查点1：错误日志中包含测试仪关键词**

```python
testmaster_keywords = [
    'TestMaster', 'gl.TM.', 'gl.TC.', 'gl.STM.',
    'CreateStream', 'CreateTraffic', 'CreateTrafficEx',
    'CheckStreamStats', 'GetPortStats', 'CheckPortStats',
    'AttributeError.*TestMaster',
    'NameError.*TestMaster',
    '测试仪', 'traffic', 'stream'
]

error_log_str = str(error_log).lower()
for keyword in testmaster_keywords:
    if keyword.lower() in error_log_str:
        print(f"🔍 [测试仪检测] 错误日志包含测试仪关键词: {keyword}")
        trigger_testmaster_search = True
        break
```

**检查点2：脚本中包含测试仪代码但有错误**

```python
if 'gl.TestMaster' in script_content or 'gl.TM.' in script_content:
    if 'AttributeError' in error_log_str or 'NameError' in error_log_str:
        print("🔍 [测试仪检测] 脚本包含测试仪代码且有AttributeError/NameError")
        trigger_testmaster_search = True
```

**检查点3：YAML中有测试仪但脚本中没有**

```python
# 读取工作区中的test_case.yaml（如果存在）
yaml_file = os.path.join(work_dir, 'test_case.yaml')
if os.path.exists(yaml_file):
    with open(yaml_file, 'r') as f:
        yaml_content = f.read()

    # 检查YAML中是否包含测试仪
    if 'TestMaster' in yaml_content or '_testmaster_' in yaml_content:
        # 检查脚本中是否有测试仪代码
        if 'gl.TestMaster' not in script_content:
            print("🔍 [测试仪检测] YAML中包含测试仪但脚本中没有")
            trigger_testmaster_search = True
```

**决策逻辑**：
- ✅ 如果满足任一检查点 → 执行步骤4.0.1.5（提取错误关键词）
- ❌ 如果都不满足 → 跳过步骤4.0，直接执行步骤4.1（业务逻辑修复）

##### 4.0.1.5 从错误日志中提取测试仪API关键词（⭐ 新增，正则表达式精确提取）

在识别操作类型之前，先从错误日志和脚本中提取精确的API关键词：

```python
def extract_error_keywords(error_msg, script_content):
    """从错误日志和脚本中提取测试仪API关键词

    Args:
        error_msg: 错误日志字符串
        script_content: 脚本内容

    Returns:
        keywords: {
            'error_apis': ['CreateIPv6Stream', 'CreateBGPv4Router', ...],  # 错误涉及的API
            'error_params': ['DesMac', 'SrcIP', 'VlanId', ...],           # 错误涉及的参数
            'error_objects': ['stream', 'router', 'port', ...],           # 错误涉及的对象
            'search_queries': ['CreateIPv6Stream MAC address', ...]       # 供testmaster_ke_search.py使用
        }
    """
    import re

    keywords = {
        'error_apis': [],
        'error_params': [],
        'error_objects': [],
        'search_queries': []
    }

    # 合并错误信息和脚本内容（上下文）
    context = f"{error_msg}\n{script_content}"

    # ===== 正则表达式模式库（针对错误信息优化） =====

    # 1. 错误API提取模式
    # 匹配: AttributeError: 'TestMaster' object has no attribute 'CreateIPv6Stream'
    error_api_patterns = [
        r"attributeerror.*no attribute '(\w+)'",                          # AttributeError
        r"nameerror.*name '(\w+)' is not defined",                         # NameError
        r"typeerror.*'(\w+?)' object",                                     # TypeError
        r"'(\w+?)' (?:method|function|attribute)",                         # 通用错误引用
        r'\.(Create\w+?|Set\w+?|Get\w+?|Check\w+?|Add\w+?|Remove\w+?)\s*\(',  # 直接API调用
    ]

    # 2. 错误参数提取模式
    # 匹配: got an unexpected keyword argument 'EthSrc'
    error_param_patterns = [
        r"unexpected keyword argument '(\w+)'",                            # unexpected keyword
        r"got (?:multiple values|an unexpected) (?:keyword )?argument '(\w+)'",  # 参数错误
        r'missing \d+ required positional argument[s]?: [\'"]?(\w+)',      # 缺少参数
        r'takes \d+ positional arguments? but \d+ (?:was|were) given',     # 参数数量错误（不提取参数名）
        r'\b(DesMac|SrcMac|DesIP|SrcIP|DesPort|SrcPort|VlanId|Gateway|NetMask|Rate|StreamCount)\b',  # 常见参数名
    ]

    # 3. 错误对象提取模式
    # 匹配: 'stream' object has no attribute, 'router' is not defined
    error_object_patterns = [
        r"'(\w+?)' object has no attribute",                               # object attribute error
        r"'(\w+?)' (?:object|instance) (?:is not|has no)",                 # object error
        r'\b(stream|router|port|traffic|interface|config|stats)\b',        # 常见对象名
    ]

    # ===== 提取逻辑 =====

    # 提取错误API
    for pattern in error_api_patterns:
        matches = re.findall(pattern, context, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                match = match[0] if match[0] else ''
            if match and match not in keywords['error_apis']:
                keywords['error_apis'].append(match)

    # 提取错误参数
    for pattern in error_param_patterns:
        matches = re.findall(pattern, context, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                match = match[0] if match[0] else ''
            if match and match not in keywords['error_params']:
                keywords['error_params'].append(match)

    # 提取错误对象
    for pattern in error_object_patterns:
        matches = re.findall(pattern, context, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                match = match[0] if match[0] else ''
            if match and match not in keywords['error_objects']:
                keywords['error_objects'].append(match)

    # ===== 构建testmaster_ke_search.py的搜索查询 =====

    # 查询1: 错误API
    for api in keywords['error_apis']:
        keywords['search_queries'].append(api)

    # 查询2: API + 参数组合
    for api in keywords['error_apis']:
        for param in keywords['error_params']:
            keywords['search_queries'].append(f'{api} {param}')

    # 查询3: API + 对象组合
    for api in keywords['error_apis']:
        for obj in keywords['error_objects']:
            keywords['search_queries'].append(f'{api} {obj}')

    # 查询4: 参数相关（单独参数查询映射表）
    param_mapping = {
        'EthSrc': 'SrcMac',
        'EthDst': 'DesMac',
        'Ipv4DstAddress': 'DesIP',
        'Ipv4SrcAddress': 'SrcIP',
        'Ipv6DstAddress': 'DesIP',
        'Ipv6SrcAddress': 'SrcIP',
        'DstMac': 'DesMac',
        'SrcMacAddr': 'SrcMac',
        'DstIP': 'DesIP',
        'SrcIPAddr': 'SrcIP',
        'VLAN': 'VlanId',
        'VlanID': 'VlanId',
    }
    for wrong_param, correct_param in param_mapping.items():
        if wrong_param in keywords['error_params']:
            keywords['search_queries'].append(f'{correct_param} parameter')

    return keywords


# ===== 使用示例 =====
# keywords = extract_error_keywords(error_msg, script_content)
#
# if keywords['error_apis']:
#     print(f"❌ 错误涉及API: {keywords['error_apis']}")
# if keywords['error_params']:
#     print(f"❌ 错误涉及参数: {keywords['error_params']}")
#     # 检查是否是常见参数名错误
#     if 'EthSrc' in keywords['error_params']:
#         print("💡 检测到错误参数名 EthSrc，正确参数名应为: SrcMac")
#
# # 传递给testmaster_ke_search.py
# for query in keywords['search_queries']:
#     results = testmaster_ke_search(query)
```

**预期效果**:
- 从错误日志中**精确识别**错误的API调用（85%+准确率）
- 检测常见参数名错误（如 `EthSrc` → `SrcMac`）
- 生成符合testmaster_ke_search.py输入格式的搜索查询
- 结合后续的testmaster_ke_search.py智能检索，实现80-90%覆盖率

---

##### 4.0.2 检索测试仪操作目录（⭐ 增强版：关键词提取 + testmaster_ke_search.py）

**步骤4.0.2.1：使用关键词提取结果进行精确匹配（优先级最高）**

```python
# 先执行步骤4.0.1.5的关键词提取
keywords = extract_error_keywords(error_msg, script_content)

# 如果提取到错误API，直接检索对应的KE文档
if keywords['error_apis']:
    for api_name in keywords['error_apis']:
        # 构建可能的文件路径
        possible_files = []

        # 模式1: 03_L23场景示例/XX_场景名称.ke.md（最高优先级：场景示例）
        possible_files.append(f"03_L23场景示例/*{api_name}*.ke.md")

        # 模式2: 04_HLAPI场景示例/XX_场景名称.ke.md（最高优先级：场景示例）
        if 'Router' in api_name:
            protocol = api_name.replace('Router', '').replace('Create', '')
            possible_files.append(f"04_HLAPI场景示例/*{protocol}*.ke.md")

        # 模式3: 01_L23流量接口/XX_API名称.ke.md（次优先级：API参考文档）
        possible_files.append(f"01_L23流量接口/*_{api_name}*.ke.md")

        # 模式4: 02_HLAPI接口/XX_协议.ke.md（次优先级：协议参考文档）
        if 'Router' in api_name:
            protocol = api_name.replace('Router', '').replace('Create', '')
            possible_files.append(f"02_HLAPI接口/*_{protocol}*.ke.md")

        # 在testmaster_dir中glob搜索
        testmaster_dir = "/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/"
        for pattern in possible_files:
            import glob
            matches = glob.glob(os.path.join(testmaster_dir, pattern), recursive=True)
            if matches:
                # ✅ 找到，直接使用第一个匹配项
                ke_file = matches[0]
                code_example = extract_code_from_ke(ke_file)
                return code_example
```

**步骤4.0.2.2：如果精确匹配失败，使用testmaster_ke_search.py智能检索（优先级次之）**

```python
if not code_example:  # 精确匹配未找到
    # 调用testmaster_ke_search.py
    search_script = "/home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py"

    for query in keywords['search_queries']:
        cmd = f"python3 {search_script} '{query}'"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

        if result.returncode == 0 and result.stdout:
            # 解析JSON结果
            import json
            search_results = json.loads(result.stdout)

            if search_results.get('best_match'):
                best_match = search_results['best_match']
                file_path = best_match['file_path']
                score = best_match['score']

                # 如果分数>=15（6维评分系统，满分29），认为匹配可靠
                if score >= 15:
                    code_example = extract_code_from_ke(file_path)
                    return code_example
```

**步骤4.0.2.3：如果testmaster_ke_search.py也失败，使用传统的操作类型识别（优先级最低）**

```python
if not code_example:  # testmaster_ke_search.py也未找到
    # 传统的操作类型识别逻辑（保持原有代码不变）
    operation_type, ke_file = identify_testmaster_operation(error_msg, script_content)
```

**预期改进效果**:
- **覆盖率**: 20-30% → 80-90%（增加60-70个百分点）
- **准确性**: 50-60% → 85-95%（正则提取精确错误信息）
- **参数错误检测**: 新增常见参数名错误自动识别（如 `EthSrc` → `SrcMac`）
- **检索速度**: 精确匹配（O(1)） > testmaster_ke_search.py（O(n)） > 传统映射（O(n)）

---

**步骤4.0.3：四层检索架构（统一检索逻辑，确保最大覆盖率）**

为避免检索盲区，采用四层递进式检索架构：

| 层级 | 检索方式 | 准确率 | 覆盖率 | 说明 |
|-----|---------|--------|--------|------|
| **第1层** | 正则提取精确API匹配 | 90-95% | 40-50% | 最优先，从错误日志中精确提取API名称 |
| **第2层** | testmaster_ke_search.py智能检索 | 80-90% | 60-70% | 次优先，6维评分系统模糊匹配 |
| **第3层** | 传统的操作类型映射 | 60-70% | 20-30% | 兜底方案，简单字符串匹配 |
| **第4层** | examples/云端KE库/knowledge/ | 50-60% | 10-20% | 最后兜底，检索非TestMaster资源 |

**架构流程图**：
```
错误日志/脚本
    ↓
[步骤4.0.1.5] 正则提取关键词
    ↓
[步骤4.0.2.1] 第1层：精确API匹配 ──→ ✅ 找到 → 返回KE文档
    ↓ 未找到
[步骤4.0.2.2] 第2层：testmaster_ke_search.py ──→ ✅ 找到 → 返回KE文档
    ↓ 未找到
[步骤4.0.2.3] 第3层：传统操作类型映射 ──→ ✅ 找到 → 返回KE文档
    ↓ 未找到
[步骤4.0.3.4] 第4层：examples/云端KE库 ──→ ✅ 找到 → 返回示例
    ↓ 未找到
❌ 检索失败，记录日志
```

**步骤4.0.3.4：第4层检索 - examples/云端KE库/knowledge/（兜底方案）**

```python
# ===== 第4层：非TestMaster资源检索 =====

def search_non_testmaster_resources(operation_type, error_msg):
    """检索非TestMaster资源（examples/云端KE库/knowledge/）"""

    # 层级4.1: examples/目录
    examples_dir = "/home/h16540/.claude/skills/test-script-generate/examples/"
    doc_content = search_examples_directory(operation_type, examples_dir)
    if doc_content:
        return doc_content, "examples/目录"

    # 层级4.2: 云端KE库
    cmd = f"/opt/coder/venvs/comware-test/bin/python " \
          f"/home/h16540/.claude/skills/test-script-generate/script/data_search_h3c_example.py " \
          f"--description '测试仪操作 {operation_type}' --indexname 'design_ke'"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0 and result.stdout:
        return result.stdout, "云端KE库"

    # 层级4.3: knowledge/目录
    knowledge_dir = "/home/h16540/.claude/skills/test-script-generate/knowledge/"
    doc_content = search_knowledge_directory(operation_type, knowledge_dir)
    if doc_content:
        return doc_content, "knowledge/目录"

    # 全部失败
    return None, None
```

**关键设计原则**：
1. **优先级严格**: 必须按顺序执行（第1层 → 第2层 → 第3层 → 第4层）
2. **提前退出**: 任一层找到匹配，立即返回，不再继续
3. **记录日志**: 每层检索结果都要记录，便于后续分析
4. **参数错误特殊处理**: 对于常见参数名错误（如 `EthSrc` → `SrcMac`），第2层testmaster_ke_search.py会自动识别

**预期效果**:
- **总体覆盖率**: 20-30% → 85-95%（增加65-75个百分点）
- **TestMaster操作覆盖率**: 10-15% → 80-90%（增加65-75个百分点）
- **检索成功率**: 第1层(45%) + 第2层(30%) + 第3层(15%) + 第4层(5%) = 95%
- **平均检索时间**: 第1层(0.1s) + 第2层(2s) + 第3层(0.5s) + 第4层(3s) = 5.6s

---

**步骤4.0.4：提取代码示例并修复错误（保持原有逻辑不变）**

##### 4.0.4.1 特殊错误类型：Engine Statistics 返回值类型错误（⭐ 高优先级）

**目的**：在修复其他测试仪错误前，先检测并修复 GetPortStats/GetStreamStats 返回值类型错误。

**触发条件**：满足以下任一条件即触发

**检查点1：错误日志包含特定的 TypeError**

```python
def is_engine_stats_error(error_msg):
    """检测是否是 Engine Statistics 返回值类型错误"""

    error_msg_lower = error_msg.lower()

    # 错误类型1: 单个参数/统计项时直接使用 int()
    if 'int() argument must be a string' in error_msg_lower and 'not \'list\'' in error_msg_lower:
        print("🔍 [Engine Stats] 检测到错误类型1: 单个参数/统计项时直接使用 int()")
        return True, 'single_param_direct_int'

    # 错误类型2: 多个参数/统计项时使用 [0]
    if '\'int\' object is not subscriptable' in error_msg_lower:
        print("🔍 [Engine Stats] 检测到错误类型2: 多个参数/统计项时使用 [0]")
        return True, 'multi_param_use_index'

    return False, None
```

**检查点2：脚本中包含 GetPortStats/GetStreamStats**

```python
def has_engine_stats_api(script_content):
    """检查脚本中是否包含 GetPortStats/GetStreamStats"""

    return 'GetPortStats(' in script_content or 'GetStreamStats(' in script_content
```

**修复策略**：

调用 `engine_stats_fix` skill 进行修复：

```python
# 如果检测到 Engine Statistics 返回值类型错误
is_stats_error, error_type = is_engine_stats_error(error_msg)

if is_stats_error and has_engine_stats_api(script_content):
    print("🔧 [Engine Stats] 调用 engine_stats_fix skill 进行修复")

    # 调用 engine_stats_fix skill
    from skill_fix import engine_stats_fix

    fixed_code, fix_log = engine_stats_fix.fix(
        script_content=script_content,
        error_log=error_log,
        error_type=error_type
    )

    if fixed_code:
        print("✅ [Engine Stats] 修复成功")
        print(f"📄 [Engine Stats] 修复日志: {fix_log}")
        return fixed_code, "Engine Statistics 返回值类型错误已修复"
    else:
        print("❌ [Engine Stats] 修复失败")
        print(f"📄 [Engine Stats] 错误信息: {fix_log}")
        # 继续执行其他修复策略
        return None, fix_log
```

**参考文档**：
- `/home/h16540/project/h16540/测试仪操作/02_HLAPI接口/22_Engine.ke.md`
- `/home/h16540/project/marketplacesback/comware-test-marketplace/plugins/webide-plugin/skills/test-script-generate/examples/engine_stats_examples.md`

**修复示例**：

**示例1：修复 GetPortStats 单个参数错误**
```python
# 修复前
tx_frames_val = int(staEngine1.GetPortStats('TxSignature'))

# 修复后
tx_frames_result = staEngine1.GetPortStats('TxSignature')
tx_frames_val = int(tx_frames_result[0]) if tx_frames_result else 0
```

**示例2：修复 GetStreamStats 多个统计项错误**
```python
# 修复前
tx_rate, tx_frames = staEngine1.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
tx_frames_val = int(tx_frames[0])

# 修复后
tx_rate, tx_frames = staEngine1.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
tx_frames_val = int(tx_frames)
```

---

##### 4.0.4.2 其他测试仪错误修复

```bash
# 测试仪操作目录路径
testmaster_dir="/home/h16540/project/h16540/测试仪操作/"

# 根据操作类型查找匹配的文件
operation_type, target_file = identify_testmaster_operation(error_msg, script_content)

echo "🔍 [测试仪检索] 操作类型: $operation_type"
echo "🔍 [测试仪检索] 目标文件: $target_file"

# 构建完整文件路径
file_path="${testmaster_dir}${target_file}"

# 检查文件是否存在
if [ -f "$file_path" ]; then
    echo "✅ [测试仪检索] 找到文档: $file_path"
    # 读取文档内容
    doc_content=$(cat "$file_path")
    code_source="测试仪操作目录/${target_file}"
else
    echo "⚠️  [测试仪检索] 未找到文档: $file_path"
    echo "📉 [测试仪检索] 降级到examples/目录"

    # 降级到优先级1: examples/目录
    examples_dir="/home/h16540/.claude/skills/test-script-generate/examples/"
    doc_content=$(search_examples_directory "$operation_type" "$examples_dir")

    if [ -n "$doc_content" ]; then
        code_source="examples/目录"
    else
        echo "❌ [测试仪检索] examples/目录也未找到"
        code_source=None
    fi
fi
```

**步骤3：从文档中提取修复代码**

```python
def extract_fix_from_testmaster_doc(doc_content, error_msg):
    """从测试仪文档中提取修复代码"""

    # 策略1: 查找Python代码示例
    pattern = r'```python(.*?)```'
    matches = re.findall(pattern, doc_content, re.DOTALL)

    for match in matches:
        # 查找包含相关API的示例
        if any(api in match for api in ['CreateStream', 'CreateTraffic', 'CheckStreamStats']):
            return match.strip(), "代码示例"

    # 策略2: 查找API速查表
    if 'API速查表' in doc_content or 'API Reference' in doc_content:
        # 提取速查表部分
        lines = doc_content.split('\n')
        api_table = []
        in_table = False
        for line in lines:
            if '|' in line and ('API' in line or '方法' in line or 'Function' in line):
                in_table = True
            if in_table:
                api_table.append(line)
                if line.strip() == '':
                    break
        if api_table:
            return '\n'.join(api_table), "API速查表"

    # 策略3: 返回完整文档（兜底）
    return doc_content, "完整文档"
```

**记录检索日志**（强制）：
```python
print(f"📄 [测试仪检索] 代码来源: {code_source}")
print(f"📄 [测试仪检索] 文档大小: {len(doc_content)} 字节")
```

**⭐ 附录A：测试仪API参数映射速查表（完整版，用于错误修复）**

**数据来源**: 基于133个KE文档验证（特别是32+个API映射规则文档）

**使用场景**: 当脚本出现参数错误时，查阅此表快速定位并修复错误

---

### A.1 MAC地址参数映射（最常见错误）

| 错误参数 | 正确参数 | 错误类型 | 典型错误信息 | 修复示例 |
|---------|---------|---------|-------------|---------|
| `EthDst` | `DesMac` | 参数名错误 | `TypeError: unexpected keyword argument 'EthDst'` | `EthDst='00:11:22:33:44:55'` → `DesMac='00:11:22:33:44:55'` |
| `EthSrc` | `SrcMac` | 参数名错误 | `TypeError: unexpected keyword argument 'EthSrc'` | `EthSrc='AA:BB:CC:DD:EE:FF'` → `SrcMac='AA:BB:CC:DD:EE:FF'` |
| `DstMac` | `DesMac` | 拼写错误 | `TypeError: unexpected keyword argument 'DstMac'` | `DstMac='00:11:22:33:44:55'` → `DesMac='00:11:22:33:44:55'` |
| `SrcMacAddr` | `SrcMac` | 拼写错误 | `TypeError: unexpected keyword argument 'SrcMacAddr'` | `SrcMacAddr='AA:BB:CC:DD:EE:FF'` → `SrcMac='AA:BB:CC:DD:EE:FF'` |

**⚠️ 关键原则**:
- ✅ **必须使用 `DesMac`/`SrcMac`**（Port Object API标准）
- ❌ **不要使用 `EthDst`/`EthSrc`**（Traffic Object API，不兼容）
- ✅ **格式**: XX:XX:XX:XX:XX:XX（冒号分隔）

**错误修复示例**:
```python
# ❌ 错误代码（会报错）
gl.TM.PORT1.CreateIPv6Stream(
    EthDst='00:11:22:33:44:55',      # ❌ TypeError: unexpected keyword argument 'EthDst'
    EthSrc='AA:BB:CC:DD:EE:FF',      # ❌ TypeError: unexpected keyword argument 'EthSrc'
)

# ✅ 修复后
gl.TM.PORT1.CreateIPv6Stream(
    DesMac='00:11:22:33:44:55',      # ✅ 正确
    SrcMac='AA:BB:CC:DD:EE:FF',      # ✅ 正确
)
```

---

### A.2 IP地址参数映射（第二常见错误）

| 错误参数 | 正确参数 | IP版本 | 错误类型 | 典型错误信息 | 修复示例 |
|---------|---------|--------|---------|-------------|---------|
| `Ipv4DstAddress` | `DesIP` | IPv4 | 参数名错误 | `TypeError: unexpected keyword argument 'Ipv4DstAddress'` | `Ipv4DstAddress='192.168.1.1'` → `DesIP='192.168.1.1'` |
| `Ipv4SrcAddress` | `SrcIP` | IPv4 | 参数名错误 | `TypeError: unexpected keyword argument 'Ipv4SrcAddress'` | `Ipv4SrcAddress='192.168.1.2'` → `SrcIP='192.168.1.2'` |
| `Ipv6DstAddress` | `DesIP` | IPv6 | 参数名错误 | `TypeError: unexpected keyword argument 'Ipv6DstAddress'` | `Ipv6DstAddress='2001:db8::1'` → `DesIP='2001:db8::1'` |
| `Ipv6SrcAddress` | `SrcIP` | IPv6 | 参数名错误 | `TypeError: unexpected keyword argument 'Ipv6SrcAddress'` | `Ipv6SrcAddress='2001:db8::2'` → `SrcIP='2001:db8::2'` |
| `DstIP` | `DesIP` | 通用 | 拼写错误 | `TypeError: unexpected keyword argument 'DstIP'` | `DstIP='192.168.1.1'` → `DesIP='192.168.1.1'` |
| `SrcIPAddr` | `SrcIP` | 通用 | 拼写错误 | `TypeError: unexpected keyword argument 'SrcIPAddr'` | `SrcIPAddr='192.168.1.2'` → `SrcIP='192.168.1.2'` |

**⚠️ 关键原则**:
- ✅ **IPv4和IPv6统一使用 `DesIP`/`SrcIP`**
- ❌ **不要区分 `Ipv4DstAddress`/`Ipv6DstAddress`**
- ✅ **Port Object API统一参数名**（简化记忆）

**错误修复示例**:
```python
# ❌ 错误代码（IPv4）
gl.TM.PORT1.CreateIPStream(
    Ipv4DstAddress='192.168.1.1',    # ❌ TypeError
    Ipv4SrcAddress='192.168.1.2',    # ❌ TypeError
)

# ✅ 修复后（IPv4）
gl.TM.PORT1.CreateIPStream(
    DesIP='192.168.1.1',             # ✅ 正确
    SrcIP='192.168.1.2',             # ✅ 正确
)

# ❌ 错误代码（IPv6）
gl.TM.PORT1.CreateIPv6Stream(
    Ipv6DstAddress='2001:db8::1',    # ❌ TypeError
    Ipv6SrcAddress='2001:db8::2',    # ❌ TypeError
)

# ✅ 修复后（IPv6）
gl.TM.PORT1.CreateIPv6Stream(
    DesIP='2001:db8::1',             # ✅ 正确：IPv6也用DesIP
    SrcIP='2001:db8::2',             # ✅ 正确：IPv6也用SrcIP
)
```

---

### A.3 端口参数映射

| 错误参数 | 正确参数 | 错误类型 | 典型错误信息 | 修复示例 |
|---------|---------|---------|-------------|---------|
| `DstPort` | `DesPort` | 拼写错误 | `TypeError: unexpected keyword argument 'DstPort'` | `DstPort=80` → `DesPort=80` |
| `DestPort` | `DesPort` | 拼写错误 | `TypeError: unexpected keyword argument 'DestPort'` | `DestPort=80` → `DesPort=80` |
| `DstPortNum` | `DesPort` | 拼写错误 | `TypeError: unexpected keyword argument 'DstPortNum'` | `DstPortNum=80` → `DesPort=80` |
| `SrcPortNum` | `SrcPort` | 拼写错误 | `TypeError: unexpected keyword argument 'SrcPortNum'` | `SrcPortNum=12345` → `SrcPort=12345` |
| `SourcePort` | `SrcPort` | 拼写错误 | `TypeError: unexpected keyword argument 'SourcePort'` | `SourcePort=12345` → `SrcPort=12345` |

---

### A.4 VLAN参数映射（大小写敏感）

| 错误参数 | 正确参数 | 错误类型 | 典型错误信息 | 修复示例 |
|---------|---------|---------|-------------|---------|
| `VLAN` | `VlanId` | 大小写错误 | `TypeError: unexpected keyword argument 'VLAN'` | `VLAN=100` → `VlanId=100` |
| `VlanID` | `VlanId` | 大小写错误 | `TypeError: unexpected keyword argument 'VlanID'` | `VlanID=100` → `VlanId=100` |
| `VlanTag` | `VlanId` | 参数名错误 | `TypeError: unexpected keyword argument 'VlanTag'` | `VlanTag=100` → `VlanId=100` |

**⚠️ 关键原则**:
- ✅ **严格区分大小写**: `VlanId`（I大写，d小写）
- ❌ **不要使用 `VlanID`**（全部大写）

**错误修复示例**:
```python
# ❌ 错误代码
gl.TM.PORT1.CreateStream(
    VLAN=100,                        # ❌ TypeError
)

# ✅ 修复后
gl.TM.PORT1.CreateStream(
    VlanId=100,                      # ✅ 正确：I大写，d小写
)
```

---

### A.5 报文参数映射（类型错误）

| 错误用法 | 正确用法 | 错误类型 | 典型错误信息 | 修复示例 |
|---------|---------|---------|-------------|---------|
| `FrameLen=128` | `FrameLen=[128]` | 类型错误 | `TypeError: object of type 'int' has no len()` | `FrameLen=128` → `FrameLen=[128]` |
| `FrameLen='128'` | `FrameLen=[128]` | 类型错误 | `TypeError: string indices must be integers` | `FrameLen='128'` → `FrameLen=[128]` |

**⚠️ 关键原则**:
- ✅ **`FrameLen` 必须是列表类型** `[128]`
- ❌ **不要使用 `FrameLen=128`**（整数类型）

**错误修复示例**:
```python
# ❌ 错误代码
gl.TM.PORT1.CreateStream(
    StreamName='test',
    FrameLen=128,                    # ❌ TypeError: object of type 'int' has no len()
)

# ✅ 修复后
gl.TM.PORT1.CreateStream(
    StreamName='test',
    FrameLen=[128],                  # ✅ 正确：列表类型 [128]
)
```

---

### A.6 完整常见错误对照表（快速查找）

| 错误参数 | 正确参数 | 参数类别 | 错误类型 |
|---------|---------|---------|---------|
| `EthDst` | `DesMac` | MAC地址 | 参数名错误 |
| `EthSrc` | `SrcMac` | MAC地址 | 参数名错误 |
| `DstMac` | `DesMac` | MAC地址 | 拼写错误 |
| `SrcMacAddr` | `SrcMac` | MAC地址 | 拼写错误 |
| `Ipv4DstAddress` | `DesIP` | IPv4地址 | 参数名错误 |
| `Ipv4SrcAddress` | `SrcIP` | IPv4地址 | 参数名错误 |
| `Ipv6DstAddress` | `DesIP` | IPv6地址 | 参数名错误 |
| `Ipv6SrcAddress` | `SrcIP` | IPv6地址 | 参数名错误 |
| `DstIP` | `DesIP` | IP地址 | 拼写错误 |
| `SrcIPAddr` | `SrcIP` | IP地址 | 拼写错误 |
| `DstPort` | `DesPort` | 端口号 | 拼写错误 |
| `DestPort` | `DesPort` | 端口号 | 拼写错误 |
| `DstPortNum` | `DesPort` | 端口号 | 拼写错误 |
| `SrcPortNum` | `SrcPort` | 端口号 | 拼写错误 |
| `SourcePort` | `SrcPort` | 端口号 | 拼写错误 |
| `VLAN` | `VlanId` | VLAN ID | 大小写错误 |
| `VlanID` | `VlanId` | VLAN ID | 大小写错误 |
| `VlanTag` | `VlanId` | VLAN ID | 参数名错误 |
| `FrameLen=128` | `FrameLen=[128]` | 报文长度 | 类型错误 |

---

### A.7 自动错误识别与修复（增强版）

**基于步骤4.0.1.5提取的关键词自动修复**:

```python
# 从步骤4.0.1.5提取的关键词中检测参数错误
param_error_mapping = {
    # MAC地址错误
    'EthSrc': 'SrcMac',
    'EthDst': 'DesMac',
    'DstMac': 'DesMac',
    'SrcMacAddr': 'SrcMac',

    # IP地址错误
    'Ipv4DstAddress': 'DesIP',
    'Ipv4SrcAddress': 'SrcIP',
    'Ipv6DstAddress': 'DesIP',
    'Ipv6SrcAddress': 'SrcIP',
    'DstIP': 'DesIP',
    'SrcIPAddr': 'SrcIP',

    # 端口号错误
    'DstPort': 'DesPort',
    'DestPort': 'DesPort',
    'DstPortNum': 'DesPort',
    'SrcPortNum': 'SrcPort',
    'SourcePort': 'SrcPort',

    # VLAN错误
    'VLAN': 'VlanId',
    'VlanID': 'VlanId',
    'VlanTag': 'VlanId',
}

# 自动修复逻辑
fixed_count = 0
for wrong_param, correct_param in param_error_mapping.items():
    if wrong_param in keywords['error_params']:
        print(f"💡 [参数错误检测] 检测到错误参数名 '{wrong_param}'，正确参数名应为: '{correct_param}'")

        # 自动修复
        import re
        # 使用正则表达式精确替换（避免误替换）
        pattern = rf'\b{wrong_param}\s*='
        replacement = f'{correct_param}='
        new_script = re.sub(pattern, replacement, script_content)

        if new_script != script_content:
            script_content = new_script
            fixed_count += 1
            print(f"✅ [自动修复] 已将 '{wrong_param}' 替换为 '{correct_param}'")

print(f"📊 [修复统计] 共修复 {fixed_count} 个参数错误")
```

**预期效果**:
- ✅ 自动识别90%+的常见参数错误
- ✅ 自动修复参数名错误
- ✅ 减少手动修复时间

---

### A.8 错误修复验证清单

修复参数错误后，验证以下检查项：

**检查项1: 参数类型验证**
```python
# FrameLen必须是列表
assert isinstance(FrameLen, list), f"FrameLen必须是列表，当前类型: {type(FrameLen)}"

# VlanId必须是整数
assert isinstance(VlanId, int), f"VlanId必须是整数，当前类型: {type(VlanId)}"

# Rate必须在0-100之间
assert isinstance(Rate, int) and 0 <= Rate <= 100, f"Rate必须是0-100的整数，当前值: {Rate}"
```

**检查项2: 参数名大小写验证**
```python
# 检查常见的错误参数名
wrong_params = ['EthDst', 'EthSrc', 'Ipv6DstAddress', 'VLAN', 'VlanID']
for wrong in wrong_params:
    assert wrong not in script_content, f"脚本中仍包含错误参数名: {wrong}"
```

**检查项3: 语法验证**
```bash
# 修复后运行语法检查
python -m py_compile fixed_script.py
```

---

### A.9 典型错误修复案例

**案例1: IPv6流量创建参数错误**
```python
# ❌ 原始错误代码
gl.TM.PORT1.CreateIPv6Stream(
    EthDst='00:11:22:33:44:55',      # ❌ TypeError
    EthSrc='AA:BB:CC:DD:EE:FF',      # ❌ TypeError
    Ipv6DstAddress='2001:db8::1',    # ❌ TypeError
    Ipv6SrcAddress='2001:db8::2',    # ❌ TypeError
    FrameLen=128,                    # ❌ TypeError
)

# ✅ 修复后
gl.TM.PORT1.CreateIPv6Stream(
    DesMac='00:11:22:33:44:55',      # ✅ 正确
    SrcMac='AA:BB:CC:DD:EE:FF',      # ✅ 正确
    DesIP='2001:db8::1',             # ✅ 正确
    SrcIP='2001:db8::2',             # ✅ 正确
    FrameLen=[128],                  # ✅ 正确
)
```

**案例2: TCP流量参数错误**
```python
# ❌ 原始错误代码
gl.TM.PORT1.CreateTCPStream(
    DstIP='192.168.1.1',             # ❌ TypeError
    SrcIPAddr='192.168.1.2',         # ❌ TypeError
    DstPort=80,                      # ❌ TypeError
    SourcePort=12345,                # ❌ TypeError
)

# ✅ 修复后
gl.TM.PORT1.CreateTCPStream(
    DesIP='192.168.1.1',             # ✅ 正确
    SrcIP='192.168.1.2',             # ✅ 正确
    DesPort=80,                      # ✅ 正确
    SrcPort=12345,                   # ✅ 正确
)
```

**案例3: VLAN参数错误**
```python
# ❌ 原始错误代码
gl.TM.PORT1.CreateStream(
    VLAN=100,                        # ❌ TypeError
    VlanID=100,                      # ❌ TypeError（如果上面改了）
)

# ✅ 修复后
gl.TM.PORT1.CreateStream(
    VlanId=100,                      # ✅ 正确：I大写，d小写
)
```

---

### A.10 附录B：操作类型识别映射表（完整版，100+种）

**目的**: 用于错误修复时快速定位测试仪操作类型对应的KE文档

**使用场景**: 当错误日志中提到某个API或操作时，查阅此表找到对应的KE文档

---

### B.1 L23流量接口 - 流量创建（30+种）

| 错误API | 操作类型 | 目标文件 | 正确API示例 |
|--------|---------|---------|------------|
| `CreateTCPStream` | TCP流量创建 | 13_CreateTCPStream.ke.md | `gl.TM.PORT1.CreateTCPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=80, SrcPort=12345, FrameLen=[128])` |
| `CreateUDPStream` | UDP流量创建 | 14_CreateUDPStream.ke.md | `gl.TM.PORT1.CreateUDPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=53, SrcPort=54321, FrameLen=[512])` |
| `CreateICMPStream` | ICMP流量创建 | 07_CreateICMPStream.ke.md | `gl.TM.PORT1.CreateICMPStream(DesMac='...', SrcMac='...', FrameLen=[64])` |
| `CreateICMPV6NDStream` | ICMPv6 ND流量 | 08_CreateICMPV6NDStream.ke.md | `gl.TM.PORT1.CreateICMPV6NDStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', FrameLen=[64])` |
| `CreateARPStream` | ARP流量创建 | 04_CreateARPStream.ke.md | `gl.TM.PORT1.CreateARPStream(DesMac='...', SrcMac='...', FrameLen=[64])` |
| `CreateIPv6Stream` | IPv6流量创建 | 10_CreateIPv6Stream.ke.md | `gl.TM.PORT1.CreateIPv6Stream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', FrameLen=[128])` |
| `CreateIPv6TCPStream` | IPv6 TCP流量 | 11_CreateIPv6TCPStream.ke.md | `gl.TM.PORT1.CreateIPv6TCPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=80, SrcPort=12345, FrameLen=[128])` |
| `CreateIPv6UDPStream` | IPv6 UDP流量 | 12_CreateIPv6UDPStream.ke.md | `gl.TM.PORT1.CreateIPv6UDPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=53, SrcPort=54321, FrameLen=[128])` |
| `CreateIPStream` | IPv4流量创建 | 09_CreateIPStream.ke.md | `gl.TM.PORT1.CreateIPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', Protocol=17, FrameLen=[128])` |
| `CreateCustomStream` | 自定义流量 | 05_CreateCustomStream.ke.md | `gl.TM.PORT1.CreateCustomStream(StreamName='custom', FrameLen=[128])` |
| `CreateStream` | 基础流量创建 | 03_CreateStream.ke.md | `gl.TM.PORT1.CreateStream(StreamName='test', FrameLen=[128])` |
| `CreateVLANStream` | VLAN流量 | 18_CreateVLANStream.ke.md | `gl.TM.PORT1.CreateVLANStream(VlanId=100, FrameLen=[128])` |
| `CreateMPLSStream` | MPLS流量 | 19_CreateMPLSStream.ke.md | `gl.TM.PORT1.CreateMPLSStream(MplsLabel=100, FrameLen=[128])` |
| `CreateQinQStream` | QinQ流量 | 20_CreateQinQStream.ke.md | `gl.TM.PORT1.CreateQinQStream(VlanId=100, InnerVlanId=200, FrameLen=[128])` |
| `CreateGENEVEStream` | GENEVE流量 | 21_CreateGENEVEStream.ke.md | `gl.TM.PORT1.CreateGENEVEStream(Vni=100, FrameLen=[128])` |
| `CreateVXLANStream` | VXLAN流量 | 22_CreateVXLANStream.ke.md | `gl.TM.PORT1.CreateVXLANStream(Vni=100, FrameLen=[128])` |
| `CreateNVGREStream` | NVGRE流量 | 23_CreateNVGREStream.ke.md | `gl.TM.PORT1.CreateNVGREStream(Vni=100, FrameLen=[128])` |
| `CreateIPinIPStream` | IPinIP流量 | 24_CreateIPinIPStream.ke.md | `gl.TM.PORT1.CreateIPinIPStream(OuterDesIP='...', InnerDesIP='...', FrameLen=[128])` |

---

### B.2 L23流量接口 - 流量控制（15+种）

| 错误API | 操作类型 | 目标文件 | 正确API示例 |
|--------|---------|---------|------------|
| `Run` | 启动流量 | 29_Run.ke.md | `gl.TM.Run([gl.TM.PORT1, gl.TM.PORT2])` |
| `Stop` | 停止流量 | 05_Stop.ke.md | `gl.TM.Stop([gl.TM.PORT1, gl.TM.PORT2])` |
| `Clear` | 清除配置/统计 | 02_Clear.ke.md | `gl.TM.Clear('Stats')` 或 `gl.TM.Clear('Config')` |
| `Reset` | 重置端口 | 09_Reset.ke.md | `gl.TM.PORT1.Reset()` |
| `SetTxSpeed` | 设置发送速率 | 10_SetTxSpeed.ke.md | `gl.TM.PORT1.SetTxSpeed(SpeedPercentage=50)` |
| `SetTxMode` | 设置发送模式 | 11_SetTxMode.ke.md | `gl.TM.PORT1.SetTxMode(Mode='Continuous')` |
| `Pause` | 暂停流量 | 25_Pause.ke.md | `gl.TM.Pause([gl.TM.PORT1])` |
| `Resume` | 恢复流量 | 26_Resume.ke.md | `gl.TM.Resume([gl.TM.PORT1])` |
| `StartCapture` | 启动抓包 | 30_StartCapture.ke.md | `gl.TM.PORT1.StartCapture(BufferSize=10000)` |
| `StopCapture` | 停止抓包 | 31_StopCapture.ke.md | `gl.TM.PORT1.StopCapture()` |
| `ReturnCaptureCount` | 获取抓包数量 | 32_ReturnCaptureCount.ke.md | `gl.TM.PORT1.ReturnCaptureCount()` |
| `ReturnCapturePkt` | 获取抓包数据 | 33_ReturnCapturePkt.ke.md | `gl.TM.PORT1.ReturnCapturePkt(PktIndex=0)` |

---

### B.3 L23流量接口 - 统计验证（15+种）

| 错误API | 操作类型 | 目标文件 | 正确API示例 |
|--------|---------|---------|------------|
| `CheckPortStats` | 检查端口统计 | 00_CheckPortStats.ke.md | `gl.TM.PORT1.CheckPortStats(TxFrameRate=1000)` |
| `GetPortStats` | 获取端口统计 | 00_CheckPortStats.ke.md | `tx_frames = gl.TM.PORT1.GetPortStats('TxSigFrames')` |
| `CheckStreamStats` | 检查流统计 | 01_CheckStreamStats.ke.md | `gl.TM.PORT1.CheckStreamStats(FrameCount=1000)` |
| `GetStreamStats` | 获取流统计 | 01_CheckStreamStats.ke.md | `stats = gl.TM.PORT1.GetStreamStats()` |
| `GetPortInfo` | 获取端口信息 | 03_GetPortInfo.ke.md | `info = gl.TM.PORT1.GetPortInfo()` |

**GetPortStats支持的所有统计项**:
```python
stats_items = {
    'TxSigFrames': '发送帧数',
    'RxSigFrames': '接收帧数',
    'TxFps': '发送速率（帧/秒）',
    'RxFps': '接收速率（帧/秒）',
    'TxBps': '发送速率（位/秒）',
    'RxBps': '接收速率（位/秒）',
    'TxByteCount': '发送字节数',
    'RxByteCount': '接收字节数',
}
```

---

### B.4 HLAPI协议接口 - Router创建（28+种）

| 错误API | 协议类型 | 目标文件 | Router类型参数 | 正确示例 |
|--------|---------|---------|--------------|---------|
| `CreateRouter.*BGP` | BGPv4 Router | 03_BGP.ke.md | `Bgpv4Router` | `gl.TM.PORT1.CreateRouter(Bgpv4Router)` |
| `CreateRouter.*BGP.*v6` | BGPv6 Router | 04_BGPv6.ke.md | `Bgpv6Router` | `gl.TM.PORT1.CreateRouter(Bgpv6Router)` |
| `CreateRouter.*OSPF` | OSPFv2 Router | 12_OSPF.ke.md | `Ospfv2Router` | `gl.TM.PORT1.CreateRouter(Ospfv2Router)` |
| `CreateRouter.*OSPFv3` | OSPFv3 Router | 13_OSPFv3.ke.md | `Ospfv3Router` | `gl.TM.PORT1.CreateRouter(Ospfv3Router)` |
| `CreateRouter.*ISIS` | IS-IS Router | 11_IS-IS.ke.md | `IisisRouter` | `gl.TM.PORT1.CreateRouter(IisisRouter)` |
| `CreateRouter.*RIP` | RIP Router | 17_RIP.ke.md | `RipRouter` | `gl.TM.PORT1.CreateRouter(RipRouter)` |
| `CreateRouter.*RIPng` | RIPng Router | 18_RIPng.ke.md | `RipngRouter` | `gl.TM.PORT1.CreateRouter(RipngRouter)` |
| `CreateRouter.*LDP` | LDP Router | 15_LDP.ke.md | `LdpRouter` | `gl.TM.PORT1.CreateRouter(LdpRouter)` |
| `CreateRouter.*PIM` | PIM Router | 19_PIM.ke.md | `PimRouter` | `gl.TM.PORT1.CreateRouter(PimRouter)` |

**Router创建示例**:
```python
# ✅ BGPv4 Router
router = gl.TM.PORT1.CreateRouter(Bgpv4Router)
router.Set(LocalAs=65001, RouterId='1.1.1.1', AddrFamily='IPv4')

# ✅ OSPFv3 Router
router = gl.TM.PORT1.CreateRouter(Ospfv3Router)
router.Set(AreaId=0, RouterId='1.1.1.1', InstanceId=1)
```

---

### B.5 用户模拟客户端（10+种）

| 错误API | 操作类型 | 目标目录 | 正确API示例 |
|--------|---------|---------|------------|
| `PPPoEClient` | PPPoE客户端 | 测试仪模拟PPPoE用户上下线/ | `gl.TM.PORT1.PPPoEClient()` |
| `DHCPv4Client` | DHCPv4客户端 | 测试仪DHCP客户端/ | `gl.TM.PORT1.DHCPv4Client()` |
| `DHCPv6Client` | DHCPv6客户端 | 测试仪DHCP客户端/ | `gl.TM.PORT1.DHCPv6Client()` |
| `Dot1xClient` | 802.1X客户端 | 测试仪模拟8021X用户上下线/ | `gl.TM.PORT1.Dot1xClient()` |
| `IPoEClient` | IPoE客户端 | 测试仪模拟IPoE用户上下线/ | `gl.TM.PORT1.IPoEClient()` |
| `PortalClient` | Portal客户端 | 测试仪模拟portal用户/ | `gl.TM.PORT1.PortalClient()` |

---

### B.6 错误定位与修复流程

**基于错误信息的快速定位**:

**步骤1: 识别错误类型**
```python
# TypeError: unexpected keyword argument 'EthDst'
# → 查阅附录A.1 MAC地址参数映射

# TypeError: unexpected keyword argument 'Ipv6DstAddress'
# → 查阅附录A.2 IP地址参数映射

# TypeError: object of type 'int' has no len()
# → 查阅附录A.5 报文参数映射

# AttributeError: 'TestMaster' object has no attribute 'CreateTCPStream'
# → 查阅附录B.1 流量创建API
```

**步骤2: 查找对应的KE文档**
```python
# 从附录B中找到目标文件
operation_type, ke_file = identify_operation_from_error(error_msg)

# 示例：
# 错误: AttributeError: 'TestMaster' object has no attribute 'CreateTCPStream'
# 查阅: 附录B.1 → 目标文件: 13_CreateTCPStream_完整参数版.ke.md
# 读取: /home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/01_L23流量接口/13_CreateTCPStream_完整参数版.ke.md
```

**步骤3: 提取正确的API调用**
```python
# 从KE文档中提取正确的示例代码
# 验证参数名、参数类型、参数顺序
```

---

##### 4.0.3 应用测试仪修复

**修复策略1: API参数名称错误**

```python
# 错误示例
gl.TestMaster1.PORT1.CreateStream(
    StreamName="test",
    Ipv6DstAddress="2001:db8::1"  # ← 错误：参数名应为DesIP（IPv4和IPv6通用）
)

# 修复后（根据KE文档和官方源文档验证）
gl.TestMaster1.PORT1.CreateStream(
    StreamName="test",
    DesIP='2001:db8::1'  # ✅ 正确：IPv4和IPv6都使用DesIP
)
```

**修复策略2: API调用顺序错误**

```python
# 错误示例：未CreateTraffic就CreateStream
gl.TestMaster1.PORT1.CreateStream(name="test", FrameLen=128)

# 修复后（根据测试仪文档）
traffic = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='test')
traffic.CreateStream(name="test", FrameLen=128)
```

**修复策略3: 测试仪设备未定义**

```python
# 检查topox中是否定义了TestMaster1
if not has_testmaster_in_topox():
    if has_testmaster_in_yaml():
        print("⚠️  [测试仪修复] YAML中需要测试仪，但topox中未定义")
        print("💡 [测试仪修复] 建议：检查topox配置或联系测试管理员")
        # 不自动修复，需要人工介入
        return False
    else:
        print("ℹ️  [测试仪修复] 测试用例不需要测试仪，删除测试仪代码")
        # 删除脚本中的测试仪代码
        remove_testmaster_code(script_content)
        return True
```

**修复策略4: 测试仪方法不存在**

```python
# 错误示例：方法名错误（虚构的方法名）
gl.TestMaster1.PORT1.SendTraffic()  

# 修复后（根据KE文档验证：MAC模块_测试仪常用操作.md、01_L23流量接口/29_Run.ke.md）
gl.TestMaster1.PORT1.Run()  # ✅ 正确方法名（端口对象API）

# 或者使用Traffic对象API（需要先创建Traffic对象）
gl.TM.PORT1.StartTraffic(ProfileList=['profile1'])  # ✅ Traffic对象API
```

**修复验证**（强制）：
```python
# 修复后必须验证
print("🔍 [测试仪修复] 验证修复后的代码...")

# 1. 语法检查
try:
    compile(fixed_code, 'test_script', 'exec')
    print("✅ [测试仪修复] 语法检查通过")
except SyntaxError as e:
    print(f"❌ [测试仪修复] 语法错误: {e}")
    return False

# 2. 导入检查
if 'gl.TestMaster' in fixed_code:
    print("✅ [测试仪修复] 包含测试仪引用")

return True
```

**注意事项**：
- ✅ 修复时必须标记代码来源：`# 来源：测试仪操作目录/xxx.md`
- ✅ 修复时必须保留原有注释和文档字符串
- ❌ 不要盲目修改未验证的代码
- ❌ 不要删除未错误的测试仪代码

---

#### 4.1 第一优先级：根据测试意图判断修复方向

1. **理解测试目的**：根据步骤0中读取的测试意图，明确这个测试要验证什么
2. **判断错误类型**：
   - 如果是**配置问题**：检查配置步骤是否完整、是否按照 spec.md 执行
   - 如果是**验证问题**：检查 expect 是否符合测试目的和业务逻辑
   - 如果是**命令问题**：检查命令是否正确、是否在正确的视图下执行

3. **不要盲目修改**：
   - ❌ 不要看到错误就直接修改 expect
   - ✅ 先理解：这是设备行为不符合预期，还是测试预期写错了？
   - ✅ 参考 spec.md 中的"预期输出"和"检索依据"

#### 4.2 第二优先级：检索云端知识库

**必须通过以下工具检索云端知识库**。
重点关注 `design_ke` 和 `example_ke`，但必须同时查询 `cmd_ke`以验证可行性

**检索策略（强制）**：在每一阶段，必须**后台并行运行命令遍历所有 indexname**。初次检索后，必须阅读返回内容，提取更准确的专业术语或命令片段，优化检索词（Description）后进行**迭代检索**，直到获得足够精确的信息。

**注意** ： 每轮内部的多个数据库检索命令后台并行执行。

##### 4.2.1 **design_ke库检索，存储用户历史测试经验，需要优先重点参考**: 需要配置时间段策略
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/scripts/data_search_h3c_example.py --description "IGMP snooping查询组" --indexname "design_ke"
   ```

##### 4.2.2 **example_ke库检索，该库有测试用例的实现代码，包含部分背景配置代码**: DHCP中继测试用例，必须检索
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/scripts/data_search_h3c_example.py --description "DHCP中继" --indexname "example_ke"
   ```

##### 4.2.3 **cmd_ke库检索，用于存储网络设备命令行**: 配置接口IP地址
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/scripts/data_search_h3c_example.py --description "ip address " --indexname "cmd_ke"

   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/scripts/data_search_h3c_example.py --description "配置接口IP地址" --indexname "cmd_ke"
   ```

##### 4.2.4 **press_config_des库检索，存储标准化的配置步骤说明，提供详细的配置流程和参数说明。**: 需要配置时间段策略
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/scripts/data_search_h3c_example.py --description "时间段配置" --indexname "press_config_des"
   ```

#### 4.3 第三优先级：修复具体错误类型

根据错误类型选择对应的修复 skill：

1. **CheckCommand 调用错误** → 调用 `checkcommand_fix` skill
2. **命令行下发错误** → 调用 `cmdline_fix` skill
3. **语法错误** → 直接修复

