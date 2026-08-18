# 测试脚本矫正规则库

**版本**: v1.0  
**创建日期**: 2026-05-20  
**用途**: 定义脚本生成后自动检测和矫正的规则

---

## 一、矫正执行机制

### 1.1 执行时机
**强制执行**: 脚本生成完成后（Phase 3），立即执行矫正流程

### 1.2 执行流程（检测-修正-验证循环）

```
┌─────────────────────────────────────────────────────────────┐
│  Step 1: 加载矫正规则库                                      │
│  ├── 读取 corrector_rules.md                                 │
│  ├── 读取 testmaster_api_validator.md（测试仪API校验）        │
│  └── 读取 gl_object_properties.md（GL对象属性）               │
├─────────────────────────────────────────────────────────────┤
│  Step 2: 执行错误扫描                                        │
│  ├── 扫描生成的脚本 test_case_*.py                           │
│  ├── 检测每个错误规则的条件                                   │
│  └── 输出错误列表: [{错误代码, 行号, 错误内容, 修复指令}]        │
├─────────────────────────────────────────────────────────────┤
│  Step 3: AI自动修正                                          │
│  ├── 根据错误列表中的"修复指令"逐项修正                        │
│  ├── 使用search_replace工具修改代码                           │
│  └── 记录修正详情                                            │
├─────────────────────────────────────────────────────────────┤
│  Step 4: 二次验证                                            │
│  ├── 修正后再次扫描                                          │
│  ├── 如果仍有错误 → 继续修正（最多3次迭代）                    │
│  └── 如果全部通过 → 输出矫正报告                              │
├─────────────────────────────────────────────────────────────┤
│  Step 5: 输出矫正报告                                        │
│  ├── 生成 {test_abbr}_correction_report.md                   │
│  └── 记录原始错误、已修正、剩余问题                           │
└─────────────────────────────────────────────────────────────┘
```

### 1.3 AI修复指令格式

**规则定义结构**:
```markdown
| 错误代码 | 检测条件 | 修复指令 | 示例 |
|----------|----------|----------|------|
| CODE_XXX | [如何检测] | [AI执行的具体操作] | [修复前后对比] |
```

**修复指令类型**:
- `REPLACE`: 替换指定文本（如参数名替换）
- `ADD`: 添加缺失内容（如添加缺失的参数）
- `WRAP`: 包裹代码块（如添加atf_assert上下文）
- `DELETE`: 删除错误内容
- `REWRITE`: 重写整行/整块代码

---

## 二、设备API调用错误矫正（⭐⭐⭐ 高优先级）

### 2.1 send函数调用格式错误

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `SEND_FORMAT_ERROR` | 存在 `send(` 但不是 `gl.DUT.send(` 或 `gl.DUT1.send(` 等 | `REPLACE`: 将错误格式替换为正确格式 | send函数必须通过gl对象调用 |

**检测正则**:
```regex
检测模式: send\s*\(
排除模式: gl\.DUT\d*\.send\s*\(
```

**修复示例**:
```python
# ❌ 错误检测到
DUT1.send('display version')
dut.send('display interface')
send('ospf 1 area 0')

# ✅ 修复后
gl.DUT1.send('display version')
gl.DUT.send('display interface')
gl.DUT.send('ospf 1 area 0')  # 需确认具体设备名
```

**AI修复执行步骤**:
1. 扫描脚本中所有 `send(` 调用
2. 检查是否以 `gl.DUT` 或 `gl.DUT1` 等开头
3. 如果不是，根据上下文确定正确的设备名（从topox或conftest获取）
4. 使用search_replace工具替换

---

### 2.2 CheckCommand调用格式错误

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `CHECKCMD_FORMAT_ERROR` | 存在 `CheckCommand(` 但不是 `gl.DUT.CheckCommand(` | `REPLACE`: 添加gl对象前缀 | CheckCommand必须通过gl对象调用 |
| `CHECKCMD_MISSING_DESC` | CheckCommand第一个参数不是描述字符串 | `ADD`: 添加描述参数 | 第一个参数必须是描述字符串 |

