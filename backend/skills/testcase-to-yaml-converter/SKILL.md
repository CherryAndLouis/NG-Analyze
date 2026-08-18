---
name: testcase-to-yaml-converter
description: 将testCase.json + testCase.md转换为符合example.yaml标准的YAML文件。支持3轮迭代、cmd_ke检索、完整日志记录。
---

# 测试用例转YAML转换器

## 目标
将自然语言描述的测试用例（testCase.json + testCase.md）转换为格式化的YAML文件，便于后续AI生成可执行脚本。

**核心原则**：
- 每个testCase.json只生成**一个**YAML文件
- 只基于testCase.json中的**第一个测试用例**生成YAML
- 即使testCase.json包含20个测试用例，也只处理第一个

## 工作流程

**核心规则（所有轮次必须遵守）**：
1. 所有rounds的YAML文件必须生成到 `rounds/` 目录
2. 不要直接生成到 `.yaml_audit/` 目录
3. 使用相对路径 `rounds/yaml_round_N.yaml` 进行Write操作
4. **说明**：test_script_generator.py会自动从rounds/复制YAML文件到.yaml_audit/

**⭐ 设备名称映射规则（重要，必须遵守）**：
- **目的**：确保生成的YAML文件与topo-generator生成的topox文件一致
- **问题**：如果设备名称不一致，会导致后续脚本生成失败
- **解决方案**：在步骤1.5中应用设备名称映射规则
- **映射规则**：
  - `TESTER` → `TestMaster1`
  - `TestMaster` → `TestMaster1`
  - `RTx` → `DUTx`
  - `"Port 1"` → `PORT1`（端口名称标准化）
- **应用范围**：所有YAML字段中的设备引用（devices, interface_connectivity, schema, tasks, teardown）
- **详细规则**：见步骤1.5

### 前置检查
1. **检查工作目录**
   - 使用 Glob 或 Bash 检查工作区
   - 确认 testCase.json 存在
   - 确认 testCase.md 存在
   - **重要：获取当前工作目录的绝对路径**
   ```python
   import os
   # 获取当前工作目录的绝对路径（保留原始大小写）
   CWD = os.getcwd()
   ROUNDS_DIR = os.path.join(CWD, "rounds")
   # 记住：所有后续操作都使用 ROUNDS_DIR 作为绝对路径
   ```

2. **路径处理（重要！）**
   - 使用绝对路径，避免路径嵌套问题
   - 所有输出文件必须放在当前工作区根目录
   - ⭐ 必须使用 os.getcwd() 获取原始路径，不要使用 os.path.normpath() 等可能改变大小写的函数
   - ⥮ 输入：`/home/user/project/test_case_dir/`
   - ⥮ 输出：`/home/user/project/test_case_dir/test_case.yaml`（在工作区根目录）
   - ❌ 错误：`/home/user/project/test_case_dir/project/test_case_dir/test_case.yaml`（嵌套路径）
   - 正确：`/home/user/project/test_case_dir/test_case.yaml`（工作区根目录）
   - 记忆规则：使用 `Write` 工具时，只写文件名，不要包含路径前缀
   - ⭐ rounds目录路径：始终使用 `os.path.join(CWD, "rounds")` 而不是相对路径 `"rounds"`

3. **参考模板**
   - **完整示例**: [examples/full_example.yaml](examples/full_example.yaml)
   - 该文件展示正确的 YAML 结构和格式
   - 包含 schema、tasks、verify 字段的完整示例

---
### 步骤0.0：强制读取 gl_object_properties.md（⭐ 新增）

**⚠️ 最高优先级：必须在开始任何工作前读取！**

1. **强制读取**：
   ```bash
   使用 Read 工具读取 /home/h16540/.claude/skills/testcase-to-yaml-converter/knowledge/gl_object_properties.md
   ```

2. **强制遵守原则**：
   - YAML文件中的接口引用必须使用gl对象属性
   - 物理接口使用 `{gl.DUTx.PORTx.intf}` 格式
   - 物理接口IP使用 `{gl.DUTx.PORTx.ip}` 格式
   - 严禁在YAML中硬编码物理接口名称和IP地址

3. **YAML中的正确格式**：
   ```yaml
   schema:
     parameters:
       interface_name:
         type: string
         required: true
         description: "DUT1的PORT1接口"
         default: "{gl.DUT1.PORT1.intf}"  # ✅ 正确

   test_background:
     interface_connectivity:
       - device: "DUT1"
         interface: "{gl.DUT1.PORT1.l3intf}"  # ✅ 正确
         peer_device: "DUT2"
         peer_interface: "{gl.DUT2.PORT1.l3intf}"
   ```

4. **设备名称映射**：
   - 在生成YAML前，先应用设备名称映射（见步骤1.5）
   - RT1 → DUT1, RT2 → DUT2
   - TESTER → TestMaster1

---

### 步骤0：初始化工作目录（防止路径问题）

**目的**：在开始任何操作前，获取并保存当前工作目录的绝对路径，确保所有后续操作使用相同的路径。

```python
import os

# 获取当前工作目录（保留原始大小写）
CWD = os.getcwd()

# 创建rounds目录（使用绝对路径，避免创建额外的父目录）
ROUNDS_DIR = os.path.join(CWD, "rounds")
os.makedirs(ROUNDS_DIR, exist_ok=True)

# 记录到全局变量，供后续使用
# 注意：所有后续操作都使用 CWD 和 ROUNDS_DIR
print(f"工作目录: {CWD}")
print(f"Rounds目录: {ROUNDS_DIR}")
```

**重要规则**：
- 必须使用 `os.getcwd()` 而不是 `os.path.normpath()` 或 `os.path.realpath()`
- 后续所有bash命令使用 `$ROUNDS_DIR` 而不是相对路径 `"rounds"`
- Write工具使用相对路径 `rounds/file` 是安全的（Write工具保持原始路径）

---

### 步骤1：读取并解析测试用例

#### 1.1 读取文件

```bash
# 使用Read工具读取
Read: testCase.json
Read: testCase.md
```

**读取后的处理规则**：
- 提取testCase.json中的**第一个测试用例**（通常是test_cases[0]或第一个元素）
- ❌ 不要尝试为所有测试用例生成YAML（会导致处理时间过长）
- ❌ 不要生成多个YAML文件
- 只生成一个test_case.yaml文件，基于第一个测试用例

#### 1.2 提取关键信息

当 testCase.json 包含多个测试用例时：
- 只生成第一个测试用例（通常是TC001）的YAML
- ❌ 不要为所有测试用例生成YAML（会导致处理时间过长）

从 testCase.json 的**第一个测试用例**中提取：
- `id`: 测试用例ID（通常是TC001）
- `description`: 测试用例描述
- `L6_name`: L6规格名称
- `test_background`: 测试背景（拓扑、接口、基础配置）
- `steps`: 测试步骤列表

每个步骤包含：
- `action`: 操作描述（可能包含"命令："）
- `expected`: 预期结果（文本描述）
- `expected_textfsm`: 结构化验证信息（可选，格式见下方）

⭐ expected_textfsm字段说明：

**格式定义**:
```json
{
  "verification_type": "textfsm_structured",  // 验证类型
  "display_checks": [
    {
      "cmd": "display ospfv3 abr-summary",     // 验证命令
      "format_type": "key_value",             // 输出格式类型（可选）: "key_value" | "table"
      "expect_structure": [...]               // 期望包含的结构化字段（支持多种格式，见下方）
    }
  ]
}
```

**字段含义**:
- `verification_type`: 验证类型，目前仅支持 "textfsm_structured"
- `display_checks`: display命令验证列表
- `cmd`: 验证命令（如 display ospfv3 abr-summary）
- `format_type`: 输出格式类型（可选）
  - `"key_value"`: 键值对格式（默认）
  - `"table"`: 表格格式
- `expect_structure`: 期望在命令输出中包含的字段（支持三种格式）
- `not_expect_structure`: 期望在命令输出中不包含的字段（支持两种格式）

**expect_structure 支持的三种格式**:

| 格式类型 | 示例 | 说明 |
|---------|------|------|
| 格式1: 数组字典 | `[{"Prefix": "FC00::/48"}, {"Area": "1"}]` | 键值对数组 |
| 格式2: 数组字符串 | `["Area: 0.0.0.1", "Prefix: FC00::/32"]` | 已格式化的字符串 |
| 格式3: _table格式 | `"_table(Router ID, Pri, State, 1.1.1.1, *, Full)"` | 表格结构，前N个为列名，后面为数据 |