**修复示例**:
```python
# ❌ 错误
CheckCommand('display ospf peer', expect=['State: Up'])
DUT.CheckCommand('验证邻居', cmd='display ospf peer')

# ✅ 修复后
gl.DUT.CheckCommand('验证OSPF邻居状态', cmd='display ospf peer', expect=['State: Up'])
gl.DUT.CheckCommand('验证邻居', cmd='display ospf peer', expect=['State: Up'])
```

---

### 2.3 设备对象命名不一致

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `DEVICE_NAME_MISMATCH` | 脚本中设备名与topox定义不一致 | `REPLACE`: 根据topox替换设备名 | 必须与topox中的设备名一致 |

**检测方法**:
1. 读取topox文件，提取所有 `<NAME>XXX</NAME>` 设备名
2. 检查脚本中的 `gl.{设备名}` 调用
3. 如果设备名不在topox定义中，标记为错误

**修复执行**:
```python
# 从topox读取设备名列表
valid_devices = ['DUT1', 'DUT2', 'TestMaster1', 'TM']

# 如果脚本中出现 gl.DUT（但topox定义是DUT1）
# 替换为 gl.DUT1
```

---

## 三、测试仪API调用错误矫正（⭐⭐⭐ 高优先级）

### 3.1 测试仪API校验机制

**校验来源**: 参考 `testmaster_api_validator.md` 中定义的合法API列表

**校验流程**:
```
1. 从脚本中提取所有测试仪API调用（gl.TM.*, gl.TestMaster.*, gl.TC.*等）
2. 与合法API列表进行比对
3. 不在列表中的API调用标记为可疑/错误
4. 根据错误类型应用修复
```

### 3.2 测试仪API调用格式错误

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `TM_API_NOT_EXISTS` | API名称不在合法API列表中 | `REWRITE`: 查询正确API名称并替换 | API名称可能拼写错误或不存在 |
| `TM_PARAM_NAME_ERROR` | 参数名不在合法参数列表中 | `REPLACE`: 替换为正确参数名 | 参数名可能拼写错误 |
| `TM_PARAM_TYPE_ERROR` | 参数类型不正确（如FrameLen应为列表） | `REWRITE`: 修正参数类型 | 参数类型错误会导致运行失败 |
| `TM_MISSING_REQUIRED_PARAM` | 缺少必需参数（如IPv6流量缺少Gateway） | `ADD`: 添加必需参数 | 必需参数缺失会导致流量无法创建 |

**常见API错误对照表**:

| 错误API调用 | 正确API调用 | 错误类型 |
|-------------|-------------|----------|
| `CreateIPv6Traffic()` | `CreateTraffic()` + `CreateStream(L3='IPv6')` | API不存在 |
| `StartStream()` | `StartTraffic()` 或 `Run()` | API不存在 |
| `GetTxFrames()` | `GetStreamStats('TxFrames')` | API不存在 |
| `CheckTrafficStats()` | `GetStreamStats()` 或 `CheckStreamStats()` | API不存在 |

---

### 3.3 测试仪参数名错误（详细）

| 错误参数 | 正确参数 | 检测条件 | 修复指令 |
|----------|----------|----------|----------|
| `EthDst` | `DesMac` | `EthDst=` 存在 | REPLACE: EthDst → DesMac |
| `EthSrc` | `SrcMac` | `EthSrc=` 存在 | REPLACE: EthSrc → SrcMac |
| `DstMac` | `DesMac` | `DstMac=` 存在 | REPLACE: DstMac → DesMac |
| `Ipv6DstAddress` | `DesIP` | `Ipv6DstAddress=` 存在 | REPLACE: Ipv6DstAddress → DesIP |
| `Ipv6SrcAddress` | `SrcIP` | `Ipv6SrcAddress=` 存在 | REPLACE: Ipv6SrcAddress → SrcIP |
| `Ipv4DstAddress` | `DesIP` | `Ipv4DstAddress=` 存在 | REPLACE: Ipv4DstAddress → DesIP |
| `DstPort` | `DesPort` | `DstPort=` 存在 | REPLACE: DstPort → DesPort |
| `DestPort` | `DesPort` | `DestPort=` 存在 | REPLACE: DestPort → DesPort |
| `VLAN` | `VlanId` | `VLAN=` 存在 | REPLACE: VLAN → VlanId |
| `VlanID` | `VlanId` | `VlanID=` 存在 | REPLACE: VlanID → VlanId |