**not_expect_structure 支持的两种格式**:

| 格式类型 | 示例 | 说明 |
|---------|------|------|
| 格式1: 数组字典 | `[{"Destination": "FC00::/48"}]` | 键值对数组 |
| 格式2: 数组字符串 | `["Destination: FC00::/48", "Type: E2"]` | 已格式化的字符串 |

**向后兼容规则**:
- 如果步骤中**不存在** `expected_textfsm` 字段，则只使用 `expected` 文本
- 如果步骤中**存在** `expected_textfsm` 字段，则优先使用其结构化信息
- `expected` 字段始终被读取，用于补充description和辅助说明

#### 1.3 提取技术关键词
使用以下策略提取关键词：
1. 从 `L6_name` 中提取
2. 从 `description` 中使用正则提取技术术语
3. 从 `steps` 中的 `action` 提取命令关键词
4. 优先级：技术术语 > 通用词

关键词示例：
- SRv6, BGP, OSPF, IS-IS
- segment-routing, traffic-engineering
- policy, locator, binding-sid

#### 1.4 提取命令列表
**目的**：从 testCase.md 中提取所有命令行，用于后续校验

**提取策略**：
1. **识别命令模式**：
   - 配置命令：包含 `system-view`、`interface`、`ospf` 等关键字
   - 验证命令：以 `display`、`show` 开头
   - 测试仪命令：以 `_testmaster_` 开头

2. **使用正则表达式提取**：
```python
import re

# 从 testCase.md 中提取命令
command_patterns = [
    r'display\s+[\w\s\-]+',  # display 命令
    r'show\s+[\w\s\-]+',      # show 命令
    r'(?:system-view\s*->\s*[\w\s\-]+)',  # 配置命令序列
]

commands = []
for pattern in command_patterns:
    matches = re.findall(pattern, test_case_md_content)
    commands.extend(matches)
```

3. **输出命令列表**：
```json
{
  "commands": [
    {
      "original": "display segment-routing ipv6 te policy name test_policy_1 verbose",
      "type": "display",
      "step": 3,
      "location": "TC001-步骤3"
    },
    {
      "original": "binding-sid ipv6 A1:1::1:1 color 100 end-point ipv6 3.3.3.3",
      "type": "config",
      "step": 1,
      "location": "TC001-步骤1"
    }
  ]
}
```

**保存到文件**：
```bash
Write: rounds/extracted_commands.json
```
**说明**：
- Write工具会自动在当前工作目录创建文件
- 不需要手动创建rounds目录，Write工具会自动处理
- 使用相对路径是安全的，因为Write工具保持原始路径大小写

---

### 步骤1.5：设备名称映射（⭐ 重要，确保与topox一致）

**目的**：确保YAML文件中的设备名称与topo-generator生成的topox文件一致。

**⭐ 设备名称映射规则**（必须遵守）：

| testCase.json中的设备名 | test_case.yaml中应使用 | default.topox中会生成 |
|----------------------|---------------------|---------------------|
| `TESTER` | `TestMaster1` | `TestMaster1` |
| `TestMaster` | `TestMaster1` | `TestMaster1` |
| `TestMaster1` | `TestMaster1` | `TestMaster1` |
| `TestMaster2` | `TestMaster2` | `TestMaster2` |
| `RT1` | `DUT1` | `DUT1` |
| `RT2` | `DUT2` | `DUT2` |
| `DUT` | `DUT` | `DUT` |

**⭐ 端口名称映射规则**：

| testCase.json中的端口名 | test_case.yaml中应使用 |
|---------------------|---------------------|
| `"Port 1"` | `PORT1` |
| `"Port 2"` | `PORT2` |
| `"port 1"` | `PORT1` |

**映射规则**：
1. 设备名：`TESTER → TestMaster1`，`RT1 → DUT1`
2. 端口名：去除空格 + 转大写（`"Port 1"` → `PORT1`）

**✅ 正确示例**：
```yaml
test_background:
  devices:
    - DUT
    - TestMaster1    # ✅ 使用映射后的名称

  interface_connectivity:
    - peer_device: "TestMaster1"
      peer_interface: "PORT1"  # ✅ 标准化端口名

schema:
  parameters:
    tester_port1:
      default: "{gl.TestMaster1.PORT1.intf}"  # ✅ 正确引用
```

**实施步骤**：
1. 识别testCase.json中的原始设备名
2. 应用上述映射规则
3. 在YAML的所有位置使用映射后的名称（devices、interface_connectivity、schema、tasks）

**⭐ 验证清单**（生成YAML后必须检查）：
- [ ] `TESTER` → `TestMaster1`
- [ ] `RT1` → `DUT1`
- [ ] `"Port 1"` → `PORT1`
- [ ] schema中的设备引用使用映射后的名称
- [ ] tasks中的device字段使用映射后的名称

**输出映射记录**：`rounds/device_name_mapping.json`

---

### 步骤1.6：命令预校验

**目的**：在生成YAML之前，快速校验testCase.md中的命令是否正确

**核心流程**：

#### 1.5.1 提取命令核心关键词

从完整命令中提取核心部分（去掉具体参数值）

**提取规则**：
- display命令：提取到第一个参数为止
  - 示例：`display segment-routing ipv6 te policy name test_policy_1 verbose`
  - 核心：`display segment-routing ipv6 te policy`
- 配置命令：只提取命令关键字
  - 示例：`binding-sid ipv6 A1:1::1:1 color 100`
  - 核心：`binding-sid ipv6`

#### 1.5.2 双源并发检索（本地 cmd.txt 优先）

**检索策略**：同时从cmd_ke库和本地cmd.txt检索命令

**关键要点**：
- ⭐ 本地 cmd.txt 路径：`/home/h16540/project/h16540/Local KE/cmd/cmd.txt`
- 优先使用本地 cmd.txt（适用于新增功能）
- Fallback 到 cmd_ke 库（适用于成熟功能）

**检索命令**：
```bash
# 使用双源检索脚本（推荐）
python script/dual_source_cmd_search.py \
  --description "display segment-routing ipv6 te policy" \
  --local-file "/home/h16540/project/h16540/Local KE/cmd/cmd.txt" \
  --output-dir "$ROUNDS_DIR"
```

**输出文件**：
- `rounds/cmd_verify_final.log`：最终选定的结果
- `rounds/cmd_verify_final_meta.json`：元信息（包含选择原因和来源）

#### 1.5.3 结果合并与参数级校验

**结果优先级**：
1. **本地 cmd.txt 优先**：如果 cmd.txt 中有该命令的描述，优先使用
2. **cmd_ke 库 fallback**：如果 cmd.txt 中没有该命令，使用 cmd_ke 库结果
3. **需人工确认**：两者都无结果

**参数级校验**：
- 从最终结果中提取标准命令语法
- 对比testCase.md中的命令与标准语法
- 逐个验证参数是否在允许列表中
- 区分参数名和参数值，识别非法参数
- 修正非法参数（删除不在允许列表中的参数）

**错误类型**：
- 非法参数（参数不在允许列表中）
- 多余关键字
- 缺少必需参数
- 参数顺序错误

**详细代码示例**: 参考 [examples/validation_examples.md](examples/validation_examples.md)

该文档包含：
- 提取命令核心关键词的完整实现
- 双源并发检索的并发执行代码
- 参数级校验的验证逻辑

#### 1.5.4 生成修正映射表

**输出文件**：`rounds/corrected_commands.json`

**关键字段**：
- `original`：原始命令
- `corrected`：修正后的命令
- `error_type`：错误类型（非法参数/多余关键字/缺少参数/参数顺序）
- `removed_params`：被删除的非法参数列表
- `added_params`：被添加的缺失参数列表
- `cmd_ke_reference`：cmd_ke 标准命令语法
- `allowed_params`：允许的参数列表

**输出格式示例**：
```json
{
  "test_case_id": "TC001",
  "total_commands": 15,
  "correct_commands": 12,
  "error_commands": 3,
  "corrections": [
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
}
```

#### 1.4 提取命令列表
**目的**：从 testCase.md 中提取所有命令行，用于后续校验

---

### 步骤1.5：TestMaster操作关键词提取（⭐ 增强版）

**目的**：从测试用例中全面提取测试仪操作关键词，为testmaster_ke_search.py提供搜索查询

#### 1.5.1 提取函数

```python
import re
import json

def extract_testmaster_keywords_from_testcase(test_case_json, test_case_md_content):
    """从测试用例中提取测试仪搜索关键词（增强版）

    Args:
        test_case_json: testCase.json解析后的Python字典
        test_case_md_content: testCase.md的文本内容

    Returns:
        dict: {
            'protocol_keywords': ['OSPF', 'BGP'],           # 协议名称
            'traffic_keywords': ['流量验证', '吞吐量测试'],    # 测试类型
            'api_keywords': ['CreateRouter', 'CreateStream'],    # API名称
            'search_queries': [                              # testmaster_ke_search.py搜索查询
                'OSPF Router CreateRouter',
                'BGP Router CreateRouter',
                '流量验证 CheckPortStats GetPortStats'
            ]
        }
    """

    keywords = {
        'protocol_keywords': [],
        'traffic_keywords': [],
        'api_keywords': [],
        'search_queries': []
    }

    # ===== 1. 从L6_name提取协议名称（精确匹配）=====
    l6_name = test_case_json.get('L6_name', '')

    # 协议名称映射表（28+种）
    protocol_mapping = {
        'BGP': 'BGP',
        'BGP+': 'BGP',
        'OSPF': 'OSPF',
        'OSPFv3': 'OSPFv3',
        'IS-IS': 'ISIS',
        'ISIS': 'ISIS',
        'RIP': 'RIP',
        'RIPng': 'RIPng',
        'Static': 'Static',
        'DHCPv4': 'DHCPv4',
        'DHCPv6': 'DHCPv6'
    }

    for full_name, short_name in protocol_mapping.items():
        if full_name in l6_name:
            keywords['protocol_keywords'].append(short_name)

    # ===== 2. 从description提取测试类型（正则匹配）=====
    description = test_case_json.get('description', '')

    traffic_test_patterns = [
        r'流量测试', r'吞吐量', r'throughput',
        r'发包', r'send packet', r'丢包率', r'packet loss',
        r'延迟', r'latency', r'统计', r'statistics'
    ]

    for pattern in traffic_test_patterns:
        if re.search(pattern, description, re.IGNORECASE):
            if '流量验证' not in keywords['traffic_keywords']:
                keywords['traffic_keywords'].append('流量验证')
            break

    # ===== 3. 从steps提取测试仪API（正则匹配）=====
    steps = test_case_json.get('steps', [])

    for step in steps:
        action = step.get('action', '')
        expected = step.get('expected', '')

        # 提取测试仪API关键词
        testmaster_api_patterns = [
            r'Create\w+Router',      # CreateRouter, CreateBGPv4Router
            r'Create\w+Stream',      # CreateStream, CreateTCPStream
            r'Create\w+Traffic',     # CreateTraffic, CreateTrafficEx
            r'Check\w+Stats',        # CheckPortStats, CheckStreamStats
            r'Get\w+Stats',          # GetPortStats, GetStreamStats
            r'\.Run\(',               # Run()
            r'\.Stop\(',              # Stop()
            r'Ospfv\d+Enable',       # Ospfv2Enable, Bgpv4SetSession
            r'DHCPv\d+Client',        # DHCPv4Client, DHCPv6Client
        ]

        for pattern in testmaster_api_patterns:
            matches = re.findall(pattern, action + ' ' + expected)
            keywords['api_keywords'].extend(matches)

    # 去重
    keywords['protocol_keywords'] = list(set(keywords['protocol_keywords']))
    keywords['traffic_keywords'] = list(set(keywords['traffic_keywords']))
    keywords['api_keywords'] = list(set(keywords['api_keywords']))

    # ===== 4. 构建testmaster_ke_search.py搜索查询（组合关键词）=====
    # 策略1：协议 + Router
    for protocol in keywords['protocol_keywords']:
        keywords['search_queries'].append(f"{protocol} Router CreateRouter")

    # 策略2：流量验证相关（组合多个API）
    if keywords['traffic_keywords']:
        if '流量验证' in keywords['traffic_keywords']:
            keywords['search_queries'].append('流量验证 CheckPortStats GetPortStats')
            keywords['search_queries'].append('流量验证 Run Stop')

        if '吞吐量测试' in keywords['traffic_keywords']:
            keywords['search_queries'].append('吞吐量测试 CheckPortStats')

    # 策略3：API直接搜索
    keywords['search_queries'].extend(keywords['api_keywords'])

    # 去重
    keywords['search_queries'] = list(set(keywords['search_queries']))

    return keywords

# ===== 使用示例 =====
# keywords = extract_testmaster_keywords_from_testcase(test_case_json, test_case_md_content)
# print(f"✅ 提取到 {len(keywords['search_queries'])} 个搜索查询")
```

#### 1.5.2 保存提取结果

**输出文件**: `rounds/testmaster_keywords.json`

```json
{
  "test_case_id": "TC001",
  "total_keywords": 15,
  "keywords": {
    "protocol_keywords": ["OSPF", "BGP"],
    "traffic_keywords": ["流量验证"],
    "api_keywords": ["CreateRouter", "CreateStream"],
    "search_queries": [
      "OSPF Router CreateRouter",
      "BGP Router CreateRouter",
      "流量验证 CheckPortStats GetPortStats",
      "CreateRouter",
      "CreateStream"
    ]
  }
}
```

#### 1.5.3 执行testmaster_ke_search.py智能检索

**基于提取的关键词，自动执行检索**：

```bash
# 创建日志目录
mkdir -p rounds/logs

# 读取提取的关键词
keywords_file="rounds/testmaster_keywords.json"

if [ -f "$keywords_file" ]; then
    # 提取search_queries
    search_queries=$(python -c "
import json
with open('$keywords_file', 'r') as f:
    data = json.load(f)
    print(' '.join(data['keywords']['search_queries']))
")

    echo "🔍 [testcase-to-yaml-converter] 提取到 $(echo $search_queries | wc -w) 个搜索查询"

    # 对每个查询执行testmaster_ke_search.py
    for query in $search_queries; do
        echo "🔍 搜索查询: $query"

        python /home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py \
          --description "$query" \
          --indexname "testmaster_ke" \
          --size 3 \
          > rounds/logs/testmaster_ke_${query}.log 2>&1 &
    done

    wait

    echo "✅ 检索完成，结果保存在 rounds/logs/"
else
    echo "⚠️  未找到testmaster_keywords.json，跳过智能检索"
fi
```

**预期效果**：
- ✅ 从8个固定关键词 → 50+个动态搜索查询
- ✅ 自动识别测试模块和测试类型
- ✅ 覆盖度：30-40% → 60-70%

---

#### 步骤1.6：从topox提取接口信息

**目的**：从topox文件中提取真实的物理接口信息，避免使用不存在的示例接口名

**问题背景**：
- ❌ 如果使用示例接口名（如 `10GE1/0/1`），脚本下发会失败，因为设备上不存在这个接口
- 应该使用topox中定义的真实接口，通过 `gl.RT1.PORT1.intf` 方式引用

#### 1.6.1 解析topox文件

从工作区的 default.topox 文件中提取每个设备的端口列表，生成设备端口映射关系。

**输出文件**：`rounds/topox_interfaces.json`

#### 1.6.2 判断接口类型

根据测试用例描述判断应该使用物理接口还是虚拟接口。

**判断标准**（按优先级）：

**标准1：检查是否明确指定虚拟接口类型**
- 如果包含 `LoopBack` → 使用虚拟接口 `LoopBack0`
- 如果包含 `Vlan-interface` → 使用虚拟接口 `Vlan-interface100`
- 如果包含 `Route-Aggregation` 或 `Bridge-Aggregation` → 使用虚拟接口

**标准2：检查是否为纯配置测试**
- 如果是纯配置、验证测试（不涉及流量、报文）→ 优先使用虚拟接口（如 `LoopBack0`）
- 虚拟接口在脚本中需要先创建

**标准3：默认使用物理接口**
- 如果以上标准都不满足 → 使用topox中的物理接口
- 优先使用第一个端口（通常是主要接口）

#### 1.6.3 生成接口参数