---

### 3.4 测试仪参数类型错误

| 错误代码 | 检测条件 | 修复指令 | 示例 |
|----------|----------|----------|------|
| `FRAMELEN_NOT_LIST` | `FrameLen=\d+`（不是列表） | `REWRITE`: 改为 `FrameLen=[数字]` | `FrameLen=128` → `FrameLen=[128]` |
| `RATE_NOT_INT` | `Rate='50'`（字符串而非整数） | `REWRITE`: 改为 `Rate=50` | `Rate='50'` → `Rate=50` |
| `VLANID_NOT_INT` | `VlanId='100'`（字符串） | `REWRITE`: 改为 `VlanId=100` | `VlanId='100'` → `VlanId=100` |

---

### 3.5 测试仪必需参数缺失

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `MISSING_IPV6_GATEWAY` | IPv6流量（L3='IPv6'或CreateIPv6Stream）但无IPv6Gateway | `ADD`: 添加IPv6Gateway参数 | IPv6三层流量必需网关 |
| `MISSING_PROFILE_NAME` | CreateStream但无ProFileName | `ADD`: 添加ProFileName参数 | 流量需要关联Profile |
| `MISSING_STREAM_NAME` | CreateStream但无StreamName | `ADD`: 添加StreamName参数 | 流量必须有名称 |

**修复示例**:
```python
# ❌ 错误：缺少IPv6Gateway
gl.TM.PORT1.CreateIPv6Stream(
    DesIP='2001:db8::1',
    SrcIP='2001:db8::2',
    FrameLen=[128]
)

# ✅ 修复后：添加IPv6Gateway
gl.TM.PORT1.CreateIPv6Stream(
    DesIP='2001:db8::1',
    SrcIP='2001:db8::2',
    FrameLen=[128],
    IPv6Gateway=gl.DUT1.PORT1.ip6  # ← 新增
)
```

---

## 四、流量验证逻辑错误矫正（⭐⭐⭐ 高优先级）

### 4.1 atf_assert使用错误

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `MISSING_ATF_ASSERT` | GetStreamStats调用但无atf_assert包裹 | `WRAP`: 用atf_assert上下文管理器包裹 | 流量验证必须用atf_assert |
| `MISSING_ARS_APPEND` | atf_assert块内无ars.append(True) | `ADD`: 在验证成功处添加ars.append(True) | 必须标记测试通过 |
| `ATF_ASSERT_NOT_USED` | 流量验证使用if判断但未用atf_assert | `WRAP`: 改用atf_assert上下文管理器 | 验证失败必须抛出异常 |

**修复示例**:
```python
# ❌ 错误：缺少atf_assert包裹
txrate, txfames = staEngine_tx.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
rxrate, rxfames = staEngine_rx.GetStreamStats('stream1', 'RxRateFrames', 'RxFrames')
if rxfames != txfames:
    atf_logs('流量丢包', 'error')

# ✅ 修复后：添加atf_assert包裹
with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
    txrate, txfames = staEngine_tx.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
    rxrate, rxfames = staEngine_rx.GetStreamStats('stream1', 'RxRateFrames', 'RxFrames')
    
    if (txfames > 0) and (rxfames == txfames):
        ars.append(True)  # ← 新增：标记测试通过
        atf_logs('流量正常', 'info')
    else:
        atf_logs('流量丢包', 'error')
```

---