**物理接口参数**（从topox提取）：
```yaml
schema:
  parameters:
    interface_name:
      type: string
      required: true
      description: "DUT1的PORT1接口（从topox获取）"
      default: "{gl.DUT1.PORT1.intf}"
```

**虚拟接口参数**（明确指定）：
```yaml
schema:
  parameters:
    loopback_name:
      type: string
      required: true
      description: "Loopback接口名称"
      default: "LoopBack0"
```

**重要说明**：
- ⭐ **设备名称必须使用映射后的名称**（见步骤1.5）
  - ❌ 错误：`{gl.RT1.PORT1.intf}`（使用原始设备名）
  - ✅ 正确：`{gl.DUT1.PORT1.intf}`（使用映射后的设备名）
  - ❌ 错误：`{gl.TESTER.PORT1.intf}`（使用原始设备名）
  - ✅ 正确：`{gl.TestMaster1.PORT1.intf}`（使用映射后的设备名）
- 物理接口使用花括号占位符：`{gl.DUT1.PORT1.intf}`，在脚本中会被替换为实际的接口对象
- 虚拟接口直接使用名称：`LoopBack0`，在脚本中需要先创建虚拟接口

**详细示例**: 参考 [examples/interface_examples.md](examples/interface_examples.md)

该文档包含：
- 物理接口使用示例（英文代码 + 中文描述）
- 虚拟接口使用示例（英文代码 + 中文描述）
- 接口类型判断流程

---

### 步骤2：检索 cmd_ke（后台并发，增强）

#### 2.1 检索类型说明
**两类检索**：
1. **关键词检索**（用于生成YAML）
   - 检索技术术语和功能关键词
   - 示例：`SRv6`、`segment-routing`、`policy`

2. **命令完整检索**（用于验证修正）
   - 检索完整命令语法和参数
   - 示例：`display segment-routing ipv6 te policy verbose`
   - 目的：验证步骤1.5的预校验结果

#### 2.1.5 双检索系统架构（重要）

**两个独立的检索系统**：

1. **H3C 设备命令检索**（原有，保持不变）
   - 脚本: `data_search_h3c_example.py`
   - 索引: `cmd_ke`
   - 用途: 检索 H3C 设备命令（DUT 配置）
   - 示例: `display ospf peer`, `system-view`

2. **TestMaster 测试仪检索**（新增）
   - 脚本: `testmaster_ke_search.py`
   - 索引: `testmaster_ke`
   - 用途: 检索测试仪操作（TestMaster 配置）
   - 示例: `CreateRouter`, `Ospfv2Enable`, `CreateStream`

**自动选择逻辑**：
```
如果配置涉及 DUT（设备）→ 使用 data_search_h3c_example.py + cmd_ke
如果配置涉及测试仪（TM/TestMaster）→ 使用 testmaster_ke_search.py + testmaster_ke
```

**识别测试仪配置的关键词**：
- `TestMaster`, `TM`, `SMB`, `TC`
- `CreateRouter`, `CreateStream`, `CreateTraffic`
- `Ospfv2Enable`, `Bgpv4SetSession`, `DHCPv6Client`
- 测试仪相关的协议名称

#### 2.2 准备检索命令（⭐ 必须使用绝对路径）

**H3C 设备命令检索**（原有逻辑）：
```bash
# ⭐ 完整绝对路径（不要使用相对路径）
python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
  --description "display ospf peer" \
  --indexname "cmd_ke"
```

**TestMaster 测试仪检索**（⭐ 新增，必须执行）：
```bash
# ⭐ 完整绝对路径（不要使用相对路径）
python /home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py \
  --description "OSPF" \
  --indexname "testmaster_ke"
```

**命令完整检索**：
```bash
# 对步骤1.5中识别的命令进行完整检索（使用完整路径）
mkdir -p rounds/logs

python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
  --description "display segment-routing ipv6 te policy verbose" \
  --indexname "cmd_ke" \
  > rounds/logs/cmd_full_1.log 2>&1 &

python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
  --description "binding-sid ipv6 end-point color" \
  --indexname "cmd_ke" \
  > rounds/logs/cmd_full_2.log 2>&1 &

wait
```

#### 2.3 智能并发检索（⭐ 双系统 - 强制执行，不要跳过）

**⭐⭐⭐ 强制要求：必须执行以下bash命令，不要跳过！ ⭐⭐⭐**

**⭐ 完整的bash脚本（直接复制执行）**：

```bash
# 创建日志目录
mkdir -p rounds/logs

# 测试仪KE检索（如果需要）
if grep -qi "TestMaster\|CreateRouter\|CreateStream\|TM\.PORT\|Ospfv2Enable\|Bgpv4SetSession\|DHCPv6Client" testCase.md 2>/dev/null; then
  echo "🔍 检测到测试仪配置，开始检索测试仪KE..."

  python /home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py \
    --description "OSPF Router CreateRouter" --indexname "testmaster_ke" \
    > rounds/logs/testmaster_ke_ospf.log 2>&1 &

  python /home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py \
    --description "BGP Router CreateRouter" --indexname "testmaster_ke" \
    > rounds/logs/testmaster_ke_bgp.log 2>&1 &

  python /home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py \
    --description "CreateStream CreateTraffic" --indexname "testmaster_ke" \
    > rounds/logs/testmaster_ke_traffic.log 2>&1 &
fi

# H3C命令KE检索（如果需要）
if grep -qi "system-view\|display\|interface\|gl\.DUT\|ospf\|bgp\|vlan" testCase.md 2>/dev/null; then
  echo "🔍 检测到DUT配置，开始检索H3C命令KE..."

  python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
    --description "ospf" --indexname "cmd_ke" \
    > rounds/logs/cmd_ke_ospf.log 2>&1 &

  python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
    --description "display ospf peer" --indexname "cmd_ke" \
    > rounds/logs/cmd_ke_display.log 2>&1 &

  python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
    --description "interface ip address" --indexname "cmd_ke" \
    > rounds/logs/cmd_ke_interface.log 2>&1 &
fi

# 等待所有检索完成并查看结果
echo "⏳ 等待所有检索完成..."
wait

echo ""
echo "=================================="
echo "📊 检索结果汇总"
echo "=================================="

# 显示测试仪KE检索结果
if ls rounds/logs/testmaster_ke*.log 1> /dev/null 2>&1; then
  echo ""
  echo "=== 📟 测试仪KE检索结果 ==="
  for log in rounds/logs/testmaster_ke*.log; do
    echo "--- $(basename $log) ---"
    cat "$log" | head -50
  done
fi

# 显示H3C命令KE检索结果
if ls rounds/logs/cmd_ke*.log 1> /dev/null 2>&1; then
  echo ""
  echo "=== 🖥️  H3C命令KE检索结果 ==="
  for log in rounds/logs/cmd_ke*.log; do
    echo "--- $(basename $log) ---"
    cat "$log" | head -50
  done
fi

echo ""
echo "✅ 检索完成！请基于以上结果生成YAML"
```

#### 2.6 智能读取检索结果（⭐ 重要：避免API超限）

**⚠️ 问题背景**：
- 直接用Read工具读取大文件会导致API Error 400
- TC002失败案例：读取192KB文件时失败
- 解决方案：根据文件大小使用不同的读取策略

**⭐⭐⭐ 三级分级读取策略 ⭐⭐⭐**

**策略1：小文件（< 50KB）→ 完整读取**
```python
# 适用场景：简单的命令检索结果（5条以内命令）
Read(file_path='rounds/logs/cmd_ke_small.log')
```

**策略2：中等文件（50KB - 150KB）→ 读取前200行**
```python
# 适用场景：中等复杂度的检索结果（5-10条命令）
Bash(command="head -200 rounds/logs/cmd_ke_medium.log")
```

**策略3：大文件（≥ 150KB）→ 读取前100行 + 命令摘要**
```python
# 适用场景：复杂的检索结果（10条以上命令，如display命令）
Bash(command="""
echo '=== 前100行 ==='
head -100 rounds/logs/cmd_ke_large.log
echo ''
echo '=== 命令列表摘要 ==='
grep "'cmd':" rounds/logs/cmd_ke_large.log | head -20
""")
```

**⭐ 实施步骤**：

**步骤1：检查文件大小**
```python
# 检查所有日志文件的大小
Bash(command="""
cd rounds/logs
for log in *.log; do
  size=$(ls -lh "$log" | awk '{print $5}')
  echo "$log: $size"
done | sort -k2 -h
""")
```

**步骤2：根据大小选择读取策略**
```python
# 示例：读取所有cmd_ke日志文件
Bash(command="""
cd rounds/logs

# 小文件（< 50KB）：使用Read工具
for log in $(find . -name "cmd_ke*.log" -size -50k); do
  echo "=== 读取小文件: $(basename $log) ==="
  cat "$log"
  echo ""
done

# 中等文件（50KB - 150KB）：读取前200行
for log in $(find . -name "cmd_ke*.log" -size +50k -size -150k); do
  echo "=== 读取中等文件: $(basename $log) (前200行) ==="
  head -200 "$log"
  echo ""
done

# 大文件（≥ 150KB）：读取前100行 + 命令摘要
for log in $(find . -name "cmd_ke*.log" -size +150k); do
  echo "=== 读取大文件: $(basename $log) (前100行 + 摘要) ==="
  echo "前100行:"
  head -100 "$log"
  echo ""
  echo "命令列表:"
  grep "'cmd':" "$log" | head -20
  echo ""
done
""")
```

**为什么选择这些临界值？**
- **50KB**: 覆盖大部分简单命令的检索结果（5条 × 10KB/条）
- **150KB**: 安全边际，远低于192KB失败点（TC002案例）
- **前100行**: 通常包含前3-5条命令的完整说明（平均20-40KB/条）
- **前200行**: 适用于中等文件，获取更多命令信息
- **命令摘要**: 确保不遗漏任何重要命令

**⚠️ 注意事项**：
1. **不要**直接用Read工具读取大于50KB的文件
2. **不要**读取所有日志文件的完整内容（累计会超限）
3. **必须**优先读取命令摘要，了解有哪些命令可用
4. **必须**使用Bash工具的head命令限制输出大小
5. 如果关键命令信息被截断，使用grep针对性提取：
   ```bash
   grep -A 50 "'cmd': 'display isis peer'" rounds/logs/cmd_ke_isis.log
   ```

**识别测试仪配置的关键词**（自动判断）：
- `TestMaster`, `TM`, `SMB`, `TC`
- `CreateRouter`, `CreateStream`, `CreateTraffic`
- `Ospfv2Enable`, `Bgpv4SetSession`, `DHCPv6Client`

**⭐⭐⭐ 重要提示 ⭐⭐⭐**：
1. **必须执行上述bash脚本**，不要跳过！
2. 使用**完整绝对路径**，不要使用相对路径
3. 所有检索命令**并发执行**（后台运行）
4. 检索结果保存在 `rounds/logs/` 目录
5. **必须阅读检索结果**，基于检索结果生成YAML

**示例 1：纯 DUT 配置**
```bash
# 只使用 H3C 命令检索（完整路径）
python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
  --description "ospf" \
  --indexname "cmd_ke"
```

**示例 2：纯测试仪配置**
```bash
# 只使用测试仪 KE 检索（完整路径）
python /home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py \
  --description "OSPF" \
  --indexname "testmaster_ke"
```

**示例 3：混合配置（DUT + 测试仪）**
```bash
# 并发使用两个检索系统（完整路径）
python /home/h16540/project/.claude/skills/test-script-generate/script/data_search_h3c_example.py \
  --description "ospf" \
  --indexname "cmd_ke" \
  > rounds/logs/h3c.log 2>&1 &

python /home/h16540/.claude/skills/testcase-to-yaml-converter/script/testmaster_ke_search.py \
  --description "OSPF" \
  --indexname "testmaster_ke" \
  > rounds/logs/tm.log 2>&1 &

wait
```

#### 2.4 解析检索结果（增强）
**从检索日志中提取**：
- 命令示例
- 参数说明
- 使用场景
- **标准命令语法**（用于验证修正）

**关键词检索解析**（原有）：
- 提取功能说明
- 提取配置示例

**命令完整检索解析**：
- 提取标准命令语法
- 对比步骤1.5的预校验结果
- 验证修正是否正确
- 如果预校验有误，进行二次修正

**示例**：
```python
# 解析命令完整检索结果
cmd_full_result = parse_cmd_full_search("cmd_full_1.log")

# 提取标准语法
standard_syntax = cmd_full_result['syntax']
# "display segment-routing ipv6 te policy <policy-name> [verbose]"

# 对比预校验结果
pre_validated = "display segment-routing ipv6 te policy test_policy_1 verbose"
if pre_validated matches standard_syntax:
    # 预校验正确
    pass
else:
    # 预校验有误，进行二次修正
    corrected = apply_standard_syntax(pre_validated, standard_syntax)
```

---

### 步骤 2.X：YAML格式要求（必须遵守）

**目的**：确保生成的YAML文件格式正确，避免语法错误和结构混乱

**关键格式要求**：
1. **顶层键必须是英文**：`metadata:`, `schema:`, `test_background:`, `tasks:`, `teardown:`
2. **所有嵌套键必须是英文**：如 `topology:`, `devices:`, `interface:`, `ip:` 等
3. **不允许中文键名**：禁止使用 `测试背景:`, `拓扑网:`, `行为:` 等中文键名
4. **必须包含完整的YAML结构**：metadata, schema, test_background, tasks, teardown

**禁止事项**：
- ❌ 不要使用中文键名
- ❌ 不要混合中英文格式
- ❌ 不要省略必要的YAML结构
- ❌ 不要在顶层键之外添加孤立内容

**验证清单**（生成YAML后必须检查）：
- [ ] 所有顶层键都是英文
- [ ] 所有嵌套键都是英文
- [ ] 没有中文键名
- [ ] 包含所有必需的结构
- [ ] 没有孤立的文本行
- [ ] 文件可以直接用 yaml.safe_load() 解析

**详细示例和检查清单**: 参考 [examples/yaml_format_examples.md](examples/yaml_format_examples.md)

该文档包含：
- 正确的YAML结构示例（英文）
- 常见错误示例对比（英文）
- 键名语言检查清单

---

**步骤分类规则**：

testCase.json 中的每个 step 需要根据 action 字段类型进行分类：

1. **配置下发类** (action 包含 "配置下发")
   - YAML中生成: `action: send_cmd`
   - 必须包含: verify 字段
   - 示例: "步骤1【配置下发】: 在DUT1上配置..."

2. **功能验证类** (action 包含 "功能验证")
   - YAML中生成: `action: wait` (带wait_fixed) + verify 字段列表
   - verify列表中包含所有验证点
   - 示例: "步骤2【功能验证】: 在DUT2上验证..."

3. **清理步骤** (action 包含 "清理" 或 "删除")
   - YAML中生成: teardown 段
   - 可选: verify 字段

**验证点合并规则**：

对于"功能验证类"步骤，需要将所有验证点合并到一个任务中：

**规则1: 合并原则**
- 所有的 display_checks 必须合并到一个 verify 列表中
- 所有的 ping/trace 等连通性验证必须放在 verify 列表中
- 使用单个 `action: wait` 任务 + verify 列表

**规则2: verify 列表顺序**
- 按照 testCase.json 中的顺序排列
- 先 protocol 状态，再 LSDB，再 路由表，再 FIB，最后连通性验证
- 每个验证点使用 `action: check_cmd`

**规则3: 不允许独立验证任务**
- ❌ 不允许将 ping 作为独立的 send_cmd 任务
- ❌ 不允许将 display 作为独立的 check_cmd 任务（顶级）
- ✅ 所有验证必须放在 verify 列表中

**ping命令标准处理模式**：

**规则1: ping 必须作为验证，不是执行**
- ping 是验证网络连通性的命令
- 必须使用 `action: check_cmd`
- 不能使用 `action: send_cmd`

**规则2: ping 的正确位置**
- 必须放在 verify 列表中
- 必须作为功能验证类任务的最后一个 verify 条目
- 示例:
```yaml
- name: "等待路由收敛并验证聚合路由效果"
  action: wait
  wait_fixed: 5
  verify:
    # ... 其他验证点 ...

    # 连通性验证 (ping)
    - name: "验证DUT2 ping聚合网段内地址可达性"
      action: check_cmd
      device: "DUT2"
      cmd: "ping ipv6 {{ ping_target }}"
      expect_match:
        - "0%\\s*packet\\s*loss"
      is_strict: false
      stop_max_attempt: 3
      wait_fixed: 2
      description: "在DUT2上ping验证路由可达"
```