### 4.2 CheckPortStats误用

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `CHECKPORTSTATS_FOR_RX` | CheckPortStats用于验证接收流量 | `REWRITE`: 改用GetStreamStats | 禁止用端口统计验证流量 |

**修复示例**:
```python
# ❌ 错误：使用CheckPortStats验证接收
gl.TM.PORT2.CheckPortStats('验证接收', rx_pkt=1, errors='100%')

# ✅ 修复后：使用GetStreamStats
rxrate, rxfames = staEngine_rx.GetStreamStats('stream1', 'RxRateFrames', 'RxFrames')
if rxfames != txfames:
    atf_logs('流量丢包', 'error')
```

---

## 五、GL对象引用错误矫正（⭐⭐ 中优先级）

### 5.1 硬编码物理接口属性

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `HARDCODED_IP` | 硬编码接口IP地址（如`192.168.1.1`） | `REPLACE`: 改用gl对象引用 | 禁止硬编码物理接口IP |
| `HARDCODED_MAC` | 硬编码设备MAC地址 | `REPLACE`: 改用动态提取 | 禁止硬编码设备MAC |
| `HARDCODED_INTERFACE` | 硬编码接口名（如`GigabitEthernet1/0/1`） | `REPLACE`: 改用gl.DUT.PORT.l3intf | 禁止硬编码接口名 |

**检测正则**:
```regex
# 硬编码IP（排除配置参数中的IP）
检测模式: \d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}
排除模式: DesIP|SrcIP|Gateway|ip6|ip4等参数

# 硬编码接口名
检测模式: GigabitEthernet|Ten-GigabitEthernet|FortyGigE|HundredGigE
排除模式: gl\.DUT\d*\.PORT\d*\.(l3intf|l2intf)
```

**修复示例**:
```python
# ❌ 错误：硬编码IP和接口名
gl.DUT1.CheckCommand('验证接口IP',
    cmd='display interface GigabitEthernet1/0/1',
    expect=['Internet Address is 11.91.255.79/24'])

# ✅ 修复后：使用gl对象引用
gl.DUT1.CheckCommand('验证接口IP',
    cmd=f'display interface {gl.DUT1.PORT1.l3intf}',
    expect=[f'Internet Address is {gl.DUT1.PORT1.ip}/{gl.DUT1.PORT1.masklen}'])
```

---

## 六、expect参数错误矫正（⭐⭐ 中优先级）

### 6.1 字符串中正则元字符

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `REGEX_IN_STRING` | expect字符串含`*`、`+`、`?`等正则元字符 | `REWRITE`: 使用精确字符串或re.compile | 禁止字符串中使用正则元字符 |

**检测正则**:
```regex
检测模式: expect\s*=\s*\[.*['"][^'"]*[*+?$^\\][^'"]*['"]
```

**修复示例**:
```python
# ❌ 错误：字符串中使用通配符
gl.DUT.CheckCommand('验证路由',
    cmd='display ip routing-table',
    expect=['192.168.*'])

# ✅ 修复后：使用精确字符串
gl.DUT.CheckCommand('验证路由',
    cmd='display ip routing-table',
    expect=['192.168.1.0'])
```

---

### 6.2 not_expect使用错误

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `EXPECT_FOR_NOT_EXIST` | 验证"不存在"但使用expect | `REWRITE`: 改用not_expect参数 | 验证不存在应使用not_expect |
| `NOT_EXPECT_FOR_EXIST` | 验证"存在"但使用not_expect | `REWRITE`: 改用expect参数 | 验证存在应使用expect |

---

## 七、禁止内容检测（⭐ 强制）

| 错误代码 | 检测条件 | 修复指令 | 说明 |
|----------|----------|----------|------|
| `MARKDOWN_IN_SCRIPT` | 检测`# 标题`、`## 章节`、`- [ ]` | `DELETE`: 删除所有Markdown格式 | 脚本必须是纯Python代码 |
| `BASH_IN_SCRIPT` | 检测`mkdir`、`mv`、`ls`等bash命令 | `DELETE`: 删除bash命令块 | 禁止在脚本中使用bash |
| `TASK_HEADER_IN_SCRIPT` | 检测`## Task`、`## Phase` | `DELETE`: 删除任务标题 | 禁止在脚本中写任务清单 |