**规则3: ping 参数处理**
- 从 testCase.json 的 expected 文本中提取 ping 参数
- 如果未明确指定，使用默认值: -c 5 -t 10
- 参数化处理: 使用 {{ ping_count }}, {{ ping_timeout }} 等变量

**规则4: ping 验证期望**
- 期望匹配: `0%\\s*packet\\s*loss` (丢包率0%)
- 或: `1 packets transmitted, 1 packets received` (收到响应)
- 描述必须包含验证目的

---

### 步骤3：第1轮 - 初始生成

#### 3.1 生成初始YAML

**重要规则**：
- 只基于testCase.json中的第一个测试用例生成YAML
- 使用修正后的命令（从 `rounds/corrected_commands.json` 读取）
- 参考 `examples/full_example.yaml` 模板

**⭐ YAML必须包含的段**：
- `metadata`: 测试用例元数据
- `schema`: 输入契约定义（⭐ 设备引用使用映射后的名称）
- `test_background`: 测试背景配置（⭐ 设备列表使用映射后的名称）
- `tasks`: 配置动作（send_cmd, wait）和验证动作（verify字段）
- `teardown`: 清理步骤

**⭐ 关键要求**：
1. **设备名称一致性**：所有地方使用映射后的名称（见步骤1.5）
2. **description字段**：每个task必须包含，描述操作目的和预期结果
3. **步骤分类**：根据testCase.json的action字段正确分类步骤
   - 配置下发类 → action: send_cmd
   - 功能验证类 → action: wait + verify列表
   - 清理步骤 → teardown段
4. **verify字段**：验证动作必须放在 verify 列表中
   - 所有 display_checks 合并到一个 verify 列表
   - ping 作为 `action: check_cmd` 放在 verify 列表中
   - verify 列表中的每个验证项: name, action: check_cmd, device, cmd, expect_match, is_strict, stop_max_attempt, wait_fixed
5. **测试仪步骤识别**：命令以 `_testmaster_` 开头，device使用映射后的测试仪名称
6. **display命令必须完整**：不能截断

**⭐ Verify字段生成规则（基于expected_textfsm）**：

**优先级规则**:
1. 如果存在 `expected_textfsm` → 基于结构化信息生成verify（精确）
2. 如果不存在 `expected_textfsm` → 基于 `expected` 文本推断verify（兼容）

**规则1: expected_textfsm → verify转换**

对于 `display_checks[]` 中的每个检查项：

a) **格式1: 数组字典 → verify转换**:
```yaml
# 输入 (expected_textfsm)
{
  "cmd": "display ospfv3 abr-summary",
  "format_type": "key_value",
  "expect_structure": [
    {"Prefix": "FC00::/48", "Status": "Advertise"},
    {"Area": "1"}
  ],
  "not_expect_structure": []
}

# 输出 (YAML verify字段) - ⭐ 转换为字符串数组
- name: "验证display ospfv3 abr-summary"
  action: check_cmd
  device: "{设备从action推断}"
  cmd: "display ospfv3 abr-summary"
  expect_match:
    - "Prefix: FC00::/48"
    - "Status: Advertise"
    - "Area: 1"
  not_expect_match: []
  is_strict: false
  stop_max_attempt: 3
  wait_fixed: 2
  description: "验证聚合路由Prefix为FC00::/48，Status为Advertise，Area为1"
```

b) **格式2: 数组字符串 → verify转换**:
```yaml
# 输入 (expected_textfsm)
{
  "cmd": "display ospfv3 abr-summary",
  "format_type": "key_value",
  "expect_structure": [
    "Area: 0.0.0.1",
    "Prefix: FC00::/32",
    "Status: Advertise"
  ]
}

# 输出 (YAML verify字段) - ⭐ 直接保留字符串数组
- name: "验证display ospfv3 abr-summary"
  action: check_cmd
  device: "{设备从action推断}"
  cmd: "display ospfv3 abr-summary"
  expect_match:
    - "Area: 0.0.0.1"
    - "Prefix: FC00::/32"
    - "Status: Advertise"
  is_strict: false
  stop_max_attempt: 3
  wait_fixed: 2
  description: "验证Area为0.0.0.1，Prefix为FC00::/32，Status为Advertise"
```

**key_value格式处理规则**:
- 数组字符串格式：直接保留，不做正则转换
- 数组字典格式：转换为 "Key: Val" 字符串格式

# ⚠️ ⚠️ ⚠️ 关键规则：_table 格式处理 ⚠️ ⚠️ ⚠️
# 【最高优先级】以下规则必须严格遵守，不得违反
#
# 当 format_type = "table" 且 expect_structure 以 "_table(" 开头时：
# 1. 禁止将 _table(...) 转换为正则表达式
# 2. 禁止拆分 _table(...) 为多个单独的正则匹配
# 3. 必须直接保留 _table(...) 格式作为 expect_match 的唯一元素
#
# 示例:
# ✅ 正确: expect_match: ["_table(Router ID, State, 1.1.1.1, Full)"]
# ❌ 错误: expect_match: ["Router\\s*ID.*1\\.1\\.1\\.1", "State.*Full"]
# ❌ 错误: expect_match: ["Router ID: 1.1.1.1", "State: Full"]
#
# 【技术原因】: _table() 是 pypilot 框架原生支持的表格匹配格式
#                拆分为正则会导致匹配精度下降，无法利用框架能力
# ⚠️ ⚠️ ⚠️⚠️ ⚠️ ⚠️⚠️ ⚠️ ⚠️⚠️ ⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️ ⚠️⚠️⚠️

c) **格式3: _table格式 → verify转换（⚠️ 直接保留，禁止转换）**:

⚠️ **重要提醒**: _table(...) 格式是 pypilot 框架原生格式，必须直接保留！

```yaml
# 输入 (expected_textfsm)
{
  "cmd": "display ospfv3 peer",
  "format_type": "table",
  "expect_structure": "_table(Router ID, Pri, State, Dead-Time, InstID, Interface, 1.1.1.1, *, Full, *, 0, *)"
}

# 输出 (YAML verify字段) - ⭐ 直接保留 _table 格式，不做任何转换
- name: "验证display ospfv3 peer表格"
  action: check_cmd
  device: "{设备从action推断}"
  cmd: "display ospfv3 peer"
  expect_match:
    - "_table(Router ID, Pri, State, Dead-Time, InstID, Interface, 1.1.1.1, *, Full, *, 0, *)"
  is_strict: false
  stop_max_attempt: 3
  wait_fixed: 2
  description: "验证OSPFv3邻居状态：Router ID为1.1.1.1，State为Full，InstID为0，使用_table格式匹配"
```

❌ **禁止的做法**:
```yaml
# ❌ 错误1: 转换为正则表达式
expect_match:
  - "Router\\s*ID.*1\\.1\\.1\\.1"
  - "State.*Full"

# ❌ 错误2: 拆分为 key_value 格式
expect_match:
  - "Router ID: 1.1.1.1"
  - "State: Full"

# ❌ 错误3: 使用部分匹配
expect_match:
  - "1.1.1.1"
```

**_table格式处理规则**:
- `_table(...)` 是 pypilot 框架原生支持的格式
- **不做任何转换**，直接保留为字符串
- 前N个为列名（通过逗号或空格分隔）
- 后面的值按列顺序匹配到对应列
- `*` 表示该列值不检查

d) **expect_structure 转换规则汇总**:
| 输入格式 | 输出格式 | 说明 |
|---------|---------|------|
| 数组字典 `[{"Key": "Val"}]` | `["Key: Val"]` | 转换为字符串数组 |
| 数组字符串 `["Key: Val"]` | `["Key: Val"]` | 直接保留 |
| `_table(...)` | `["_table(...)"]` | ⚠️ **强制直接保留，禁止转换** |

⚠️ **特别注意**: `_table(...)` 格式必须直接保留，不得转换为正则或 key_value 格式

e) **特殊字符处理（仅用于数组字典和字符串格式）**:
| 原字符 | 转义后 | 说明 |
|-------|-------|------|
| `:` | 保留 | 冒号分隔符 |
| `.` | 保留 | IP地址点分符 |
| `_table(...)` | 保留 | 特殊格式，不转义 |

**规则2: expected文本 → verify转换（兼容模式）**

当 `expected_textfsm` 不存在时，使用现有逻辑：
1. 从 `expected` 文本中提取 display 命令
2. 使用正则表达式匹配期望输出
3. 生成 verify 字段

**规则3: 混合处理（expected + expected_textfsm）**

当两者都存在时：
1. `expected_textfsm` 用于生成结构化 verify
2. `expected` 用于：
   - 补充 description 内容
   - 提供额外的上下文信息
   - 如果 expected_textfsm 不完整，从 expected 中补充

**规则4: display_checks 多项处理**

如果一个步骤有多个 `display_checks`，每个 cmd 对应一个或多个 verify 项。

**✅ 正确示例**：
```yaml
test_background:
  devices:
    - DUT
    - TestMaster1    # ✅ 使用映射后的名称

tasks:
  - name: "DUT1配置OSPF"
    description: "DUT1配置OSPF进程1，network 10.1.1.0 0.0.0.255 area 0"
    action: send_cmd
    device: "DUT1"  # ✅ 使用映射后的名称
    commands: [...]

  - name: "配置测试仪发送流量"
    description: "测试仪PORT1发送流量，速率1000pps"
    action: send_cmd
    device: "TestMaster1"  # ✅ 使用映射后的名称
    commands:
      - "_testmaster_config: port=PORT1, stream=ipv4_traffic, rate=1000pps"
```

#### 3.2 保存初始YAML

**⭐ 重要：Write工具必须包含完整参数（最高优先级）**

正确的Write工具调用格式：
```python
ToolUseBlock(
    name='Write',
    input={
        'file_path': 'rounds/yaml_round_1.yaml',  # ✅ 文件路径
        'content': '''test_cases:                 # ✅ 文件内容（必需！）
  - name: TC001
    ...
'''
    }
)
```

**❌ 错误示例（严禁）**：
```python
# ❌ 只提供file_path，缺少content
Write(file_path='rounds/yaml_round_1.yaml')

# ❌ content参数为空
Write(file_path='rounds/yaml_round_1.yaml', content='')
```

**✅ 正确示例**：
```python
# ✅ 完整的Write调用
Write(
    file_path='rounds/yaml_round_1.yaml',
    content='''test_cases:
  - name: TC001
    description: 配置IPv6 IS-IS路由聚合
    ...
'''
)
```

**验证清单**：
- [ ] file_path参数已提供
- [ ] content参数已提供
- [ ] content不为空字符串
- [ ] content包含完整的YAML内容

#### 3.3 审计并生成反思报告

**核心审计项**：

**a. YAML格式检查（权重0.30）**
- 键名语言检查（顶层键和嵌套键必须英文）
- YAML结构完整性（metadata, schema, test_background, tasks, teardown）
- 孤立内容检查（无孤立的文本行）

**b. Schema完整性（权重0.20）**
- metadata存在且包含必要字段
- schema存在且有parameters定义
- 参数类型正确

**c. Tasks覆盖率（权重0.25）**
- tasks数量 >= 测试步骤数量
- 每个配置步骤都有对应的task
- commands列表完整（system-view → ... → return）

**d. Verify字段充分性（权重0.10）**
- 需要验证的配置步骤都有verify字段
- verify字段中的验证动作完整
- cmd命令完整不截断
- 包含所有必需字段

⭐ **新增: _table格式保留检查（强制）**:
- 检查所有 format_type = "table" 的验证点
- 如果 expect_structure 以 "_table(" 开头:
  - ✅ expect_match 必须包含完整的 _table(...) 字符串
  - ❌ 禁止 expect_match 包含正则表达式（如 `\\s*`, `.*`）
  - ❌ 禁止将 _table 拆分为多个单独的匹配项
- 如果发现违反，在反思报告中标记为严重问题
- 扣分规则: 每个违反项扣 0.05 分

**检查清单**:
- [ ] 检查 testCase.json 中所有 format_type = "table" 的项
- [ ] 对应 YAML 中 expect_match 是否保留 _table 格式
- [ ] 是否有意外转换为了正则表达式
- [ ] 反思报告中是否记录了 _table 格式保留状态

**⭐ 直连路由验证（路由协议模块强制要求）**:
- **适用模块**: BGP、OSPF、OSPFv3、IS-IS、RIP等路由协议
- **验证要求**:
  1. 必须包含直连路由验证步骤（display ip routing-table protocol direct）
  2. 必须验证路由协议下一跳在直连路由网段内
  3. 必须包含流量验证步骤（验证通过直连路由转发）
- **示例verify字段**:
  ```yaml
  - name: "验证直连路由"
    action: check_cmd
    device: "DUT2"
    cmd: "display ip routing-table protocol direct"
    expect_match: "30.1.1.0/24.*Direct.*GigabitEthernet1/0/2"
    is_strict: false
    stop_max_attempt: 3
    wait_fixed: 2
    description: "验证直连路由30.1.1.0/24存在，确保BGP下一跳可达"

  - name: "验证BGP路由学习"
    action: check_cmd
    device: "DUT2"
    cmd: "display bgp routing-table ipv4"
    expect_match: "192.168.1.0/24.*30.1.1.3"
    is_strict: false
    stop_max_attempt: 3
    wait_fixed: 2
    description: "验证学到BGP路由192.168.1.0/24，下一跳30.1.1.3在直连网段内"
  ```

**e. Description字段完整性（权重0.10）**
- 每个task都必须包含description字段
- description内容详细描述操作目的、预期结果和验证要点
- description可以是多行字符串

**f. TestMaster步骤正确性（权重0.05）**
- 识别TestMaster步骤（命令以_testmaster_开头）
- device字段正确（必须是"TestMaster"）
- description完整

**g. 计算质量分数**
```
质量分数 = YAML格式正确性(0.30) + Schema完整性(0.20) + Tasks覆盖率(0.25) + Verify字段充分性(0.10) + Description完整性(0.10) + TestMaster正确性(0.05)
```

#### 3.4 保存反思报告
```bash
Write: rounds/reflection_1.md
```

#### 3.5 生成命令校验报告
**目的**：汇总命令校验结果，生成详细的校验报告

**命令校验报告模板**: 参考 [templates/command_validation_report_template.md](templates/command_validation_report_template.md)

该模板包含：
- 执行摘要
- 错误详情
- 修正汇总

**核心校验流程**：
1. 步骤1.4：从testCase.md提取命令列表
2. 步骤1.5：轻量级预校验（检索核心命令）
3. 步骤2：完整检索验证
4. 步骤3：使用修正后命令生成YAML

**保存到文件**：
```bash
Write: rounds/command_validation_report.md
```

#### 3.6 提前终止检查
如果质量分数 >= 0.90：
```bash
质量达标，提前终止
复制 rounds/yaml_round_1.yaml 到 test_case.yaml
```

### 步骤4：第2轮 - 迭代优化（如需要）

如果质量分数 < 0.90：

**重要规则**：
- 第2轮YAML必须生成到 rounds/ 目录，不要生成到其他目录
- 使用相对路径 `rounds/yaml_round_2.yaml` 进行Write操作

#### 4.1 读取上一轮结果
```bash
Read: rounds/reflection_1.md
Read: rounds/yaml_round_1.yaml
```

#### 4.2 基于反思报告改进YAML
针对reflection_1.md中的每个问题进行改进：
- 补充缺失的metadata字段
- 完善schema定义
- 修正tasks结构
- 在需要验证的配置步骤后添加verify字段
- 确保verify字段中的验证动作完整
- 完善display命令

#### 4.3 保存第2轮YAML
```bash
Write: rounds/yaml_round_2.yaml
```

#### 4.4 审计并生成反思报告
重复步骤3.3的审计流程

```bash
Write: rounds/reflection_2.md
```

#### 4.5 再次检查
如果质量分数 >= 0.90：
```bash
质量达标，终止迭代
复制 rounds/yaml_round_2.yaml 到 test_case.yaml
```

### 步骤5：第3轮 - 最终优化（如需要）

如果第2轮质量仍 < 0.90：

**重要规则**：
- 第3轮YAML必须生成到 rounds/ 目录，不要生成到 .yaml_audit/ 或其他目录
- 使用相对路径 `rounds/yaml_round_3.yaml` 进行Write操作
- test_script_generator.py会从rounds/复制YAML文件到.yaml_audit/，不要直接生成到.yaml_audit/