**检测正则**:
```regex
# Markdown标题
检测模式: ^#\s+[A-Za-z]
排除模式: ^#\s*encoding|^#\s*-\*-|^#\s*Copyright|^#\s*pylint|^#\s*flake8

# 任务清单
检测模式: -\s+\[[x ]\]|##\s+Task|##\s+Phase

# Bash命令
检测模式: mkdir|mv\s+|ls\s+|cp\s+|rm\s+|cat\s+|chmod
排除模式: 在字符串中作为参数值的情况
```

---

## 八、矫正报告模板

生成文件: `{test_abbr}_correction_report.md`

```markdown
# 脚本矫正报告

## 基本信息
- 原始脚本: test_case_001.py
- 矫正时间: YYYY-MM-DD HH:MM:SS
- 矫正器版本: v1.0

## 矫正统计
| 指标 | 数量 |
|------|------|
| 扫描行数 | X |
| 原始错误数 | Y |
| 已矫正数 | Z |
| 剩余问题 | W（需人工确认） |
| 矫正迭代次数 | N |

## 错误详情

### 已矫正
| 错误代码 | 行号 | 原内容 | 修正后 | 状态 |
|----------|------|--------|--------|------|
| SEND_FORMAT_ERROR | 50 | `DUT.send('cmd')` | `gl.DUT.send('cmd')` | ✅已修正 |
| ETH_PARAM_ERROR | 120 | `EthDst='...'` | `DesMac='...'` | ✅已修正 |

### 需人工确认
| 错误代码 | 行号 | 内容 | 建议 |
|----------|------|------|------|
| HARDCODED_IP | 200 | `'192.168.1.1'` | 请确认是否为配置参数，若是物理接口IP请改用gl对象 |

## 矫正日志
- 第1次扫描: 发现5个错误
- 第1次修正: 修正4个错误
- 第2次扫描: 发现1个剩余问题
- 第2次修正: 无法自动修正，标记为需人工确认
- 最终状态: 4个已修正，1个需人工确认
```

---

## 九、AI修复执行规范

### 9.1 search_replace工具使用规范

当检测到错误后，AI必须使用search_replace工具执行修复：

**执行格式**:
```json
{
  "file_path": "脚本路径",
  "replacements": [
    {
      "original_text": "检测到的错误代码片段",
      "new_text": "修正后的代码片段",
      "replace_all": false
    }
  ]
}
```

### 9.2 批量修复规范

**一次修复多个错误时**:
- 同类型错误可以批量修复（如参数名替换）
- 不同类型错误应按优先级分批修复
- 每次修复后需验证是否引入新问题

### 9.3 修复优先级

1. **P0（强制立即修复）**: 禁止内容（Markdown、Bash等）
2. **P1（高优先级）**: 设备API格式错误、测试仪API错误
3. **P2（中优先级）**: GL对象引用错误、expect参数错误
4. **P3（建议修复）**: 代码风格问题

---

## 十、矫正流程检查清单

**Phase 3完成后必须检查**:

- [ ] 已加载 corrector_rules.md
- [ ] 已加载 testmaster_api_validator.md
- [ ] 已执行错误扫描并输出错误列表
- [ ] 已对P0/P1级别错误执行修复
- [ ] 已执行二次验证扫描
- [ ] 已生成矫正报告
- [ ] 矫正报告中记录了所有修复详情
- [ ] 剩余问题已标记为"需人工确认"

---

## 十一、规则维护指南

### 添加新规则

1. 在对应分类章节添加新规则条目
2. 填写完整信息：错误代码、检测条件、修复指令、示例
3. 更新检测正则表达式（如需要）
4. 在矫正报告中测试新规则

### 规则版本管理

- 每次更新规则时更新版本号
- 在矫正报告中记录使用的规则版本
- 保持规则的向后兼容性