重复步骤4的流程，生成：
- `rounds/yaml_round_3.yaml`（必须使用此路径）
- `rounds/reflection_3.md`（必须使用此路径）

### 步骤6：输出最终结果

#### 6.1 选择最佳YAML
```python
if 最高分在round_3:
    最佳 = yaml_round_3
elif 最高分在round_2:
    最佳 = yaml_round_2
else:
    最佳 = yaml_round_1
```

#### 6.2 输出最终文件

**生成的 `test_case.yaml` 必须放在当前工作区根目录下**

```bash
Write: test_case.yaml
```

**路径示例**：
- ❌ 错误：`project/test_yaml_output/project/test_yaml_output/test_case.yaml`（嵌套路径）
- 正确：`project/test_yaml_output/test_case.yaml`（工作区根目录）

**关键规则：所有rounds文件的正确路径**
- rounds/yaml_round_1.yaml（第1轮YAML）
- rounds/yaml_round_2.yaml（第2轮YAML）
- rounds/yaml_round_3.yaml（第3轮YAML）
- ❌ 不要直接生成到.yaml_audit/目录
- test_script_generator.py会自动复制rounds/中的YAML文件到.yaml_audit/目录

#### 6.3 输出总结报告
```markdown
## YAML转换完成

**测试用例**: xxx
**最终质量分数**: 0.85
**迭代轮次**: 3

**最终文件**: test_case.yaml
**过程文件**: rounds/
```

## 关键约束和最佳实践

### 0. YAML格式约束

**单个测试用例格式** vs **测试用例集合格式**

**错误格式**（测试用例集合）：
```yaml
test_cases:
  - metadata:
      test_case_id: "TC001"
    schema:
      name: verify_pce
    tasks:
      - name: "配置PCE"
    # ❌ 错误：使用了独立的assertions段（已废弃）
    assertions:
      - name: "验证PCE"
```

**正确格式**（单个测试用例，与example.yaml一致）：
```yaml
# =====================================================================
# 原子动作：验证 PCE 配置
# =====================================================================

schema:
  name: verify_pce
  parameters:
    pce_ip_address:
      type: string
      required: true

test_background:
  topology: "DUT1与RT1直连"
  devices:
    - DUT1

tasks:
  - name: "配置静态PCE地址"
    action: send_cmd
    device: "DUT1"
    commands:
      - "system-view"
      - "mpls te pce peer {{ pce_ip_address }}"
      - "return"
    # ⭐ 关键修改：验证紧跟在配置后面
    verify:
      - name: "验证PCEP会话状态"
        action: check_cmd
        device: "DUT1"
        cmd: "display mpls te pce peer {{ pce_ip_address }} verbose"
        expect_match:
          - "State\\s*:\\s*Up"
        is_strict: false
        stop_max_attempt: 3
        wait_fixed: 2
```

**关键区别**：
- ❌ 不要使用 `test_cases:` 作为顶层包装
- 直接使用 `schema:`, `tasks:`, `teardown:` 作为顶层键
- ⭐ 关键修改：tasks中可以包含verify字段，验证紧跟在配置后面
- 与 example.yaml 格式完全一致

### 1. YAML结构约束
- ⭐ tasks段可以包含verify字段（新增）
- verify字段紧跟在配置步骤后面
- verify字段是一个列表，包含验证动作
- teardown段必须存在
- 使用Jinja2模板语法：`{{ variable_name }}`
- ❌ 不再使用独立的assertions段（已废弃）

### 2. 命令完整性约束
- display命令必须包含完整参数
- 配置命令序列：system-view → ... → return
- 不能使用命令缩写，必须完整

### 3. Verify字段约束
- verify字段是可选的，只有需要验证的步骤才添加
- verify字段是一个列表，可以包含多个验证动作
- 使用expect_match而非expect
- 使用正则表达式，双反斜杠转义：`\\s*`, `\\d+`
- 设置合理的stop_max_attempt（建议3）
- 设置合理的wait_fixed（建议2秒）
- 验证动作必须包含：name, action: check_cmd, device, cmd, expect_match, is_strict, stop_max_attempt, wait_fixed

### 4. 参数化约束
- 使用Jinja2模板：`{{ parameter_name }}`
- 在schema中定义所有参数
- 设置合理的默认值和类型

### 5. 日志记录
- 每个步骤都要记录到日志
- 使用MessageLogger记录完整的AI交互
- 包含时间戳
- 保存到yaml_conversion_log.json

## 错误处理

### 如果cmd_ke检索失败
- 记录警告到日志
- 继续执行，依赖AI生成
- 在反思报告中说明

### 如果3轮后质量仍不达标
- 在日志中警告
- 使用最高分的YAML
- 建议人工review

### 如果YAML格式错误
- ❌ 回滚到上一轮
- 分析错误原因
- 修正后继续

## 输出文件清单

### 必须输出
- `test_case.yaml` - 最终YAML文件（放在工作区根目录）
- `rounds/yaml_round_1.yaml` - 第1轮YAML（必须使用此路径）
- `rounds/yaml_round_2.yaml` - 第2轮YAML（如需要，必须使用此路径）
- `rounds/yaml_round_3.yaml` - 第3轮YAML（如需要，必须使用此路径）
- `rounds/reflection_1.md` - 第1轮反思报告
- `rounds/reflection_2.md` - 第2轮反思报告（如需要）
- `rounds/reflection_3.md` - 第3轮反思报告（如需要）
- `yaml_conversion_log.json` - 完整转换日志

**关键规则**：
- ⭐ 所有rounds的YAML文件必须生成到 rounds/ 目录
- 不要生成到 .yaml_audit/ 或其他目录
- 使用相对路径 `rounds/yaml_round_N.yaml` 进行Write操作
- **说明**：.yaml_audit/目录由test_script_generator.py管理，它负责从rounds/复制文件

## 成功标准

转换成功的标志：
1. test_case.yaml存在且格式正确
2. 包含所有必需的段（metadata, schema, test_background, tasks, teardown）
3. 需要验证的配置步骤都有verify字段
4. display命令完整
5. 日志完整记录
6. 质量分数 >= 0.70（最低要求）

---

## ⭐ H3C设备验证逻辑清理规范（基于真实pypilot框架示例）

### 核心原则

**验证对象存在**：使用 `expect_match` 参数
```yaml
# ✅ 正确：验证ISIS邻居状态为UP
- task_name: "验证ISIS邻居状态为UP"
  display_command: "display isis peer"
  expect_match: ["State: Up"]
  not_expect_match: []
```

**验证对象不存在**：使用 `not_expect_match` 参数
```yaml
# ✅ 正确：验证FIB表项删除成功
- task_name: "检查FIB表项删除成功"
  display_command: "display fib 0.0.0.0"
  not_expect_match: ["0.0.0.0/0"]
```

### 重要说明

**H3C设备行为特性**：
- 当对象不存在时（路由、邻居、ACL等），H3C设备**不返回 "No matching route found" 等消息**
- 命令直接执行完毕，输出为空或不包含该对象
- 因此，验证"不存在"时使用 `not_expect_match`，**不要**在 `expect_match` 中包含 "not found" 类消息

**错误示例**（不要这样做）：
```yaml
# ❌ 错误：H3C不会返回 "No matching route found"
- task_name: "验证路由不存在"
  display_command: "display ip routing-table 192.168.1.0"
  expect_match: ["No matching route found"]  # ← 错误！
  not_expect_match: ["192.168.1.0"]
```

**正确示例**：
```yaml
# ✅ 正确：使用not_expect_match验证
- task_name: "验证路由不存在"
  display_command: "display ip routing-table 192.168.1.0"
  not_expect_match: ["192.168.1.0"]
```

### 清理规则

生成YAML后，检查所有verify字段：
1. 如果使用 `not_expect_match`，检查 `expect_match` 是否包含禁止关键词
2. 禁止关键词：`not found`、`No matching`、`Route not found`、`not exist`、`does not exist`
3. 如果包含，将 `expect_match` 设置为空列表 `[]`

### 参考文档

**H3C验证逻辑详细说明**：
- `knowledge/h3c_verification/README.md` - 基于真实pypilot框架示例

**真实示例来源**：
- `example_ke` 数据库（使用 data_search_h3c_example.py 检索）
