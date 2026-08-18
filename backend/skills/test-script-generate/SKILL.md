---
name: test-script-generate
description: 编写用于新华三技术有限公司H3C网络设备自动化测试脚本。支持全库检索、迭代优化策略以及过程文档自动归档。
---

# SDD规范驱动测试脚本生成宪法 (Rev. 2025-12)

**核心定位**：本宪法定义所有测试脚本生成任务的**强制三阶段框架**。全流程严格遵循"先规划后编码"原则。


## 1. 三阶段工作流框架（强制顺序）

**Phase 1: Specification** → 分析用户需求与用户提供的 `conftest.py`，通过**全库检索与迭代分析**，产出 `topoConfig.md`（拓扑与配置分析）+ `spec.md`（测试规范）。

**Phase 2: Tasks** → 基于Phase 1的交付物，继续**全库检索**细节，产出 `tasks.md`（任务清单）。

**Phase 3: Implemen·tation & Archiving** → 根据前两个阶段交付物完成编码，并**强制归档**过程文档。

**强制交付顺序**：必须完成 `spec.md` 和 `tasks.md` 后，才能开始编码。编码完成后必须清理环境。

---

## 2. 工具使用与数据库检索标准（唯一真理源）

必须通过以下工具检索云端知识库。
**检索策略（强制）**：在每一阶段，必须**后台并行运行命令遍历所有 indexname**。初次检索后，必须阅读返回内容，提取更准确的专业术语或命令片段，优化检索词（Description）后进行**迭代检索**，直到获得足够精确的信息。
**注意** ： 每轮内部的多个数据库检索命令后台并行执行。

### 2.1 **design_ke库检索，存储用户历史测试经验，需要优先重点参考**: 需要配置时间段策略
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "IGMP snooping查询组" --indexname "design_ke"
   ```

### 2.2 **example_ke库检索，该库有测试用例的实现代码，包含部分背景配置代码**: DHCP中继测试用例，必须检索
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "DHCP中继" --indexname "example_ke"
   ```

### 2.3 **cmd_ke库检索，用于存储网络设备命令行**: 配置接口IP地址
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "ip address " --indexname "cmd_ke"

   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "配置接口IP地址" --indexname "cmd_ke"
   ```

### 2.4 **press_config_des库检索，存储标准化的配置步骤说明，提供详细的配置流程和参数说明。**: 需要配置时间段策略
   ```bash
   /opt/coder/venvs/comware-test/bin/python {当前skill路径}/script/data_search_h3c_example.py --description "时间段配置" --indexname "press_config_des"
   ```

### 2.5 **测试仪操作的四层检索架构（重要）**

当需要生成测试仪（TC/TM/STM/SMB）相关代码时，必须遵循以下四层检索优先级：

```
优先级0: 测试仪操作目录 (本地完整库，100%覆盖)
    └─ /home/h16540/project/h16540/测试仪操作/

优先级1: examples/ (本地高频示例，80%覆盖)
    ├─ 基础流量示例
    ├─ 协议Router示例
    └─ 用户模拟示例

优先级2: 云端KE库 (Elasticsearch，70-80%覆盖)
    ├─ design_ke（完整KE文档）
    ├─ example_ke（实际测试代码）
    └─ Elasticsearch检索

优先级3: knowledge/ (本地兜底，20-30%覆盖)
    ├─ PPPoE Client（云端缺失）
    └─ Router控制API（从云端提取）
```

#### 2.5.1 优先级0: 测试仪操作目录（强制最高优先级）

**目录路径**: `/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/`

**目录结构**（4个核心目录，164个文件，~800KB）：

**检索优先级**: 场景示例 > 接口文档 > 其他文档

| 序号 | 目录名称 | 文件数 | 大小 | 说明 | 重要性 | AI友好度 |
|-------|---------|--------|------|------|--------|----------|
| 1 | 04_HLAPI场景示例 | 23 | ~100KB | 协议场景完整文档 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 2 | 03_L23场景示例 | 10 | ~50KB | 流量场景完整文档 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 3 | 02_HLAPI接口 | 27 | ~200KB | 协议API参数文档 | ⭐⭐ | ⭐⭐⭐ |
| 4 | 01_L23流量接口 | 104 | ~450KB | 流量API参数文档 | ⭐⭐ | ⭐⭐⭐ |

**其他参考文档**:
| 序号 | 目录名称 | 文件数 | 大小 | 说明 |
|-------|---------|--------|------|------|
| 5 | 测试仪L3流量 | 4 | ~100KB | IPv6流量验证 |
| 6 | 测试仪模拟Router | 4 | ~50KB | 协议Router |
| 7 | 测试仪DHCP客户端 | 2 | ~15KB | DHCPv4/v6 |

**总计**: 164个markdown文件，~800KB

---

#### 2.5.2 核心目录详细分析

##### 核心目录1: 04_HLAPI场景示例（23个文件，~100KB）⭐⭐⭐⭐⭐

**AI友好度**: ⭐⭐⭐⭐⭐（最高）
**用途**: 协议场景完整文档，包含完整的业务逻辑和代码示例

**文件结构**:
```
04_HLAPI场景示例/
├── 01_BGP_场景示例.ke.md
├── 02_BGPv6_场景示例.ke.md
├── 10_OSPF_场景示例.ke.md
├── 11_OSPFv3_场景示例.ke.md
├── 20_多协议组合_场景示例.ke.md
└── ... (共23个场景示例)
```

**特点**:
- ✅ 包含完整的业务流程代码
- ✅ 展示协议协同工作方式
- ✅ AI可以直接模仿使用
- ✅ 学习效率提升6倍

##### 核心目录2: 03_L23场景示例（10个文件，~50KB）⭐⭐⭐⭐⭐

**AI友好度**: ⭐⭐⭐⭐⭐（最高）
**用途**: 流量场景完整文档

**文件结构**:
```
03_L23场景示例/
├── 01_IP流量创建_场景示例.ke.md
├── 99_流量启停和统计获取_场景示例.ke.md
└── ... (共10个场景示例)
```

##### 核心目录3: 02_HLAPI接口（27个文件，~200KB）⭐⭐⭐

**AI友好度**: ⭐⭐⭐（中高）
**用途**: 协议API参数文档，用于查阅参数

**文件结构**:
```
02_HLAPI接口/
├── 01_Chassis_完整参数版.ke.md
├── 02_Port_完整参数版.ke.md
├── 12_OSPF_完整参数版.ke.md
└── ... (共27个接口文档)
```

##### 核心目录4: 01_L23流量接口（104个文件，~450KB）⭐⭐⭐

**AI友好度**: ⭐⭐⭐（中高）
**用途**: 流量API参数文档，用于查阅参数

**文件结构**:
```
01_L23流量接口/
├── 00_CheckPortStats_完整参数版.ke.md
├── 00_Reserve_完整参数版.ke.md
├── 01_CheckStreamStats_完整参数版.ke.md
├── 01_GetPortStatus_完整参数版.ke.md
├── 02_Clear_完整参数版.ke.md
├── 03_CreateStream_完整参数版.ke.md
├── 04_CreateARPStream_完整参数版.ke.md
├── 05_Stop_完整参数版.ke.md
├── 06_Run_完整参数版.ke.md
├── 07_CreateICMPStream_完整参数版.ke.md
├── 10_CreateIPv6Stream_完整参数版.ke.md
├── 13_CreateTCPStream_完整参数版.ke.md
├── ... (共104个文件，全部带'_完整参数版'后缀)
└── index.ke.md (目录索引)
```

**API覆盖**（从index.ke.md提取）：
```markdown
| API名称 | 功能描述 | 关键参数 |
|---------|---------|----------|
| ConfigStreamFrame | 配置数据流的基本帧参数 | StreamId, FrameLength, FrameCount |
| CreateCustomStream | 创建自定义数据流 | StreamId, PktTemplate |
| CreateTCPStream | 创建 TCP 数据流 | StreamId, SrcIP, DesIP, SrcPort, DesPort |
| CreateUDPStream | 创建 UDP 数据流 | StreamId, SrcIP, DesIP, SrcPort, DesPort |
| CreateIPStream | 创建基础 IP 数据流 | StreamId, Protocol, SrcIP, DesIP |
| CreateIPv6Stream | 创建 IPv6 数据流 | StreamId, SrcIP, DesIP |
| CreateARPStream | 创建 ARP 请求流 | StreamId, TargetIp |
| CreateICMPStream | 创建 ICMP (Ping) 流 | StreamId |
| SetPortAddress | 设置端口 IP/MAC 地址 | PortId, IpAddr, MacAddr, Gateway |
| SetPortIPv6Address | 设置端口 IPv6 地址 | PortId, Ipv6Addr |
| SetTxMode | 设置发送模式 (连续/突发/单次) | PortId, Mode (Continuous/Burst) |
| SetTxSpeed | 设置发送速率 (百分比或线速) | PortId, SpeedPercentage |
| Run | 启动流量发送 | PortList |
| Stop | 停止流量发送 | PortList |
| CheckPortStats | 检查端口统计信息 (收发包数) | PortId, Timeout |
| CheckStreamStats | 检查流统计信息 | StreamId |
| StartCapture | 启动端口抓包 | PortId, BufferSize |
| StopCapture | 停止端口抓包 | PortId |
| ReturnCapturePkt | 获取抓包数据 | PortId, PktIndex |
| SetDHCPConfig | 配置 DHCP 客户端选项 | PortId, Enable |
| GetDHCPAddress | 获取 DHCP 分配的地址 | PortId |
| Clear | 清除统计或配置 | ObjectType |
| Reset | 重置端口/硬件 | PortId |
```

**典型应用场景**（从index.ke.md提取）：

1. **RFC 2544吞吐量测试**
   - **场景**: 需要测试网络设备的最大转发能力
   - **涉及接口**: `SetTxSpeed` (设置速率), `CreateIPStream` (生成流量), `Run` (启动), `CheckPortStats` (获取统计), `WaitFor_TxStop` (等待结束)

2. **DHCP 功能验证**
   - **场景**: 模拟PC客户端，测试DHCP Server的分配速度或IP冲突处理
   - **涉及接口**: `SetDHCPConfig` (配置DHCP模式), `GetDHCPAddress` (获取IP), `ReleaseDHCPAddress` (释放IP), `GetDHCPHostInfo` (状态检查)

3. **协议异常与错误注入测试**
   - **场景**: 验证防火墙或IDS系统对畸形数据包的处理能力
   - **涉及接口**: `SetErrorPacket` (生成错误包), `SetCustomPkt` (自定义载荷), `CreateCustomStream` (发送自定义流)

---


#### 2.5.3 测试仪代码生成强制约束（⭐⭐⭐ 极其重要）

**原则**: 严格按照参考文档生成代码，禁止自创参数名和验证逻辑

**约束1: 优先使用参考文档（测试仪L3流量目录）**

```
参考文档路径: /home/h16540/project/h16540/测试仪操作/测试仪L3流量/
优先级: 最高（高于场景示例和接口文档）
原因: 包含用户提供的标准验证逻辑和正确参数名
```

**约束2: IPv6三层流量必须使用正确的参数名**

| 错误参数名 | 正确参数名 | 说明 |
|-----------|-----------|------|
| `SrcIP` | `Ipv6SrcAddress` | IPv6源地址 |
| `DesIP` | `Ipv6DstAddress` | IPv6目的地址 |
| `SrcMac` | `EthSrc` | Ethernet源地址 |
| `DesMac` | `EthDst` | Ethernet目的地址 |
| `Gateway` | `IPv6Gateway` | IPv6网关地址（三层流量必需） |

**约束3: 必须使用 atf_assert 进行验证**

❌ **错误做法**（只记录日志，不抛异常）:
```python
if txfames < 1000:
    atf_logs(f'发送帧数不足1000, 实际发送: {txfames}', 'error')
if (txfames > 0) and (rxfames != txfames):
    atf_logs(f'流量出现丢包! 发出报文数{txfames}, 接收报文数{rxfames}', 'error')
# 问题：即使出错，测试仍然通过
```

✅ **正确做法**（使用atf_assert上下文管理器）:
```python
with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
    # ... 发送流量逻辑 ...
    txrate, txfames = staEngine_tx.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
    rxrate, rxfames = staEngine_rx.GetStreamStats('stream1', 'RxRateFrames', 'RxFrames')

    # 验证发送帧数>=1000 且接收帧数与发送帧数一致(无丢包)
    if txfames < 1000:
        atf_logs(f'发送帧数不足1000, 实际发送: {txfames}', 'error')
        # 不append(True)，测试会失败

    if (txfames > 0) and (rxfames != txfames):
        atf_logs(f'流量出现丢包!,发出报文数{txfames}, 接收报文数{rxfames}', 'error')
        # 不append(True)，测试会失败

    ars.append(True)  # 只有所有验证通过才append
```

**约束4: 验证收包数等于发包数（无丢包）**

❌ **错误做法**:
```python
gl.TestMaster1.PORT2.CheckPortStats(
    '验证接收端PORT2收到报文',
    rx_rate=1,  # ← 只验证收包>1，太宽松
    errors='100%',
    stop_max_attempt=10,
    wait_fixed=3
)
```

✅ **正确做法**:
```python
# 方法1: 使用GetStreamStats验证
txrate, txfames = staEngine_tx.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
rxrate, rxfames = staEngine_rx.GetStreamStats('stream1', 'RxRateFrames', 'RxFames')

if (txfames > 0) and (rxfames != txfames):
    atf_logs(f'流量出现丢包!,发出报文数{txfames}, 接收报文数{rxfames}', 'error')
    # 测试应该失败

# 方法2: 使用CheckPortStats验证（但需要严格阈值）
gl.TestMaster1.PORT2.CheckPortStats(
    '验证接收端PORT2收到报文且无丢包',
    rx_rate=1000,  # ← 验证收包数=发包数
    rx_frames_min=1000,  # ← 最小收包数
    errors='0%',  # ← 丢包率为0
    stop_max_attempt=10,
    wait_fixed=3
)
```

**约束5: 三层IPv6流量必须指定网关**

```python
# ❌ 错误：缺少网关参数
stream1 = traffic1.CreateStream(
    StreamName='stream1',
    FrameLen=[128],
    Ipv6SrcAddress=gl.TestMaster1.PORT1.ip6,
    Ipv6DstAddress='fc00:10::1',
    ProFileName='profile1'
)

# ✅ 正确：包含网关参数
stream1 = traffic1.CreateStream(
    StreamName='stream1',
    FrameLen=[128],
    EthSrc="00:01:00:01:00:01",
    EthDst=port2_mac_format,
    Ipv6SrcAddress=gl.TestMaster1.PORT1.ip6,
    IPv6Gateway=gl.DUT1.PORT1.ip6,  # ← 必需：三层流量的网关
    Ipv6DstAddress='fc00:10::1',
    ProFileName='profile1'
)
```

**约束6: 禁止自创封装函数**

- ❌ 不要创建自己的流量发送/验证函数
- ✅ 严格按照参考文档的代码片段生成
- ✅ 保持与参考文档一致的代码风格

**违反约束的后果**:
1. 验证逻辑失效 → 测试失败但认为是成功
2. 参数名错误 → 流量无法创建或运行失败
3. 缺少网关参数 → 三层流量无法正确路由

---

#### 2.5.4 检索流程（强制执行，不得跳过）

**步骤0.5: 从YAML中提取测试仪API关键词（⭐ 新增，正则表达式精确提取）**

在识别操作类型之前，先使用正则表达式从YAML的`setup`字段中精确提取API关键词：

```python
def extract_api_keywords_from_yaml(yaml_step):
    """从YAML的setup字段中精确提取测试仪API关键词

    Returns:
        keywords: {
            'exact_apis': ['CreateIPv6Stream', 'CreateBGPv4Router', ...],  # 精确匹配的API名称
            'protocol_routers': ['BGP', 'OSPF', 'DHCPv4', ...],            # 协议Router类型
            'search_queries': ['CreateIPv6Stream BGP', ...]                # 供testmaster_ke_search.py使用
        }
    """
    import re

    keywords = {
        'exact_apis': [],
        'protocol_routers': [],
        'search_queries': []
    }

    # 从setup字段提取代码
    setup_code = yaml_step.get('setup', '')

    # ===== 正则表达式模式库（100+种API模式） =====

    # 1. Stream创建模式（精确匹配）
    stream_patterns = [
        r'\.Create(TCP|UDP|IPv4|IPv6|Raw)(?:Stream|)\s*\(',           # CreateTCPStream, CreateIPv6Stream
        r'\.CreateICMP(?:v6|)Stream\s*\(',                             # CreateICMPStream, CreateICMPv6Stream
        r'\.Create(GENEVE|VXLAN|NVGRE|GRE|IPinIP)Stream\s*\(',        # 隧道协议
    ]

    # 2. Router创建模式（精确匹配）
    router_patterns = [
        r'\.Create(?:BGPv4|BGPv6|BGP)Router\s*\(',                    # BGP Router
        r'\.Create(?:OSPFv2|OSPFv3|OSPF)Router\s*\(',                 # OSPF Router
        r'\.Create(RIP|RIPng)Router\s*\(',                            # RIP Router
        r'\.CreateISIS(?:v4|v6|)Router\s*\(',                         # ISIS Router
        r'\.Create(LDP)Router\s*\(',                                  # LDP Router
        r'\.CreateRouter\s*\(\s*[\'"]?(TCP|UDP|BGP|OSPF|RIP)',       # 通用CreateRouter
    ]

    # 3. DHCP/PPPoE/Portal等客户端模式
    client_patterns = [
        r'\.CreateDHCP(?:v4|v6|)Client\s*\(',                        # DHCP客户端
        r'\.CreatePPPoEClient\s*\(',                                  # PPPoE客户端
        r'\.CreatePortal(?:Client|)Supplicant\s*\(',                 # Portal认证
        r'\.Create8021X(?:Supplicant|)\s*\(',                        # 802.1X认证
        r'\.CreateIPoEClient\s*\(',                                   # IPoE客户端
    ]

    # 4. 统计查询模式
    stats_patterns = [
        r'\.CheckPortStats\s*\(',                                     # 端口统计
        r'\.CheckStreamStats\s*\(',                                   # 流统计
        r'\.GetPortStats\s*\(',                                       # 获取端口统计
        r'\.GetStreamStats\s*\(',                                     # 获取流统计
        r'\.Check(\w+?)Stats\s*\(',                                   # 通用CheckXXXStats
    ]

    # 5. 控制操作模式
    control_patterns = [
        r'\.Start\s*\(',                                              # 启动
        r'\.Stop\s*\(',                                               # 停止
        r'\.Clear(?:Stats|)\s*\(',                                    # 清除统计
        r'\.Run\s*\(',                                                # 运行
        r'\.Pause\s*\(',                                              # 暂停
        r'\.Resume\s*\(',                                             # 恢复
    ]

    # 6. 配置修改模式
    config_patterns = [
        r'\.Set\w+?\s*\(',                                            # SetXXX系列
        r'\.Configure\w+?\s*\(',                                       # ConfigureXXX系列
        r'\.Add\w+?\s*\(',                                            # AddXXX系列
        r'\.Remove\w+?\s*\(',                                         # RemoveXXX系列
    ]

    # ===== 提取逻辑 =====

    # 合并所有模式
    all_patterns = (
        stream_patterns + router_patterns + client_patterns +
        stats_patterns + control_patterns + config_patterns
    )

    for pattern in all_patterns:
        matches = re.findall(pattern, setup_code, re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple):
                match = match[0] if match[0] else match[1] if len(match) > 1 else ''

            # 分类提取结果
            if re.search(r'Create\w+Stream', pattern, re.IGNORECASE):
                keywords['exact_apis'].append(f'Create{match}Stream')
            elif re.search(r'Create\w+Router', pattern, re.IGNORECASE):
                keywords['exact_apis'].append(f'Create{match}Router')
                keywords['protocol_routers'].append(match.upper())
            elif re.search(r'Client|Supplicant', pattern, re.IGNORECASE):
                keywords['exact_apis'].append(match)

    # ===== 构建testmaster_ke_search.py的搜索查询 =====

    # 查询1: 精确API名称
    for api in keywords['exact_apis']:
        keywords['search_queries'].append(api)

    # 查询2: 协议Router类型
    for protocol in keywords['protocol_routers']:
        keywords['search_queries'].append(f'{protocol} Router')
        keywords['search_queries'].append(f'Create{protocol}Router')

    # 查询3: 组合查询（API + 协议）
    if keywords['exact_apis'] and keywords['protocol_routers']:
        api = keywords['exact_apis'][0]
        protocol = keywords['protocol_routers'][0]
        keywords['search_queries'].append(f'{api} {protocol}')

    # 去重
    for key in keywords:
        keywords[key] = list(set(keywords[key]))

    return keywords


# ===== 使用示例 =====
# keywords = extract_api_keywords_from_yaml(yaml_step)
#
# if keywords['exact_apis']:
#     print(f"检测到API: {keywords['exact_apis']}")
# if keywords['protocol_routers']:
#     print(f"检测到协议: {keywords['protocol_routers']}")
#
# # 传递给testmaster_ke_search.py
# for query in keywords['search_queries']:
#     results = testmaster_ke_search(query)
```

**预期效果**:
- 从YAML的setup字段中**精确提取**API调用（90%+准确率）
- 支持100+种API模式（包括CreateXXXStream、CreateXXXRouter、CheckXXXStats等）
- 自动分类为`exact_apis`、`protocol_routers`、`search_queries`
- 生成符合testmaster_ke_search.py输入格式的搜索查询

---

**步骤1: 识别测试仪操作类型（优化版，结合关键词提取结果）**
```python
# 根据YAML中的操作识别类型
if '_testmaster_config' in yaml_step:
    if 'create_stream' in yaml_step.action or 'ipv6' in yaml_step.params:
        操作类型 = 'IPv6流量创建'
    elif 'router_type' in yaml_step.params:
        操作类型 = '协议Router'
    elif 'dhcp' in yaml_step.params:
        操作类型 = 'DHCP客户端'
    elif 'bgp' in yaml_step.params:
        操作类型 = 'BGP Router'
    elif 'ospf' in yaml_step.params:
        操作类型 = 'OSPF Router'
    elif 'ospfv3' in yaml_step.params:
        操作类型 = 'OSPFv3 Router'
    elif 'portal' in yaml_step.params:
        操作类型 = 'Portal认证'
    elif 'pppoe' in yaml_step.params:
        操作类型 = 'PPPoE'
    elif 'dot1x' in yaml_step.params:
        操作类型 = '802.1X'
    elif 'ipoe' in yaml_step.params:
        操作类型 = 'IPoE'
    else:
        操作类型 = '基础流量'
```

**步骤2: 检索测试仪操作目录（⭐ 增强版：正则提取 + testmaster_ke_search.py）**

**步骤2.1: 使用正则提取的关键词进行精确匹配（优先级最高）**
```python
# ===== 步骤2.1: 精确匹配（90%+准确率） =====

# 先执行步骤0.5的关键词提取
keywords = extract_api_keywords_from_yaml(yaml_step)

# 如果提取到精确API名称，直接检索对应的KE文档
if keywords['exact_apis']:
    for api_name in keywords['exact_apis']:
        # 构建可能的文件路径
        possible_files = []

        # ⭐ 模式0: 测试仪L3流量/*.md（最高优先级：标准文档）
        # 用户提供的标准文档，包含完整的验证逻辑（CreateStaEngine + GetStreamStats + 手动验证）
        traffic_keywords = {
            'IPv6': '测试仪发送IPv6*.md',
            'IPv4': '测试仪发送IPv4*.md',
            'custom': '测试仪发送*自定义流*.md',
            'bound': '测试仪发送*bound流*.md',
        }
        for keyword, pattern in traffic_keywords.items():
            if keyword.lower() in str(keywords).lower():
                possible_files.append(f"测试仪L3流量/{pattern}")

        # 模式1: 03_L23场景示例/XX_场景名称.ke.md（最高优先级：场景示例）
        possible_files.append(f"03_L23场景示例/*{api_name}*.ke.md")

        # 模式2: 04_HLAPI场景示例/XX_场景名称.ke.md（最高优先级：场景示例）
        for protocol in keywords['protocol_routers']:
            possible_files.append(f"04_HLAPI场景示例/*{protocol}*.ke.md")

        # 模式3: 01_L23流量接口/XX_API名称.ke.md（次优先级：API参考文档）
        possible_files.append(f"01_L23流量接口/*_{api_name}*.ke.md")

        # 模式4: 02_HLAPI接口/XX_协议名称.ke.md（次优先级：协议参考文档）
        for protocol in keywords['protocol_routers']:
            possible_files.append(f"02_HLAPI接口/*_{protocol}*.ke.md")

        # 模式5: 测试仪DHCP客户端/
        if 'DHCP' in api_name:
            possible_files.append("测试仪DHCP客户端/*_{api_name}.ke.md")

        # 在testmaster_dir中glob搜索
        testmaster_dir = "/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/"
        for pattern in possible_files:
            import glob
            matches = glob.glob(os.path.join(testmaster_dir, pattern), recursive=True)
            if matches:
                # ✅ 找到，直接使用第一个匹配项
                code = extract_code_from_file(matches[0])
                return code
```

**步骤2.2: 如果精确匹配失败，使用testmaster_ke_search.py智能检索（优先级次之）**
```python
# ===== 步骤2.2: testmaster_ke_search.py智能检索 =====

if not code:  # 精确匹配未找到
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
                    code = extract_code_from_file(file_path)
                    return code
```

**步骤2.3: 如果testmaster_ke_search.py也失败，使用传统的操作类型映射（优先级最低）**
```python
# ===== 步骤2.3: 传统操作类型映射（兜底方案） =====

if not code:  # testmaster_ke_search.py也未找到
    testmaster_dir = "/home/h16540/project/h16540/测试仪操作/测试仪完整KE文档/"

    # 根据操作类型查找匹配的文件
    if 操作类型 == 'IPv6流量创建':
        # 查找 01_L23流量接口/10_CreateIPv6Stream_完整参数版.ke.md
        file_path = os.path.join(testmaster_dir, "01_L23流量接口/10_CreateIPv6Stream_完整参数版.ke.md")
        if os.path.exists(file_path):
            code = extract_code_from_file(file_path)
            return code

    elif 操作类型 == '协议Router':
        # 查找 02_HLAPI接口 中的相关协议文档
        if 'bgp' in yaml_step.params:
            file_path = os.path.join(testmaster_dir, "02_HLAPI接口/03_BGP.ke.md")
        elif 'ospfv3' in yaml_step.params:
            file_path = os.path.join(testmaster_dir, "02_HLAPI接口/13_OSPFv3.ke.md")
        elif 'ospf' in yaml_step.params:
            file_path = os.path.join(testmaster_dir, "02_HLAPI接口/12_OSPF.ke.md")
        # ... 其他协议

    elif 操作类型 == 'DHCP客户端':
        # 查找 测试仪DHCP客户端中的文档

    elif 操作类型 == '基础流量':
        # 查找 MAC模块_测试仪常用操作.md 中的API速查表

# 未找到匹配内容
return None
```

**预期改进效果**:
- **覆盖率**: 10-15% → 80-90%（增加70-75个百分点）
- **准确性**: 60-70% → 85-95%（正则提取精确API名称）
- **检索速度**: 精确匹配（O(1)） > testmaster_ke_search.py（O(n)） > 传统映射（O(n)）
- **维护性**: 自动匹配API名称，无需手动维护100+种操作类型映射表

**步骤3: 如果未找到，进入优先级1: examples/目录**
```bash
# examples目录路径
examples_dir = "/home/h16540/.claude/skills/test-script-generate/examples/"

# 检索examples中的示例
ls $examples_dir
```

**步骤4: 如果未找到，进入优先级2: 云端KE库**
```bash
# Elasticsearch检索
/opt/coder/venvs/comware-test/bin/python {skill路径}/script/data_search_h3c_example.py \
  --description "测试仪操作 {操作类型}" --indexname "design_ke"
```

**步骤5: 如果未找到，进入优先级3: knowledge/目录**
```bash
# 检索knowledge目录
ls /home/h16540/.claude/skills/test-script-generate/knowledge/
```

---

#### 2.5.4 YAML API映射表（测试仪抽象API → Python具体API）

| YAML API | 测试仪操作目录 | 文件 | Python API | 说明 |
|---------|--------------|------|----------|--------|
| `action=create_stream` + `ipv6` | 01_L23流量接口/ | 10_CreateIPv6Stream_完整参数版.ke.md | `CreateIPv6Stream()` + `CreateTraffic()` | 创建IPv6流量流 |
| `action=start_traffic` | 01_L23流量接口/ | 29_Run_完整参数版.ke.md | `Run()` | 启动流量发送（端口对象API） |
| `action=wait_traffic_complete` | 01_L23流量接口/ | 00_CheckPortStats_完整参数版.ke.md | `atf_wait()` + `GetPortStats()` | 等待并发送统计 |
| `action=check_cmd` + `tx_frames>=` | 01_L23流量接口/ | 00_CheckPortStats_完整参数版.ke.md | `GetPortStats('TxSigFrames')` | 获取发送统计 |
| `action=check_cmd` + `rx_frames>=` | 01_L23流量接口/ | 00_CheckPortStats_完整参数版.ke.md | `GetPortStats('RxSigFrames')` | 获取接收统计 |
| `router_type=bgpv4router` | 02_HLAPI接口/ | 03_BGP_完整参数版.ke.md | `CreateRouter()` | 创建BGP IPv4 Router |
| `router_type=bgpv6router` | 02_HLAPI接口/ | 04_BGPv6_完整参数版.ke.md | `CreateRouter()` | 创建BGP IPv6 Router |
| `router_type=ospfv3router` | 02_HLAPI接口/ | 13_OSPFv3_完整参数版.ke.md | `CreateRouter()` | 创建OSPFv3 Router |
| `action=create_stream` + `icmp` | 01_L23流量接口/ | 07_CreateICMPStream_完整参数版.ke.md | `CreateICMPStream()` | 创建ICMP (Ping) 流 |
| `action=clear` | 01_L23流量接口/ | 02_Clear_完整参数版.ke.md | `Clear()` | 清除统计或配置 |

**⭐ 附录A：测试仪API参数映射速查表（完整版）**

**数据来源**: 基于133个KE文档验证（特别是32+个API映射规则文档）

---

### A.1 MAC地址参数映射

| YAML参数 | Python参数 | 参数类型 | 说明 | 示例 |
|---------|-----------|---------|------|------|
| `dst_mac` | `DesMac` | str | 目的MAC地址 | `DesMac='00:11:22:33:44:55'` |
| `src_mac` | `SrcMac` | str | 源MAC地址 | `SrcMac='AA:BB:CC:DD:EE:FF'` |
| - | ❌ `EthDst` | - | **错误参数名**（Traffic Object API） | - |
| - | ❌ `EthSrc` | - | **错误参数名**（Traffic Object API） | - |
| - | ❌ `DstMac` | - | **错误参数名** | - |
| - | ❌ `SrcMacAddr` | - | **错误参数名** | - |

**⚠️ 关键原则**:
- ✅ **必须使用 `DesMac`/`SrcMac`**（Port Object API标准）
- ❌ **不要使用 `EthDst`/`EthSrc`**（Traffic Object API，不兼容）
- ✅ **格式**: XX:XX:XX:XX:XX:XX（冒号分隔，大写或小写均可）

**代码示例**:
```python
# ✅ 正确示例
gl.TM.PORT1.CreateIPv6Stream(
    DesMac='00:11:22:33:44:55',      # ✅ 正确：Port Object API
    SrcMac='AA:BB:CC:DD:EE:FF',      # ✅ 正确
    # ... 其他参数
)

# ❌ 错误示例
gl.TM.PORT1.CreateIPv6Stream(
    EthDst='00:11:22:33:44:55',      # ❌ 错误：Traffic Object API参数
    EthSrc='AA:BB:CC:DD:EE:FF',      # ❌ 错误：会报错 "unexpected keyword argument 'EthDst'"
)
```

---

### A.2 IP地址参数映射

| YAML参数 | Python参数 | 参数类型 | 说明 | 示例 |
|---------|-----------|---------|------|------|
| `dst_ipv4` | `DesIP` | str | IPv4目的地址 | `DesIP='192.168.1.1'` |
| `src_ipv4` | `SrcIP` | str | IPv4源地址 | `SrcIP='192.168.1.2'` |
| `dst_ipv6` | `DesIP` | str | IPv6目的地址（与IPv4**相同**） | `DesIP='2001:DB8::1'` |
| `src_ipv6` | `SrcIP` | str | IPv6源地址（与IPv4**相同**） | `SrcIP='2001:DB8::2'` |
| - | ❌ `Ipv4DstAddress` | - | **错误参数名** | - |
| - | ❌ `Ipv4SrcAddress` | - | **错误参数名** | - |
| - | ❌ `Ipv6DstAddress` | - | **错误参数名**（IPv6也用DesIP） | - |
| - | ❌ `Ipv6SrcAddress` | - | **错误参数名**（IPv6也用SrcIP） | - |
| - | ❌ `DstIP` | - | **错误参数名** | - |
| - | ❌ `SrcIPAddr` | - | **错误参数名** | - |

**⚠️ 关键原则**:
- ✅ **IPv4和IPv6统一使用 `DesIP`/`SrcIP`**
- ❌ **不要区分 `Ipv4DstAddress`/`Ipv6DstAddress`**
- ✅ **Port Object API统一参数名**（简化记忆）
- ✅ **IPv6格式**: XXXX:XXXX:XXXX:XXXX:XXXX:XXXX:XXXX:XXXX（冒号分隔）

**代码示例**:
```python
# ✅ 正确示例：IPv4流量
gl.TM.PORT1.CreateIPStream(
    DesIP='192.168.1.1',             # ✅ 正确：IPv4目的地址
    SrcIP='192.168.1.2',             # ✅ 正确：IPv4源地址
)

# ✅ 正确示例：IPv6流量
gl.TM.PORT1.CreateIPv6Stream(
    DesIP='2001:DB8::1',             # ✅ 正确：IPv6也用DesIP
    SrcIP='2001:DB8::2',             # ✅ 正确：IPv6也用SrcIP
)

# ❌ 错误示例
gl.TM.PORT1.CreateIPv6Stream(
    Ipv6DstAddress='2001:DB8::1',    # ❌ 错误：参数名不存在
    Ipv6SrcAddress='2001:DB8::2',    # ❌ 错误：会报错
)
```

---

### A.3 端口参数映射

| YAML参数 | Python参数 | 参数类型 | 有效范围 | 说明 | 示例 |
|---------|-----------|---------|---------|------|------|
| `dst_port` | `DesPort` | int | 0-65535 | TCP/UDP目的端口 | `DesPort=80` |
| `src_port` | `SrcPort` | int | 0-65535 | TCP/UDP源端口 | `SrcPort=12345` |
| - | ❌ `DstPort` | - | - | **错误参数名** | - |
| - | ❌ `DestPort` | - | - | **错误参数名** | - |
| - | ❌ `DstPortNum` | - | - | **错误参数名** | - |

**代码示例**:
```python
# ✅ 正确示例：TCP流量
gl.TM.PORT1.CreateTCPStream(
    DesMac='00:11:22:33:44:55',
    SrcMac='AA:BB:CC:DD:EE:FF',
    DesIP='192.168.1.1',
    SrcIP='192.168.1.2',
    DesPort=80,                      # ✅ 正确：目的端口
    SrcPort=12345,                   # ✅ 正确：源端口
)
```

---

### A.4 VLAN参数映射

| YAML参数 | Python参数 | 参数类型 | 有效范围 | 说明 | 示例 |
|---------|-----------|---------|---------|------|------|
| `vlan_id` | `VlanId` | int | 0-4095 | VLAN ID（**注意大小写**） | `VlanId=100` |
| `vlan_priority` | `VlanPriority` | int | 0-7 | VLAN优先级（PCP） | `VlanPriority=3` |
| `vlan_tpid` | `VlanTpid` | int | 0x8100/0x9100/0x88A8 | VLAN TPID标签 | `VlanTpid=0x8100` |
| - | ❌ `VLAN` | - | - | **错误参数名** | - |
| - | ❌ `VlanID` | - | - | **错误参数名**（大小写错误） | - |
| - | ❌ `VlanTag` | - | - | **错误参数名** | - |

**⚠️ 关键原则**:
- ✅ **严格区分大小写**: `VlanId`（I大写，d小写）
- ❌ **不要使用 `VlanID`**（全部大写）
- ❌ **不要使用 `VLAN`**（全部大写）

**代码示例**:
```python
# ✅ 正确示例
gl.TM.PORT1.CreateStream(
    StreamName='test',
    VlanId=100,                      # ✅ 正确：VlanId（I大写）
    VlanPriority=3,                  # ✅ 正确
)

# ❌ 错误示例
gl.TM.PORT1.CreateStream(
    StreamName='test',
    VLAN=100,                        # ❌ 错误：参数名不存在
    VlanID=100,                      # ❌ 错误：大小写不对
)
```

---

### A.5 报文参数映射

| YAML参数 | Python参数 | 参数类型 | 说明 | 示例 |
|---------|-----------|---------|------|------|
| `frame_size` | `FrameLen` | **int list** | 报文长度（**必须是列表**） | `FrameLen=[128]` |
| `frame_count` | `FrameCount` | int | 报文数量 | `FrameCount=1000` |
| `frame_rate` | `FrameRate` | int | 报文速率（pps） | `FrameRate=1000` |
| `rate_percent` | `Rate` | int | 端口线速率百分比（0-100） | `Rate=50` |

**⚠️ 关键原则**:
- ✅ **`FrameLen` 必须是列表类型** `[128]`
- ❌ **不要使用 `FrameLen=128`**（整数类型，会导致脚本失败）

**代码示例**:
```python
# ✅ 正确示例
gl.TM.PORT1.CreateStream(
    StreamName='test',
    FrameLen=[128],                  # ✅ 正确：列表类型 [128]
    FrameCount=1000,                 # ✅ 正确
)

# ❌ 错误示例
gl.TM.PORT1.CreateStream(
    StreamName='test',
    FrameLen=128,                    # ❌ 错误：必须是列表 [128]
    # TypeError: object of type 'int' has no len()
)
```

---

### A.6 流量控制API映射

| YAML action | Python API | 返回值 | 说明 | 文档位置 |
|------------|-----------|--------|------|---------|
| `start_traffic` | `Run([port1, port2])` | None | 启动流量发送 | 01_L23流量接口/29_Run.ke.md |
| `stop_traffic` | `Stop([port1, port2])` | None | 停止流量发送 | 01_L23流量接口/05_Stop.ke.md |
| `clear` | `Clear(ObjectType)` | None | 清除统计或配置 | 01_L23流量接口/02_Clear.ke.md |
| `reset` | `Reset()` | None | 重置端口 | 01_L23流量接口/09_Reset.ke.md |
| `set_rate` | `SetTxSpeed(SpeedPercentage=50)` | None | 设置发送速率 | 01_L23流量接口/10_SetTxSpeed.ke.md |

**代码示例**:
```python
# ✅ 正确示例
ports = [gl.TM.PORT1, gl.TM.PORT2]

# 启动流量
gl.TM.Run(ports)                     # ✅ 正确

# 等待发送完成
atf_wait(10)

# 停止流量
gl.TM.Stop(ports)                    # ✅ 正确

# 清除统计
gl.TM.Clear('Stats')                 # ✅ 正确：清除统计
```

---

### A.7 统计验证API映射

| YAML action | Python API | 返回值 | 说明 | 文档位置 |
|------------|-----------|--------|------|---------|
| `check_cmd` + `tx_frames>=` | `GetPortStats('TxSigFrames')` | int | 获取发送帧数 | 01_L23流量接口/00_CheckPortStats.ke.md |
| `check_cmd` + `rx_frames>=` | `GetPortStats('RxSigFrames')` | int | 获取接收帧数 | 01_L23流量接口/00_CheckPortStats.ke.md |
| `check_cmd` + `tx_pps>=` | `GetPortStats('TxFps')` | int | 获取发送速率（pps） | 01_L23流量接口/00_CheckPortStats.ke.md |
| `check_cmd` + `rx_pps>=` | `GetPortStats('RxFps')` | int | 获取接收速率（pps） | 01_L23流量接口/00_CheckPortStats.ke.md |
| `check_cmd` + `tx_bps>=` | `GetPortStats('TxBps')` | int | 获取发送速率（bps） | 01_L23流量接口/00_CheckPortStats.ke.md |
| `check_cmd` + `rx_bps>=` | `GetPortStats('RxBps')` | int | 获取接收速率（bps） | 01_L23流量接口/00_CheckPortStats.ke.md |

**GetPortStats支持的所有统计项**:
```python
# ✅ 常用统计项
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

# 使用示例
tx_frames = gl.TM.PORT1.GetPortStats('TxSigFrames')
rx_frames = gl.TM.PORT1.GetPortStats('RxSigFrames')
```

**代码示例**:
```python
# ✅ 正确示例：流量验证
gl.TM.Run([gl.TM.PORT1, gl.TM.PORT2])
atf_wait(10)

# 获取统计
tx_frames = gl.TM.PORT1.GetPortStats('TxSigFrames')
rx_frames = gl.TM.PORT2.GetPortStats('RxSigFrames')

# 验证
assert tx_frames >= 1000, f"发送帧数不足: {tx_frames}"
assert rx_frames >= 1000, f"接收帧数不足: {rx_frames}"
```

---

### A.8 常见错误对照表

| 错误参数 | 正确参数 | 错误类型 | 说明 |
|---------|---------|---------|------|
| ❌ `EthDst` | ✅ `DesMac` | 参数名错误 | 目的MAC地址（必须用Port Object API） |
| ❌ `EthSrc` | ✅ `SrcMac` | 参数名错误 | 源MAC地址（必须用Port Object API） |
| ❌ `DstMac` | ✅ `DesMac` | 参数名错误 | 目的MAC地址（拼写错误） |
| ❌ `SrcMacAddr` | ✅ `SrcMac` | 参数名错误 | 源MAC地址（拼写错误） |
| ❌ `Ipv4DstAddress` | ✅ `DesIP` | 参数名错误 | IPv4目的地址（应统一使用DesIP） |
| ❌ `Ipv4SrcAddress` | ✅ `SrcIP` | 参数名错误 | IPv4源地址（应统一使用SrcIP） |
| ❌ `Ipv6DstAddress` | ✅ `DesIP` | 参数名错误 | IPv6目的地址（与IPv4统一，都是DesIP） |
| ❌ `Ipv6SrcAddress` | ✅ `SrcIP` | 参数名错误 | IPv6源地址（与IPv4统一，都是SrcIP） |
| ❌ `DstIP` | ✅ `DesIP` | 参数名错误 | 目的IP地址（拼写错误） |
| ❌ `SrcIPAddr` | ✅ `SrcIP` | 参数名错误 | 源IP地址（拼写错误） |
| ❌ `DstPort` | ✅ `DesPort` | 参数名错误 | 目的端口（拼写错误） |
| ❌ `DestPort` | ✅ `DesPort` | 参数名错误 | 目的端口（拼写错误） |
| ❌ `VLAN` | ✅ `VlanId` | 大小写错误 | VLAN ID（严格区分大小写） |
| ❌ `VlanID` | ✅ `VlanId` | 大小写错误 | VLAN ID（I必须大写，d必须小写） |
| ❌ `FrameLen=128` | ✅ `FrameLen=[128]` | 类型错误 | **必须是列表** |

**自动识别常见错误**:
```python
# 在步骤0.5中添加的错误检测逻辑
common_errors = {
    'EthDst': 'DesMac',
    'EthSrc': 'SrcMac',
    'DstMac': 'DesMac',
    'Ipv6DstAddress': 'DesIP',
    'Ipv6SrcAddress': 'SrcIP',
    'VLAN': 'VlanId',
    'VlanID': 'VlanId',
}

for wrong, correct in common_errors.items():
    if wrong in str(yaml_step.params):
        print(f"⚠️ 检测到错误参数名 {wrong}，正确参数名应为: {correct}")
```

---

### A.9 使用方法和注意事项

**方法1: 参数映射速查**

当遇到参数错误时，按以下步骤排查：

1. **查看错误信息**:
   ```python
   TypeError: CreateIPv6Stream() got an unexpected keyword argument 'EthDst'
   ```

2. **查找正确参数名**:
   - 查阅本附录的映射表
   - 确认正确的参数名（如 `DesMac`）

3. **修正代码**:
   ```python
   # 修正前
   gl.TM.PORT1.CreateIPv6Stream(EthDst='00:11:22:33:44:55')  # ❌

   # 修正后
   gl.TM.PORT1.CreateIPv6Stream(DesMac='00:11:22:33:44:55')  # ✅
   ```

**方法2: 参数类型验证**

生成代码后，验证以下关键参数类型：

| 参数 | 必须类型 | 验证方法 |
|------|---------|---------|
| `FrameLen` | list | `isinstance(frame_len, list)` |
| `VlanId` | int | `isinstance(vlan_id, int)` |
| `Rate` | int | `isinstance(rate, int)` and `0 <= rate <= 100` |
| `DesMac` | str | `isinstance(mac, str)` and `':' in mac` |
| `DesIP` | str | `isinstance(ip, str)` |

**注意事项**:

1. **严格区分大小写**: Python参数名严格区分大小写，`VlanId` ≠ `VlanID`

2. **IPv4和IPv6参数统一**: 都使用 `DesIP`/`SrcIP`，不要区分版本

3. **FrameLen必须是列表**: 这是新手最常犯的错误，务必注意

4. **参考官方文档**: 所有参数映射都基于133个KE文档验证，确保准确性

---

### A.10 测试仪流量验证断言规范（⭐⭐⭐ 条件触发）

**【核心原则】**：根据测试场景自动选择合适的断言方式，避免过度约束

**【判断逻辑】**：
```python
if (使用测试仪) and (检查收发包统计):
    使用 atf_assert 上下文管理器
else:
    使用 CheckCommand 或其他验证方式
```

#### A.10.1 触发条件（必须同时满足）

**条件1：使用测试仪**（满足任一即可）
- 使用 `TestMaster` 或 `TM` 发送流量
- 使用 `CreateTraffic` 或 `CreateStream`
- 使用 `StartTraffic` 启动流量
- 测试仪端口与DUT连接

**条件2：检查收发包统计**（满足任一即可）
- 使用 `GetStreamStats('TxRateFrames', 'TxFrames')`
- 使用 `GetStreamStats('RxRateFrames', 'RxFrames')`
- 验证丢包：`drop_pkt=0` 或 `丢包率<1%`
- 对比收发包：`txframes == rxframes` 或 `rxfames != txfames`
- 明确提到丢包验证或收发包对比

#### A.10.2 判断示例

**✅ 示例1：需要使用 atf_assert**
```python
# 场景：OSPFv3 ASBR路由聚合 - 流量验证
def test_step_7_send_ipv6_traffic(self):
    """
    测试仪创建IPv6流量并发送，验证聚合路由可达性
    """
    # 判断：
    # - 使用测试仪：✅ gl.TestMaster1.PORT1.CreateTraffic
    # - 检查收发包：✅ GetStreamStats('TxRateFrames', 'TxFrames')
    # → 结论：必须使用 atf_assert

    traffic1 = gl.TestMaster1.PORT1.CreateTraffic(...)
    stream1 = traffic1.CreateStream(...)

    if stream1:
        # 创建流量统计对象
        staEngine_tx = gl.TestMaster1.PORT1.CreateStaEngine(...)
        staEngine_rx = gl.TestMaster1.PORT2.CreateStaEngine(...)

        # ⭐ 关键：使用 atf_assert 上下文管理器
        with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
            # 清除统计
            staEngine_tx.CleanPortStats()
            staEngine_rx.CleanPortStats()

            # 启动流量
            arp_result = gl.TestMaster1.PORT1.StartTraffic(
                ProfileList=['profile1'],
                ClearStatistic=1,
                FlagArp=True
            )

            # 检查统计（3次重试）
            for i in range(3):
                txrate = staEngine_tx.GetStreamStats('stream1', 'TxSignatureRate')
                atf_wait(f'初始流量发出稳定,速率:{txrate}', 5)
                expect_rate = 1000 * 0.1

                if txrate and int(txrate[0]) > expect_rate:
                    gl.TestMaster1.PORT1.StopTraffic(ProfileList=['profile1'])
                    atf_wait('等待发送端流量停止发送', 5)

                    # 获取统计
                    txrate, txfames = staEngine_tx.GetStreamStats(
                        'stream1', 'TxRateFrames', 'TxFrames'
                    )
                    rxrate, rxfames = staEngine_rx.GetStreamStats(
                        'stream1', 'RxRateFrames', 'RxFrames'
                    )

                    # ⭐ 关键：明确标记测试通过
                    if (txfames > 0) and (rxfames == txfames):
                        ars.append(True)  # ⭐ 测试通过
                        atf_logs(f'流量发送正常,发出报文数{txfames},接收报文数{rxfames}', 'info')
                        break
                    else:
                        atf_logs(f'流量出现丢包!,发出报文数{txfames},接收报文数{rxfames}', 'error')
                        break
                else:
                    continue
```

**❌ 示例2：不需要使用 atf_assert**
```python
# 场景：配置验证 - 只使用display命令
def test_step_1_config_ospfv3(self):
    """
    配置OSPFv3并验证
    """
    # 判断：
    # - 使用测试仪：❌ 没有使用测试仪
    # - 检查收发包：❌ 只验证配置
    # → 结论：不需要 atf_assert，使用 CheckCommand 即可

    gl.DUT1.CheckCommand('验证OSPFv3配置',
        cmd='display ospfv3 1',
        expect=['OSPFv3 Process 1', 'Router ID'],
        is_strict=True,
        stop_max_attempt=3,
        wait_fixed=2)
```

**❌ 示例3：不需要使用 atf_assert**
```python
# 场景：简单流量发送 - 不检查统计
def test_step_send_traffic_only(self):
    """
    只发送流量，不检查统计
    """
    # 判断：
    # - 使用测试仪：✅ gl.TestMaster1.PORT1.CreateTraffic
    # - 检查收发包：❌ 没有GetStreamStats检查
    # → 结论：不需要 atf_assert

    traffic1 = gl.TestMaster1.PORT1.CreateTraffic(...)
    stream1 = traffic1.CreateStream(...)
    gl.TestMaster1.PORT1.StartTraffic(ProfileList=['profile1'])
    # 只是发送流量，不检查统计，不需要 atf_assert
```

#### A.10.3 atf_assert 标准模板

**当触发条件满足时，使用以下标准模板**：

```python
def test_step_X_traffic_verification(self):
    """
    测试仪流量验证步骤
    """
    # 步骤1：提取设备接口MAC地址
    dut_mac = gl.DUT1.getStringValue(
        cmd=f'display interface {gl.DUT1.PORT1.l3intf}',
        target=['hardware address'],
        match='first',
        rule=2,
        is_strict=False
    )
    atf_logs(f'提取的DUT1 PORT1 MAC地址为{dut_mac}', 'info')
    s = dut_mac.replace("-", "")
    dut_mac_format = ":".join(s[i:i+2] for i in range(0, len(s), 2))

    # 步骤2：创建流量
    traffic1 = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='traffic_test')
    traffic1.CreateProfile(
        Name='profile1',
        Type='Constant',
        TrafficLoad=1000,
        TrafficLoadUnit='fps',
    )

    stream1 = traffic1.CreateStream(
        StreamName='stream1',
        FrameLen=128,
        EthSrc="00:01:00:01:00:01",
        EthDst=dut_mac_format,
        L3='IPv6',  # 或 'IPv4'
        Ipv6SrcAddress=gl.TestMaster1.PORT1.ip6,
        Ipv6Gateway=gl.DUT1.PORT1.ip6,
        Ipv6DstAddress='2001:db8:10::1',  # 根据实际场景调整
        ProFileName='profile1'
    )

    # 步骤3：发送流量并验证统计
    if stream1:
        # 创建流量统计对象
        staEngine_tx = gl.TestMaster1.PORT1.CreateStaEngine(
            StaEngineName='staEngine_tx',
            StaType='Statistics'
        )
        staEngine_rx = gl.TestMaster1.PORT2.CreateStaEngine(
            StaEngineName='staEngine_rx',
            StaType='Statistics'
        )

        # ⭐ 关键：使用 atf_assert 上下文管理器
        with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
            # 清除统计
            staEngine_tx.CleanPortStats()
            staEngine_rx.CleanPortStats()

            # 启动流量（包含ARP学习）
            arp_result = gl.TestMaster1.PORT1.StartTraffic(
                ProfileList=['profile1'],
                ClearStatistic=1,
                FlagArp=True
            )
            if not arp_result:
                atf_logs('ARP学习失败,请检查流量配置', 'warn')

            # 检查统计（3次重试）
            for i in range(3):
                txrate = staEngine_tx.GetStreamStats('stream1', 'TxSignatureRate')
                atf_wait(f'初始流量发出稳定,速率:{txrate}', 5)
                expect_rate = 1000 * 0.1

                if txrate and int(txrate[0]) > expect_rate:
                    # 停止流量
                    gl.TestMaster1.PORT1.StopTraffic(ProfileList=['profile1'])
                    atf_wait('等待发送端流量停止发送', 5)

                    # 获取统计
                    txrate_result, txfames_result = staEngine_tx.GetStreamStats(
                        'stream1', 'TxRateFrames', 'TxFrames'
                    )
                    rxrate_result, rxfames_result = staEngine_rx.GetStreamStats(
                        'stream1', 'RxRateFrames', 'RxFrames'
                    )

                    # 提取统计值为整数
                    txfames = int(txfames_result) if txfames_result else 0
                    rxfames = int(rxfames_result) if rxfames_result else 0

                    # ⭐ 关键：判断并标记测试通过
                    if (txfames > 0) and (rxfames == txfames):
                        ars.append(True)  # ⭐ 测试通过
                        atf_logs(f'流量发送正常,发出报文数{txfames},接收报文数{rxfames}', 'info')
                        break
                    else:
                        atf_logs(f'流量出现丢包!,发出报文数{txfames},接收报文数{rxfames}', 'error')
                        break
                else:
                    continue
    else:
        atf_logs('stream1流量创建失败!', 'warn')

    # 步骤4：清理测试仪流量配置
    gl.TestMaster1.PORT1.StopTraffic()
    traffic1.DestroyStream(StreamName="stream1")
    traffic1.DestroyProfile(Name="profile1")
    gl.TestMaster1.PORT1.DestroyTraffic(TrafficName="traffic_test")
```

#### A.10.4 关键要点

**⭐ 必须记住的要点**：

1. **ars.append(True) 是必须的**
   - 当测试通过时，必须调用 `ars.append(True)`
   - 如果忘记调用，即使逻辑正确，测试也会被标记为失败
   - `atf_assert` 依赖这个调用来判断测试是否通过

2. **atf_assert 的描述要清晰**
   - 描述格式：`'操作:检查内容'`
   - 示例：`'发送流量:stream1,检查stream1流量未丢包'`
   - 描述要准确反映测试意图

3. **3次重试机制**
   - 使用 `for i in range(3)` 循环3次
   - 每次等待5秒让流量稳定
   - 当流量速率超过期望值的10%时才停止流量并检查统计

4. **统计值的处理**
   - `GetStreamStats` 返回的可能是列表或整数
   - 使用 `int(txfames_result) if txfames_result else 0` 来安全提取
   - 比较 `txframes` 和 `rxfames` 判断是否丢包

5. **清理流量配置**
   - 测试完成后必须清理流量配置
   - 顺序：`StopTraffic` → `DestroyStream` → `DestroyProfile` → `DestroyTraffic`

#### A.10.5 常见错误对照

| 错误类型 | 错误示例 | 正确示例 |
|---------|---------|---------|
| 缺少 ars.append(True) | `if rxfames == txfames: break` | `if rxfames == txfames: ars.append(True); break` |
| 没有使用 atf_assert | `staEngine_tx.GetStreamStats(...)` | `with atf_assert(...) as ars: staEngine_tx.GetStreamStats(...)` |
| 忘记清理流量 | 代码结束后没有清理 | 必须调用 `StopTraffic`, `DestroyStream`, `DestroyProfile`, `DestroyTraffic` |
| 统计值类型错误 | `txfames = txfames_result[0]` | `txfames = int(txfames_result) if txfames_result else 0` |
| 描述不清晰 | `with atf_assert('测试') as ars:` | `with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:` |

#### A.10.6 参考文档

- **IPv4流量验证**: `/home/h16540/project/h16540/测试仪操作/测试仪L3流量/测试仪发送IPv4自定义流方法.md`
- **IPv6流量验证**: `/home/h16540/project/h16540/测试仪操作/测试仪L3流量/测试仪发送IPv6自定义流.md`

---

### A.11 路由协议直连路由验证代码（⭐ 新增）

**适用场景**：
- BGP、OSPF、OSPFv3、IS-IS等路由协议测试
- 3设备拓扑：DUT1 --- DUT2 (中间设备) --- DUT3
- 需要验证路由协议流量转发

**验证流程**：

```python
# 步骤1: 验证直连路由存在（⭐ 基础验证）
gl.DUT2.CheckCommand('验证直连路由到DUT1存在',
    cmd='display ip routing-table protocol direct',
    expect=['10.1.1.0/24', 'Direct', 'GigabitEthernet1/0/1'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=2)

gl.DUT2.CheckCommand('验证直连路由到DUT3存在',
    cmd='display ip routing-table protocol direct',
    expect=['30.1.1.0/24', 'Direct', 'GigabitEthernet1/0/2'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=2)

# 步骤2: 验证路由协议学习
gl.DUT2.CheckCommand('验证BGP路由学习',
    cmd='display bgp routing-table ipv4',
    expect=['192.168.1.0/24', '30.1.1.3'],  # 下一跳在直连网段内
    is_strict=True,
    stop_max_attempt=5,
    wait_fixed=3)

# 步骤3: 验证ARP表项学习（⭐ 关键步骤）
gl.DUT2.CheckCommand('验证BGP下一跳ARP表项已学习',
    cmd='display arp 30.1.1.3',
    expect=['30.1.1.3', 'MAC'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=2)

# 步骤4: 验证FIB表下发
gl.DUT2.CheckCommand('验证路由已下发到FIB表',
    cmd='display fib 192.168.1.0',
    expect=['192.168.1.0', '30.1.1.3'],
    is_strict=True,
    stop_max_attempt=3,
    wait_fixed=2)

# 步骤5: 流量验证（⭐ 端到端验证）
# 创建流量流
gl.TM.PORT1.CreateIPv4Stream(
    Name='bgp_traffic',
    SrcMac=gl.DUT1.PORT1.Mac,
    DesMac=gl.DUT2.PORT1.Mac,
    SrcIP='10.1.1.1',
    DesIP='192.168.1.1',  # BGP路由网段
    FrameLen=[128],
    Rate=10
)

# 发送流量
gl.TM.Run([gl.TM.PORT1, gl.TM.PORT2])
atf_wait('等待流量转发', 10)

# 验证流量统计
tx_frames = gl.TM.PORT1.GetStreamStats('TxPkts', 'bgp_traffic')
rx_frames = gl.TM.PORT2.GetPortStats('RxPkts')

atf_assert('验证流量转发成功',
    tx_frames >= 1000 and rx_frames >= 1000,
    f'发送{tx_frames}帧，接收{rx_frames}帧，期望收发均≥1000帧')
```

**关键验证点**：

1. **直连路由验证**：
   - 使用 `display ip routing-table protocol direct`
   - 验证路由协议下一跳网段在直连路由表中
   - 确认直连路由状态为Up

2. **路由协议验证**：
   - 验证学到路由协议发布的路由
   - 确认下一跳IP在直连路由网段内

3. **ARP验证**：
   - 验证路由协议下一跳的ARP表项已学习
   - 确保二层转发可达

4. **FIB验证**：
   - 验证路由已下发到硬件转发表
   - 确保硬件能正确转发

5. **流量验证**：
   - 发送流量到路由协议发布的网段
   - 验证流量能通过直连路由到达下一跳
   - 验证端到端转发成功

**典型错误**：

```python
# ❌ 错误：只验证路由协议，忽略直连路由
gl.DUT2.CheckCommand('验证BGP路由学习',
    cmd='display bgp routing-table ipv4',
    expect=['192.168.1.0/24'],
    is_strict=True)
# 问题：未验证下一跳30.1.1.3是否通过直连路由可达

# ✅ 正确：先验证直连路由，再验证路由协议
gl.DUT2.CheckCommand('验证直连路由30.1.1.0/24存在',
    cmd='display ip routing-table protocol direct',
    expect=['30.1.1.0/24', 'Direct'],
    is_strict=True)

gl.DUT2.CheckCommand('验证BGP路由下一跳在直连网段内',
    cmd='display bgp routing-table ipv4 192.168.1.0 24',
    expect=['192.168.1.0/24', '30.1.1.3'],
    is_strict=True)
```

---

#### 2.5.4.1 操作类型识别映射表（完整版，100+种）

**目的**: 提供人工维护的精确操作类型映射，作为正则表达式提取的补充

**使用场景**: 当正则表达式提取失败时，可参考此表手动匹配操作类型

---

### B.1 L23流量接口 - 流量创建（30+种）

| 关键词匹配 | 操作类型 | 目标文件 | Python API | 示例代码 |
|----------|---------|---------|-----------|---------|
| `CreateTCPStream` | TCP流量创建 | 13_CreateTCPStream.ke.md | `CreateTCPStream()` | `gl.TM.PORT1.CreateTCPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=80, SrcPort=12345, FrameLen=[128])` |
| `CreateUDPStream` | UDP流量创建 | 14_CreateUDPStream.ke.md | `CreateUDPStream()` | `gl.TM.PORT1.CreateUDPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=53, SrcPort=54321, FrameLen=[512])` |
| `CreateICMPStream` | ICMP流量创建 | 07_CreateICMPStream.ke.md | `CreateICMPStream()` | `gl.TM.PORT1.CreateICMPStream(DesMac='...', SrcMac='...', FrameLen=[64])` |
| `CreateICMPV6NDStream` | ICMPv6 ND流量 | 08_CreateICMPV6NDStream.ke.md | `CreateICMPV6NDStream()` | `gl.TM.PORT1.CreateICMPV6NDStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', FrameLen=[64])` |
| `CreateARPStream` | ARP流量创建 | 04_CreateARPStream.ke.md | `CreateARPStream()` | `gl.TM.PORT1.CreateARPStream(DesMac='...', SrcMac='...', FrameLen=[64])` |
| `CreateIPv6Stream` | IPv6流量创建 | 10_CreateIPv6Stream.ke.md | `CreateIPv6Stream()` | `gl.TM.PORT1.CreateIPv6Stream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', FrameLen=[128])` |
| `CreateIPv6TCPStream` | IPv6 TCP流量 | 11_CreateIPv6TCPStream.ke.md | `CreateIPv6TCPStream()` | `gl.TM.PORT1.CreateIPv6TCPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=80, SrcPort=12345, FrameLen=[128])` |
| `CreateIPv6UDPStream` | IPv6 UDP流量 | 12_CreateIPv6UDPStream.ke.md | `CreateIPv6UDPStream()` | `gl.TM.PORT1.CreateIPv6UDPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', DesPort=53, SrcPort=54321, FrameLen=[128])` |
| `CreateIPStream` | IPv4流量创建 | 09_CreateIPStream.ke.md | `CreateIPStream()` | `gl.TM.PORT1.CreateIPStream(DesMac='...', SrcMac='...', DesIP='...', SrcIP='...', Protocol=17, FrameLen=[128])` |
| `CreateCustomStream` | 自定义流量 | 05_CreateCustomStream.ke.md | `CreateCustomStream()` | `gl.TM.PORT1.CreateCustomStream(StreamName='custom', FrameLen=[128])` |
| `CreateStream` | 基础流量创建 | 03_CreateStream.ke.md | `CreateStream()` | `gl.TM.PORT1.CreateStream(StreamName='test', FrameLen=[128])` |
| `CreateRawStream` | 原始流量 | 15_CreateRawStream.ke.md | `CreateRawStream()` | `gl.TM.PORT1.CreateRawStream(DesMac='...', SrcMac='...', FrameLen=[128])` |
| `CreatePayloadStream` | 负载流量 | 16_CreatePayloadStream.ke.md | `CreatePayloadStream()` | `gl.TM.PORT1.CreatePayloadStream(Payload='DEADBEEF', FrameLen=[128])` |
| `CreateEthernetStream` | 以太网流量 | 17_CreateEthernetStream.ke.md | `CreateEthernetStream()` | `gl.TM.PORT1.CreateEthernetStream(DesMac='...', SrcMac='...', EtherType=0x0800)` |
| `CreateVLANStream` | VLAN流量 | 18_CreateVLANStream.ke.md | `CreateVLANStream()` | `gl.TM.PORT1.CreateVLANStream(VlanId=100, FrameLen=[128])` |
| `CreateMPLSStream` | MPLS流量 | 19_CreateMPLSStream.ke.md | `CreateMPLSStream()` | `gl.TM.PORT1.CreateMPLSStream(MplsLabel=100, FrameLen=[128])` |
| `CreateQinQStream` | QinQ流量 | 20_CreateQinQStream.ke.md | `CreateQinQStream()` | `gl.TM.PORT1.CreateQinQStream(VlanId=100, InnerVlanId=200, FrameLen=[128])` |
| `CreateGENEVEStream` | GENEVE流量 | 21_CreateGENEVEStream.ke.md | `CreateGENEVEStream()` | `gl.TM.PORT1.CreateGENEVEStream(Vni=100, FrameLen=[128])` |
| `CreateVXLANStream` | VXLAN流量 | 22_CreateVXLANStream.ke.md | `CreateVXLANStream()` | `gl.TM.PORT1.CreateVXLANStream(Vni=100, FrameLen=[128])` |
| `CreateNVGREStream` | NVGRE流量 | 23_CreateNVGREStream.ke.md | `CreateNVGREStream()` | `gl.TM.PORT1.CreateNVGREStream(Vni=100, FrameLen=[128])` |
| `CreateIPinIPStream` | IPinIP流量 | 24_CreateIPinIPStream.ke.md | `CreateIPinIPStream()` | `gl.TM.PORT1.CreateIPinIPStream(OuterDesIP='...', InnerDesIP='...', FrameLen=[128])` |

---

### B.2 L23流量接口 - 流量控制（15+种）

| 关键词匹配 | 操作类型 | 目标文件 | Python API | 示例代码 |
|----------|---------|---------|-----------|---------|
| `Run` 或 `StartTraffic` | 启动流量 | 29_Run.ke.md | `Run([ports])` | `gl.TM.Run([gl.TM.PORT1, gl.TM.PORT2])` |
| `Stop` 或 `StopTraffic` | 停止流量 | 05_Stop.ke.md | `Stop([ports])` | `gl.TM.Stop([gl.TM.PORT1, gl.TM.PORT2])` |
| `Clear` | 清除配置/统计 | 02_Clear.ke.md | `Clear(ObjectType)` | `gl.TM.Clear('Stats')` 或 `gl.TM.Clear('Config')` |
| `Reset` | 重置端口 | 09_Reset.ke.md | `Reset()` | `gl.TM.PORT1.Reset()` |
| `SetTxSpeed` | 设置发送速率 | 10_SetTxSpeed.ke.md | `SetTxSpeed(SpeedPercentage=50)` | `gl.TM.PORT1.SetTxSpeed(SpeedPercentage=50)` |
| `SetTxMode` | 设置发送模式 | 11_SetTxMode.ke.md | `SetTxMode(Mode='Continuous')` | `gl.TM.PORT1.SetTxMode(Mode='Continuous')` |
| `WaitFor_TxStop` | 等待发送停止 | 23_WaitFor_TxStop.ke.md | `WaitFor_TxStop()` | `atf_wait(10)` 或 `gl.TM.WaitFor_TxStop()` |
| `WaitFor_RxStop` | 等待接收停止 | 24_WaitFor_RxStop.ke.md | `WaitFor_RxStop()` | `gl.TM.WaitFor_RxStop()` |
| `Pause` | 暂停流量 | 25_Pause.ke.md | `Pause([ports])` | `gl.TM.Pause([gl.TM.PORT1])` |
| `Resume` | 恢复流量 | 26_Resume.ke.md | `Resume([ports])` | `gl.TM.Resume([gl.TM.PORT1])` |
| `StartCapture` | 启动抓包 | 30_StartCapture.ke.md | `StartCapture(BufferSize=10000)` | `gl.TM.PORT1.StartCapture(BufferSize=10000)` |
| `StopCapture` | 停止抓包 | 31_StopCapture.ke.md | `StopCapture()` | `gl.TM.PORT1.StopCapture()` |
| `ReturnCaptureCount` | 获取抓包数量 | 32_ReturnCaptureCount.ke.md | `ReturnCaptureCount()` | `gl.TM.PORT1.ReturnCaptureCount()` |
| `ReturnCapturePkt` | 获取抓包数据 | 33_ReturnCapturePkt.ke.md | `ReturnCapturePkt(PktIndex=0)` | `gl.TM.PORT1.ReturnCapturePkt(PktIndex=0)` |

---

### B.3 L23流量接口 - 统计验证（15+种）

| 关键词匹配 | 操作类型 | 目标文件 | Python API | 示例代码 |
|----------|---------|---------|-----------|---------|
| `CheckPortStats` | 检查端口统计 | 00_CheckPortStats.ke.md | `CheckPortStats(TxFrameRate=1000)` | `gl.TM.PORT1.CheckPortStats(TxFrameRate=1000)` |
| `GetPortStats` | 获取端口统计 | 00_CheckPortStats.ke.md | `GetPortStats(StatName)` | `tx_frames = gl.TM.PORT1.GetPortStats('TxSigFrames')` |
| `CheckStreamStats` | 检查流统计 | 01_CheckStreamStats.ke.md | `CheckStreamStats(FrameCount=1000)` | `gl.TM.PORT1.CheckStreamStats(FrameCount=1000)` |
| `GetStreamStats` | 获取流统计 | 01_CheckStreamStats.ke.md | `GetStreamStats()` | `stats = gl.TM.PORT1.GetStreamStats()` |
| `GetPortInfo` | 获取端口信息 | 03_GetPortInfo.ke.md | `GetPortInfo()` | `info = gl.TM.PORT1.GetPortInfo()` |
| `GetPortLocation` | 获取端口位置 | 22_GetPortLocation.ke.md | `GetPortLocation()` | `location = gl.TM.PORT1.GetPortLocation()` |
| `GetPortType` | 获取端口类型 | 23_GetPortType.ke.md | `GetPortType()` | `port_type = gl.TM.PORT1.GetPortType()` |
| `Subscribe` | 订阅统计 | 04_Subscribe.ke.md | `Subscribe('Stats', 1)` | `gl.TM.PORT1.Subscribe('Stats', 1)` |
| `UnSubscribe` | 取消订阅 | 05_UnSubscribe.ke.md | `UnSubscribe('Stats')` | `gl.TM.PORT1.UnSubscribe('Stats')` |
| `GetStats` | 获取统计数据 | 06_GetStats.ke.md | `GetStats()` | `stats = gl.TM.PORT1.GetStats()` |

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
    'TxPktRate': '发送包速率',
    'RxPktRate': '接收包速率',
}
```

---

### B.4 HLAPI协议接口 - Router创建（28+种）

| 关键词匹配 | 操作类型 | 目标文件 | Python API | Router类型参数 |
|----------|---------|---------|-----------|--------------|
| `BGP` 或 `bgp`（不含v6） | BGPv4 Router | 03_BGP.ke.md | `CreateRouter(Bgpv4Router)` | `Bgpv4Router` |
| `BGPv6` 或 `bgp.*v6` | BGPv6 Router | 04_BGPv6.ke.md | `CreateRouter(Bgpv6Router)` | `Bgpv6Router` |
| `OSPF` 或 `ospf`（不含v3） | OSPFv2 Router | 12_OSPF.ke.md | `CreateRouter(Ospfv2Router)` | `Ospfv2Router` |
| `OSPFv3` 或 `ospfv3` | OSPFv3 Router | 13_OSPFv3.ke.md | `CreateRouter(Ospfv3Router)` | `Ospfv3Router` |
| `IS-IS` 或 `isis` | IS-IS Router | 11_IS-IS.ke.md | `CreateRouter(IisisRouter)` | `IisisRouter` |
| `RIP` 或 `rip`（不含ng） | RIP Router | 17_RIP.ke.md | `CreateRouter(RipRouter)` | `RipRouter` |
| `RIPng` 或 `ripng` | RIPng Router | 18_RIPng.ke.md | `CreateRouter(RipngRouter)` | `RipngRouter` |
| `LDP` | LDP Router | 15_LDP.ke.md | `CreateRouter(LdpRouter)` | `LdpRouter` |
| `MSDP` | MSDP Router | 16_MSDP.ke.md | `CreateRouter(MsdpRouter)` | `MsdpRouter` |
| `PIM` | PIM Router | 19_PIM.ke.md | `CreateRouter(PimRouter)` | `PimRouter` |
| `IGMP` | IGMP Router | 20_IGMP.ke.md | `CreateRouter(IgmpRouter)` | `IgmpRouter` |
| `MLD` | MLD Router | 21_MLD.ke.md | `CreateRouter(MldRouter)` | `MldRouter` |
| `DHCPv4Server` | DHCPv4 Server | 24_DHCPv4Server.ke.md | `CreateRouter(Dhcpv4ServerRouter)` | `Dhcpv4ServerRouter` |
| `DHCPv6Server` | DHCPv6 Server | 25_DHCPv6Server.ke.md | `CreateRouter(Dhcpv6ServerRouter)` | `Dhcpv6ServerRouter` |

**BGP Router示例**:
```python
# ✅ BGPv4 Router
router = gl.TM.PORT1.CreateRouter(Bgpv4Router)
router.Set(
    LocalAs=65001,
    RouterId='1.1.1.1',
    AddrFamily='IPv4',
)

# ✅ BGPv6 Router
router = gl.TM.PORT1.CreateRouter(Bgpv6Router)
router.Set(
    LocalAs=65001,
    RouterId='1.1.1.1',
    AddrFamily='IPv6',
)
```

**OSPF Router示例**:
```python
# ✅ OSPFv2 Router
router = gl.TM.PORT1.CreateRouter(Ospfv2Router)
router.Set(
    AreaId=0,
    RouterId='1.1.1.1',
)

# ✅ OSPFv3 Router
router = gl.TM.PORT1.CreateRouter(Ospfv3Router)
router.Set(
    AreaId=0,
    RouterId='1.1.1.1',
    InstanceId=1,
)
```

---

### B.5 用户模拟客户端（10+种）

| 关键词匹配 | 操作类型 | 目标目录 | Python API | 说明 |
|----------|---------|---------|-----------|------|
| `PPPoE.*Client` | PPPoE客户端 | 测试仪模拟PPPoE用户上下线/ | `PPPoEClient()` | 创建PPPoE客户端 |
| `DHCPv4.*Client` | DHCPv4客户端 | 测试仪DHCP客户端/ | `DHCPv4Client()` | 创建DHCPv4客户端 |
| `DHCPv6.*Client` | DHCPv6客户端 | 测试仪DHCP客户端/ | `DHCPv6Client()` | 创建DHCPv6客户端 |
| `Dot1x.*Client` | 802.1X客户端 | 测试仪模拟8021X用户上下线/ | `Dot1xClient()` | 创建802.1X客户端 |
| `IPoE.*Client` | IPoE客户端 | 测试仪模拟IPoE用户上下线/ | `IPoEClient()` | 创建IPoE客户端 |
| `Portal.*Client` | Portal客户端 | 测试仪模拟portal用户/ | `PortalClient()` | 创建Portal客户端 |

**PPPoE客户端示例**:
```python
# ✅ PPPoE客户端
client = gl.TM.PORT1.PPPoEClient()
client.Set(
    UserName='testuser',
    Password='testpass',
    MacAddress='AA:BB:CC:DD:EE:FF',
)
client.Connect()
```

**DHCPv4客户端示例**:
```python
# ✅ DHCPv4客户端
client = gl.TM.PORT1.DHCPv4Client()
client.Set(
    MacAddress='AA:BB:CC:DD:EE:FF',
)
client.Connect()
ip_addr = client.GetAddress()
```

---

### B.6 操作类型识别函数（完整版）

**基于上述映射表的完整识别函数**:

```python
def identify_testmaster_operation_detailed(yaml_step) -> Tuple[str, str]:
    """识别测试仪操作类型（完整版，100+种）"""

    setup_lower = yaml_step.setup.lower()
    params_lower = str(yaml_step.params).lower()

    # ===== 1. L23流量创建（精确匹配）=====
    if 'createtcpstream' in setup_lower:
        return 'TCP流量创建', '01_L23流量接口/13_CreateTCPStream.ke.md'
    if 'createudpstream' in setup_lower:
        return 'UDP流量创建', '01_L23流量接口/14_CreateUDPStream.ke.md'
    if 'createicmpstream' in setup_lower:
        return 'ICMP流量创建', '01_L23流量接口/07_CreateICMPStream.ke.md'
    if 'createicmpv6ndstream' in setup_lower:
        return 'ICMPv6 ND流量', '01_L23流量接口/08_CreateICMPV6NDStream.ke.md'
    if 'createarpstream' in setup_lower:
        return 'ARP流量创建', '01_L23流量接口/04_CreateARPStream.ke.md'

    # IPv6特定流量
    if 'createipv6tcpstream' in setup_lower:
        return 'IPv6 TCP流量', '01_L23流量接口/11_CreateIPv6TCPStream.ke.md'
    if 'createipv6udpstream' in setup_lower:
        return 'IPv6 UDP流量', '01_L23流量接口/12_CreateIPv6UDPStream.ke.md'
    if 'createipv6stream' in setup_lower:
        return 'IPv6流量', '01_L23流量接口/10_CreateIPv6Stream.ke.md'

    # 基础流量
    if 'createstream' in setup_lower:
        return '基础流量', '01_L23流量接口/03_CreateStream.ke.md'
    if 'createipstream' in setup_lower:
        return 'IPv4流量', '01_L23流量接口/09_CreateIPStream.ke.md'
    if 'createcustomstream' in setup_lower:
        return '自定义流量', '01_L23流量接口/05_CreateCustomStream.ke.md'

    # 隧道流量
    if 'creategenevestream' in setup_lower:
        return 'GENEVE流量', '01_L23流量接口/21_CreateGENEVEStream.ke.md'
    if 'createvxlanstream' in setup_lower:
        return 'VXLAN流量', '01_L23流量接口/22_CreateVXLANStream.ke.md'
    if 'createnvgrestream' in setup_lower:
        return 'NVGRE流量', '01_L23流量接口/23_CreateNVGREStream.ke.md'
    if 'createipinipstream' in setup_lower:
        return 'IPinIP流量', '01_L23流量接口/24_CreateIPinIPStream.ke.md'

    # ===== 2. 流量控制 =====
    if 'run' in setup_lower or 'starttraffic' in setup_lower:
        return '启动流量', '01_L23流量接口/29_Run.ke.md'
    if 'stop' in setup_lower or 'stoptraffic' in setup_lower:
        return '停止流量', '01_L23流量接口/05_Stop.ke.md'
    if 'clear' in setup_lower:
        return '清除配置', '01_L23流量接口/02_Clear.ke.md'
    if 'reset' in setup_lower:
        return '重置端口', '01_L23流量接口/09_Reset.ke.md'
    if 'settxspeed' in setup_lower:
        return '设置速率', '01_L23流量接口/10_SetTxSpeed.ke.md'
    if 'settxmode' in setup_lower:
        return '设置模式', '01_L23流量接口/11_SetTxMode.ke.md'
    if 'pause' in setup_lower:
        return '暂停流量', '01_L23流量接口/25_Pause.ke.md'
    if 'resume' in setup_lower:
        return '恢复流量', '01_L23流量接口/26_Resume.ke.md'

    # ===== 3. 统计验证 =====
    if 'checkportstats' in setup_lower:
        return '检查端口统计', '01_L23流量接口/00_CheckPortStats.ke.md'
    if 'getportstats' in setup_lower or 'portstats' in setup_lower:
        return '获取端口统计', '01_L23流量接口/00_CheckPortStats.ke.md'
    if 'checkstreamstats' in setup_lower:
        return '检查流统计', '01_L23流量接口/01_CheckStreamStats.ke.md'
    if 'getstreamstats' in setup_lower:
        return '获取流统计', '01_L23流量接口/01_CheckStreamStats.ke.md'

    # 抓包
    if 'startcapture' in setup_lower:
        return '启动抓包', '01_L23流量接口/30_StartCapture.ke.md'
    if 'stopcapture' in setup_lower:
        return '停止抓包', '01_L23流量接口/31_StopCapture.ke.md'

    # ===== 4. 协议Router（精确匹配）=====
    # BGP
    if 'bgp' in params_lower:
        if 'v6' in params_lower or 'ipv6' in params_lower:
            return 'BGPv6 Router', '02_HLAPI接口/04_BGPv6.ke.md'
        else:
            return 'BGPv4 Router', '02_HLAPI接口/03_BGP.ke.md'

    # OSPF
    if 'ospf' in params_lower:
        if 'v3' in params_lower:
            return 'OSPFv3 Router', '02_HLAPI接口/13_OSPFv3.ke.md'
        else:
            return 'OSPFv2 Router', '02_HLAPI接口/12_OSPF.ke.md'

    # 其他协议
    if 'isis' in params_lower:
        return 'IS-IS Router', '02_HLAPI接口/11_IS-IS.ke.md'
    if 'rip' in params_lower and 'ng' not in params_lower:
        return 'RIP Router', '02_HLAPI接口/17_RIP.ke.md'
    if 'ripng' in params_lower:
        return 'RIPng Router', '02_HLAPI接口/18_RIPng.ke.md'
    if 'ldp' in params_lower:
        return 'LDP Router', '02_HLAPI接口/15_LDP.ke.md'
    if 'pim' in params_lower:
        return 'PIM Router', '02_HLAPI接口/19_PIM.ke.md'

    # DHCP服务器
    if 'dhcpv4server' in params_lower:
        return 'DHCPv4 Server', '02_HLAPI接口/24_DHCPv4Server.ke.md'
    if 'dhcpv6server' in params_lower:
        return 'DHCPv6 Server', '02_HLAPI接口/25_DHCPv6Server.ke.md'

    # ===== 5. 用户模拟客户端 =====
    if 'pppoe' in params_lower and 'client' in params_lower:
        return 'PPPoE客户端', '测试仪模拟PPPoE用户上下线/'
    if 'dhcp' in params_lower and 'client' in params_lower:
        if 'v6' in params_lower:
            return 'DHCPv6客户端', '测试仪DHCP客户端/'
        else:
            return 'DHCPv4客户端', '测试仪DHCP客户端/'
    if 'dot1x' in params_lower or '802.1x' in params_lower:
        return '802.1X客户端', '测试仪模拟8021X用户上下线/'
    if 'ipoe' in params_lower:
        return 'IPoE客户端', '测试仪模拟IPoE用户上下线/'
    if 'portal' in params_lower:
        return 'Portal客户端', '测试仪模拟portal用户/'

    # 默认：通用操作
    return '通用操作', 'MAC模块_测试仪常用操作.md'
```

**使用说明**:
1. **优先使用正则表达式提取**（步骤0.5），准确率90%+
2. **如果正则提取失败**，参考此表手动匹配
3. **此表作为人工维护的精确映射**，补充正则表达式的不足

---

#### 2.5.5 设备命名映射（重要）

**原则**：根据topox文件中的设备名调整代码中的设备引用

**命名差异**:
```markdown
| examples/中使用 | topox中可能定义 | 说明 |
|----------------|----------------|------|
| gl.TM.PORT1 | <NAME>TM</NAME> | 标准命名 |
| gl.TM.PORT1 | <NAME>TestMaster1</NAME> | 部分工程使用 |
| gl.TM.PORT1 | <NAME>TestMaster</NAME> | 另一种命名 |
| gl.TC.PORT1 | <NAME>TC</NAME> | TestCenter |
| gl.TC.PORT1 | <NAME>TestCenter1</NAME> | TestCenter变体 |
| gl.STM.PORT1 | <NAME>STM</NAME> | SMB测试仪 |
```

**映射规则**:
```python
# 读取topox文件，获取测试仪设备名
device_name = get_testmaster_name_from_topox()  # 返回: TestMaster1, TM, TC, STM等

# 替换代码中的设备名
# gl.TM.PORT1.CreateTraffic(...)
# 替换为:
# gl.TestMaster1.PORT1.CreateTraffic(...)  # 如果topox中是TestMaster1

# 注意：
# 1. 只替换设备名（gl.TM → gl.TestMaster1）
# 2. 不替换端口名（PORT1保持不变）
# 3. 不替换API调用（CreateTraffic保持不变）
```

---

#### 2.5.6 强制执行要求（不得违反）

**强制要求0: 必须先检索测试仪操作目录**
- 每次生成测试仪代码时，必须先执行步骤2（检索测试仪操作目录）
- **禁止**直接跳过优先级0而检索examples/
- **禁止**未检索测试仪操作目录就使用云端KE库
- 违反判定：如果日志中未记录"检索测试仪操作目录"，视为违规

**强制要求1: 记录检索过程**
- 必须在日志中明确记录："优先级0: 检索测试仪操作目录"
- 必须记录找到/未找到的结果
- 必须记录使用的具体文件路径

**强制要求2: 验证代码来源**
- 生成的代码必须标记来源文件（在注释中说明）
- 禁止混合使用不同来源的代码片段

**违规检查标准**:
- [ ] 是否先检索了测试仪操作目录？
- [ ] 是否记录了检索过程日志？
- [ ] 是否标记了代码来源？

---

#### 2.5.7 典型检索流程示例

**示例1: 生成ICMPv6流量验证代码**

```markdown
## 检索过程日志

### 步骤1: 检索测试仪操作目录（优先级0）
- [✅] 正在检索测试仪操作目录: /home/h16540/project/h16540/测试仪操作/
- [✅] 识别操作类型: ICMPv6流量验证
- [✅] 正在查找匹配文件: 01_L23流量接口/07_CreateICMPStream.ke.md
- [✅] 文件存在！读取内容...
- [✅] 找到ICMP流创建API代码
- [✅] 正在查找验证API: 01_L23流量接口/00_CheckPortStats.ke.md
- [✅] 文件存在！读取内容...
- [✅] 找到流量统计API代码
- [🎯] 检索完成，直接使用测试仪操作目录中的代码

### 步骤2: 代码生成
- [✅] 根据YAML参数生成Python代码
- [✅] 设备命名映射: TM → TestMaster1
- [✅] API参数映射: dst_ipv6 → DesIP（✅ 正确：IPv4和IPv6都使用DesIP，基于KE文档验证）

### 最终输出
```python
# ICMPv6流量验证代码（来源：01_L23流量接口/07_CreateICMPStream.ke.md）
gl.TestMaster1.PORT1.CreateTraffic(TrafficName='icmpv6_permit')
traffic.CreateStream(
    StreamName='icmpv6_permit',
    FrameLen=[128],
    SrcIP=gl.TestMaster1.PORT1.ip6,  # ✅ IPv4和IPv6都使用SrcIP（基于KE文档验证）
    Ipv6Gateway=gl.DUT2.PORT1.ip6,
    DesIP='2001:db8:20::1',  # ✅ IPv4和IPv6都使用DesIP（基于KE文档验证）
    SrcMac="00:01:00:01:00:01",  # ✅ 正确：SrcMac（基于KE文档验证）
    DesMac=dut2_port1_mac_format  # ✅ 正确：DesMac（基于KE文档验证）
)
# ... 验证代码
```
```

---

**示例1-增强: 生成ICMPv6流量验证代码（⭐ 优先使用测试仪L3流量目录）**

⚠️ **重要提示**：对于IPv6/IPv4三层流量验证，必须优先使用`/home/h16540/project/h16540/测试仪操作/测试仪L3流量/`目录中的参考文档，该目录包含用户提供的标准验证逻辑。

```markdown
## 推荐检索流程

### 步骤1: 检索测试仪L3流量目录（优先级0 - 最高）
- [✅] 正在检索测试仪L3流量目录: /home/h16540/project/h16540/测试仪操作/测试仪L3流量/
- [✅] 识别操作类型: IPv6三层流量验证
- [✅] 正在查找匹配文件: 测试仪发送IPv6自定义流.md
- [✅] 文件存在！读取内容...
- [✅] 找到完整的IPv6流量创建和验证代码片段（包含atf_assert）
- [🎯] 检索完成，直接使用测试仪L3流量目录中的代码

### 关键代码片段（从参考文档提取）
```python
# ⭐ 必须使用atf_assert进行验证（关键）
with atf_assert('发送流量:stream1,检查stream1流量未丢包') as ars:
    # 发送流量前清除发送端和接收端的统计
    staEngine_tx.CleanPortStats()
    staEngine_rx.CleanPortStats()

    arp_result = gl.TM.PORT2.StartTraffic(ProfileList=['profile1'], ClearStatistic=1, FlagArp=True)
    if not arp_result:
        atf_logs('ARP学习失败,请检查流量配置', 'warn')

    # 等待流量发送稳定
    for i in range(3):
        txrate = staEngine_tx.GetStreamStats('stream1', 'TxSignatureRate')
        atf_wait(f'初始流量发出稳定,速率:{txrate}', 5)
        expect_rate = 1000 * 0.1
        if txrate[0] > expect_rate:
            gl.TM.PORT2.StopTraffic(ProfileList=['profile1'])
            atf_wait('等待发送端流量停止发送', 5)
            txrate, txfames = staEngine_tx.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
            rxrate, rxfames = staEngine_rx.GetStreamStats('stream1', 'RxRateFrames', 'RxFrames')

            # ⭐ 验证逻辑：收包数必须等于发包数（无丢包）
            if (txfames > 0) and (rxfames != txfames):
                atf_logs(f'流量出现丢包!,发出报文数{txfames}, 接收报文数{rxfames}', 'error')
                break  # ← 不append(True)，测试会失败
            else:
                ars.append(True)  # ← 只有验证通过才append
                break
        else:
            continue
```

### 代码生成时的关键约束
1. ✅ **必须使用atf_assert**：不能用atf_logs代替验证
2. ✅ **正确的参数名**：Ipv6SrcAddress/Ipv6DstAddress/IPv6Gateway（不是SrcIP/DesIP）
3. ✅ **必须指定网关**：IPv6Gateway是三层流量的必需参数
4. ✅ **验证无丢包**：rxfames == txfames（不是rx_rate > 1）
```

---

**示例2: 未找到匹配内容时**

```markdown
## 检索过程日志

### 步骤1: 检索测试仪操作目录（优先级0）
- [✅] 正在检索测试仪操作目录: /home/h16540/project/h16540/测试仪操作/
- [✅] 识别操作类型: 特殊协议场景
- [⚠️] 正在查找匹配文件: 02_HLAPI接口/SPECIAL_PROTOCOL.ke.md
- [❌] 文件不存在
- [⚠️] 未找到匹配内容，准备进入步骤2

### 步骤2: 检索examples/目录（优先级1）
- [✅] 正在检索examples/目录: /home/h16540/.claude/skills/test-script-generate/examples/
- [⚠️] 未找到特殊协议场景的示例
- [⚠️] 准备进入步骤3

### 步骤3: 检索云端KE库（优先级2）
- [✅] 正在检索云端KE库: design_ke
- [✅] 检索词: "特殊协议 测试仪模拟"
- [⚠️] 返回内容不匹配
- [⚠️] 准备进入步骤4

### 步骤4: 检索knowledge/目录（优先级3）
- [✅] 正在检索knowledge/目录
- [⚠️] 未找到相关内容
- [❌] 无法生成代码，需要用户补充文档

### 最终输出
- [❌] 检索失败，无法生成测试仪代码
- [⚠️] 建议: 需要在测试仪操作目录中添加特殊协议的KE文档
```
```

---

### 2.6 Local KE 本地知识库加载

**在执行云端 KE 检索之前，必须先加载本地知识库！**

#### 2.6.1 Local KE 目录结构

```
/home/h16540/project/h16540/Local KE/
├── background/      # 顶层设计文档（conftest-generator 强制使用）
├── design/          # 用户设计经验库（脚本生成 参考）
├── example/         # 测试用例实现示例（脚本生成 参考）
├── cmd/             # 命令行参考库
│   └── cmd.txt      # 命令行及说明文本
├── logs/            # 历史日志（备用）
└── users/           # 用户偏好（备用）
```

#### 2.6.2 加载策略

**对于 test-script-generate，所有 Local KE 内容均为参考级别**。

##### 2.6.2.1 读取 design/*.md（设计经验参考）

使用 Read 工具读取设计经验文档：

```bash
# 1. 智能模块匹配
如果当前测试模块名称（如 "OSPF"、"BGP"、"ARP"）与某个 design 文件名匹配，优先读取该文件
例如：测试 OSPF 模块时，优先读取 /home/h16540/project/h16540/Local KE/design/OSPF.md

# 2. 如果没有匹配文件，读取所有 design 文档
Read 工具读取 /home/h16540/project/h16540/Local KE/design/ 目录下的所有 .md 文件
```

**用途**：
- design/*.md 存储用户历史测试经验和设计思路
- 为测试脚本设计提供参考
- 与云端 KE 的 design_ke 库形成互补

##### 2.6.2.2 读取 example/*（测试用例示例参考）

使用 Read 工具读取测试用例示例：

```bash
# 1. 智能模块匹配
如果当前测试模块名称与某个 example 文件名匹配，优先读取该文件
例如：测试 OSPF 模块时，优先读取 /home/h16540/project/h16540/Local KE/example/test_ospf*.py

# 2. 如果没有匹配文件，读取所有 example 文档
Read 工具读取 /home/h16540/project/h16540/Local KE/example/ 目录下的所有文件
```

**用途**：
- example/* 存储历史测试用例的实现代码
- 为测试脚本编写提供最佳实践参考
- 与云端 KE 的 example_ke 库形成互补

##### 2.6.2.3 检索 cmd/cmd.txt（命令行参考）

使用 `grep` 检索命令行参考：

```bash
grep -i "<关键词>" /home/h16540/project/h16540/Local\ KE/cmd/cmd.txt | grep -v '^#'
```

**用途**：
- cmd/cmd.txt 存储常用命令行及其说明
- 格式：`命令 | 说明`
- 为命令行编写提供提示和参考
- 与云端 KE 的 cmd_ke 库形成互补

**示例**：
```bash
# 搜索 OSPF 相关命令
grep -i "ospf" /home/h16540/project/h16540/Local\ KE/cmd/cmd.txt | grep -v '^#'

# 可能输出：
# display ospf peer | 显示OSPF邻居信息
# ospf 1 area 0 | 启动OSPF进程并配置区域
```

#### 2.6.3 智能模块匹配规则

**触发条件**：当当前测试模块名称与 Local KE 子目录或文件名匹配时

**匹配逻辑**：
1. **精确匹配**：模块名与文件名完全相同（区分大小写）
   - 模块名 "OSPF" → 匹配 `OSPF.md`、`test_ospf.py`
   - 模块名 "ARP" → 匹配 `ARP.md`、`test_arp.py`

2. **忽略大小写匹配**：模块名与文件名相同（不区分大小写）
   - 模块名 "ospf" → 也匹配 `OSPF.md`、`ospf.md`

3. **前缀匹配**：模块名作为文件名前缀
   - 模块名 "OSPF" → 也匹配 `OSPF_neighbor.md`、`test_ospf_basic.py`

**优先级**：
1. 精确匹配（区分大小写） > 忽略大小写匹配 > 前缀匹配
2. 如果有多个匹配文件，按文件名字典序排列，优先读取第一个

**示例**：
```
当前模块: OSPF

Local KE/design/ 目录:
- OSPF.md          ← 优先级1：精确匹配
- OSPF_neighbor.md ← 优先级3：前缀匹配
- BGP.md           ← 不匹配

Local KE/example/ 目录:
- test_ospf.py     ← 优先级1：精确匹配
- test_ospf_basic.py ← 优先级3：前缀匹配
- test_bgp.py      ← 不匹配

优先读取顺序：
1. design/OSPF.md
2. example/test_ospf.py
3. design/OSPF_neighbor.md
4. example/test_ospf_basic.py
```

#### 2.6.4 Local KE 与云端 KE 的协同

**优先级链**（从高到低）：
1. **强制**：`测试仪操作/` - 测试仪相关代码（最高优先级）
2. **参考**：Local KE (design/*.md, example/*, cmd/cmd.txt) - 本地经验
3. **参考**：云端 KE (design_ke, example_ke, cmd_ke 等) - 云端知识库

**协同策略**：
- **并行加载**：Local KE 和云端 KE 应该同时加载，而不是先 Local 后云端
- **相互补充**：Local KE 是精选的本地经验，云端 KE 是更全面的知识库
- **冲突处理**：如果 Local KE 与云端 KE 有冲突，以云端 KE 为准（因为云端更全面）
- **智能选择**：根据测试需求，灵活选择参考 Local KE 还是云端 KE

**检索示例**：
```
任务：生成 OSPF 测试脚本

1. 测试仪操作：检查是否有测试仪相关需求
2. Local KE 加载：
   - 读取 design/OSPF.md（设计经验）
   - 读取 example/test_ospf*.py（示例代码）
   - grep cmd/cmd.txt for "ospf"（命令参考）
3. 云端 KE 检索：
   - 并行检索 design_ke、example_ke、cmd_ke、v9_press_example 等
4. 综合分析：基于所有检索结果生成测试脚本
```

#### 2.6.5 Local KE 加载检查清单

- [ ] 使用 Read 工具读取了 `design/*.md` 目录（参考级别）
- [ ] 使用 Read 工具读取了 `example/*` 目录（参考级别）
- [ ] 使用 grep 检索了 `cmd/cmd.txt` 获取命令参考
- [ ] 应用智能模块匹配：如果模块名匹配文件名，优先读取该文件
- [ ] 理解 Local KE 的参考性质，与云端 KE 形成互补
- [ ] 确认遵守优先级链：测试仪操作/ > Local KE > 云端 KE

---

### 2.5 测试仪操作的三层检索架构（已废弃，请参考上方的四层架构）

**注意**: 此版本已被"2.5 测试仪操作的四层检索架构"替代。
  - 如果仍在引用此版本，请更新为新的四层架构
  - 保留此版本仅用于向后兼容参考

当需要生成测试仪（TC/TM/STM/SMB）相关代码时，必须遵循以下三层检索优先级：

```
优先级1: examples/ (本地高频示例，80%覆盖)
    ├─ 快速加载（本地文件）
    ├─ 低Token消耗
    └─ 12个精选示例：基础流量、协议Router、用户模拟

优先级2: 云端KE库 (Elasticsearch，70-80%覆盖)
    ├─ design_ke（完整KE文档）
    ├─ example_ke（实际测试代码）
    └─ 检索方式：data_search_h3c_example.py

优先级3: knowledge/ (本地兜底，20-30%覆盖)
    ├─ PPPoE Client（云端缺失）
    ├─ Router控制API（从云端提取）
    └─ 只补充确认缺失的内容
```

#### 2.5.1 检索优先级逻辑

**步骤1: 检索examples/目录**
```bash
# 检查是否有匹配的本地示例
ls {skill路径}/examples/
```

**判断标准**:
- ✅ 找到匹配 → 直接使用examples中的代码模板
- ❌ 未找到 → 进入步骤2

**步骤2: 检索云端KE库**
```bash
# 并行检索design_ke和example_ke
/opt/coder/venvs/comware-test/bin/python {skill路径}/script/data_search_h3c_example.py \
  --description "测试仪模拟BGP Router CreateRouter" --indexname "design_ke"

/opt/coder/venvs/comware-test/bin/python {skill路径}/script/data_search_h3c_example.py \
  --description "BGP Router 测试仪代码" --indexname "example_ke"
```

**关键词优化策略**:
- 初次检索：使用协议名称 + "测试仪模拟"
- 迭代检索：根据返回结果中的专业术语优化
- 精确检索：使用具体API名称（如CreateRouter、SetSession）

**判断标准**:
- ✅ 找到完整KE文档或代码示例 → 使用云端内容
- ❌ 多次检索仍找不到 → 进入步骤3

**步骤3: 检索knowledge/目录**
```bash
# 检查本地knowledge目录是否有补充
ls {skill路径}/knowledge/
```

**当前knowledge/内容**:
- `pppoe_client_ke.md` - PPPoE Client完整KE（云端缺失）
- `router_control_examples.md` - Router控制API（StartRouter/StopRouter）

**判断标准**:
- ✅ 找到匹配 → 使用knowledge中的内容
- ❌ 未找到 → 记录缺失，建议后续补充

#### 2.5.2 examples/目录说明

**目录结构**:
```
.claude/skills/test-script-generate/examples/
├── README.md                           # 目录说明
├── basic_traffic_examples.md           # 基础流量（5个示例）
├── protocol_router_examples.md         # 协议Router（3个示例）
└── user_simulation_examples.md         # 用户模拟（4个示例）
```

**覆盖场景**:
- **基础流量**: IPv4/IPv6流量发送、统计、VLAN
- **协议Router**: BGP IPv4/IPv6、OSPFv3
- **用户模拟**: DHCPv4/v6、802.1X、Portal

**使用方式**:
```python
# 从examples中读取代码模板
# 例如：BGP Router
bgprouter1 = gl.TM.PORT1.CreateRouter(
    RouterName="ebgp_v4",
    RouterType='bgpv4router',
    RouterId=gl.TM.PORT1.ip,
    DeviceBlockType='ipv4'
)
```

#### 2.5.3 knowledge/目录说明

**目录结构**:
```
.claude/skills/test-script-generate/knowledge/
├── README.md                       # 目录说明
├── pppoe_client_ke.md             # PPPoE Client（云端缺失）
└── router_control_examples.md     # Router控制API
```

**补充原则**:
- ✅ 只补充确认云端缺失的内容
- ✅ 每个文件<5KB
- ✅ 总大小控制在50KB以内

**使用场景**:
- PPPoE Client相关测试用例
- Router控制API（StartRouter/StopRouter/DestroyRouter）
- 云端检索失败时的兜底方案

#### 2.5.4 检索流程示例

**示例1: 生成BGP Router代码**
```python
# 1. 先查examples/
result = search_examples("BGP Router")
# ✅ 找到 → 使用 protocol_router_examples.md 中的代码模板

# 无需进入步骤2、3
```

**示例2: 生成PPPoE Client代码**
```python
# 1. 先查examples/
result = search_examples("PPPoE")
# ❌ 未找到

# 2. 再查云端KE库
result = search_cloud_ke("PPPoE Client CreateRouter")
# ❌ design_ke只返回设备配置，无测试仪模拟代码

# 3. 最后查knowledge/
result = read_knowledge("pppoe_client_ke.md")
# ✅ 找到 → 使用PPPpE Client完整KE
```

**示例3: 生成OSPFv3 Router代码**
```python
# 1. 先查examples/
result = search_examples("OSPFv3")
# ✅ 找到 → 使用 protocol_router_examples.md 中的代码模板

# 无需进入步骤2、3
```

#### 2.5.5 迭代检索最佳实践

**初试检索词**:
- `"测试仪模拟 {协议名}"`
- `"{协议名} Router CreateRouter"`
- `"测试仪 {API名称}"`

**迭代优化**:
- 根据返回结果中的专业术语优化
- 使用具体的API名称（如SetSession、Enable）
- 结合设备类型（TM/TC/STM/SMB）

**示例**:
```bash
# 第1轮：模糊检索
--description "测试仪模拟OSPF Router"

# 第2轮：精确检索（如果第1轮返回设备配置）
--description "测试仪模拟OSPFv3方法KE CreateRouter SetSession"

# 第3轮：代码示例检索
--description "OSPFv3 Router 测试仪代码 example_ke"
```

#### 2.5.6 覆盖度统计

| 测试仪类别 | examples | 云端KE库 | knowledge | 总覆盖 |
|-----------|---------|----------|-----------|--------|
| 基础流量 | 100% | - | - | 100% |
| 协议Router | 75% | - | - | 75% |
| 用户模拟 | 60% | - | 20% (PPPoE) | 80% |
| Router控制 | - | - | 100% | 100% |
| **总体** | **80%** | **70-80%** | **20-30%** | **100%** ✅ |

**大小对比**:
- 本地KE库: 264KB（29个文件）
- examples + knowledge: 21.1KB（5个文件）
- **减少92%** ✅

#### 2.5.7 设备命名映射（重要）⭐

**问题**: 不同工程的topox文件可能使用不同的测试仪设备名称，需要根据实际情况调整examples中的代码。

**常见命名差异**:

| examples/中使用 | topox中可能定义 | 说明 |
|----------------|----------------|------|
| `gl.TM.PORT1` | `<NAME>TM</NAME>` | 标准命名（推荐） |
| `gl.TM.PORT1` | `<NAME>TestMaster1</NAME>` | 部分工程使用 |
| `gl.TM.PORT1` | `<NAME>TestMaster</NAME>` | 另一种命名 |
| `gl.TC.PORT1` | `<NAME>TC</NAME>` | TestCenter |
| `gl.TC.PORT1` | `<NAME>TestCenter1</NAME>` | TestCenter变体 |
| `gl.STM.PORT1` | `<NAME>STM</NAME>` | SMB测试仪 |
| `gl.STM.PORT1` | `<NAME>SMB</NAME>` | SMB变体 |

**设备命名映射规则**:

**步骤1: 检查topox文件中的测试仪设备名称**
```bash
# 查看topox文件
grep -A 3 "<TYPE>TestMaster</TYPE>" default.topox
```

**步骤2: 根据topox中的设备名称调整代码**
```python
# examples/中的代码（使用gl.TM）
bgprouter1 = gl.TM.PORT1.CreateRouter(
    RouterName="ebgp_v4",
    RouterType='bgpv4router'
)

# 如果topox中设备名是TestMaster1，则替换为
bgprouter1 = gl.TestMaster1.PORT1.CreateRouter(
    RouterName="ebgp_v4",
    RouterType='bgpv4router'
)

# 如果topox中设备名是TestMaster，则替换为
bgprouter1 = gl.TestMaster.PORT1.CreateRouter(
    RouterName="ebgp_v4",
    RouterType='bgpv4router'
)
```

**步骤3: 批量替换所有相关代码**
- 将`gl.TM`替换为`gl.{topox中的设备名}`
- 保持端口名称不变（PORT1、PORT2等）
- 保持API调用不变（CreateRouter、SetSession等）

**示例对比**:

| 场景 | examples/代码 | topox设备名 | 实际使用 |
|-----|-------------|-----------|---------|
| BGP Router | `gl.TM.PORT1.CreateRouter(...)` | TM | `gl.TM.PORT1.CreateRouter(...)` ✅ |
| BGP Router | `gl.TM.PORT1.CreateRouter(...)` | TestMaster1 | `gl.TestMaster1.PORT1.CreateRouter(...)` ✅ |
| DHCP Client | `gl.TC.PORT1.CreateRouter(...)` | TC | `gl.TC.PORT1.CreateRouter(...)` ✅ |
| DHCP Client | `gl.TC.PORT1.CreateRouter(...)` | TestCenter1 | `gl.TestCenter1.PORT1.CreateRouter(...)` ✅ |
| PPPoE Client | `gl.STM.PORT1.CreateRouter(...)` | STM | `gl.STM.PORT1.CreateRouter(...)` ✅ |
| PPPoE Client | `gl.STM.PORT1.CreateRouter(...)` | SMB | `gl.SMB.PORT1.CreateRouter(...)` ✅ |

**注意事项**:
1. **只替换设备名称，不修改端口名称** - PORT1、PORT2保持不变
2. **只替换设备名称，不修改API调用** - CreateRouter、SetSession等保持不变
3. **保持代码结构一致** - 只替换gl.{设备名}部分
4. **验证topox文件** - 确保设备名称与topox完全一致

**自动化替换建议**:
```python
# 伪代码示例
topox_device_name = get_device_name_from_topox("TestMaster")  # 从topox读取
example_code = load_example_code("bgp_router")  # 加载examples代码
actual_code = example_code.replace("gl.TM", f"gl.{topox_device_name}")  # 替换设备名
```

**验证方法**:
```bash
# 生成代码后，验证设备名称是否与topox一致
grep "gl\..*\.PORT" generated_script.py
# 对比topox文件
grep "<NAME>.*</NAME>" default.topox
```

#### 2.5.3 流量验证API选择规则（⭐ 强制执行）

**原则**：优先使用 GetStreamStats 进行流量验证，避免使用 CheckPortStats

**规则1: 流量统计验证（优先使用 GetStreamStats）**

✅ **推荐使用**：`CreateStaEngine` + `GetStreamStats` + 手动验证
```python
# 创建流量统计对象
staEngine2 = gl.TM.PORT2.CreateStaEngine(StaEngineName='staEngine2', StaType='Statistics')
staEngine1 = gl.TM.PORT1.CreateStaEngine(StaEngineName='staEngine1', StaType='Statistics')

# 获取统计数值
txrate,txfames = staEngine2.GetStreamStats('stream1','TxRateFrames','TxFrames')
rxrate,rxfames = staEngine1.GetStreamStats('stream1','RxRateFrames','RxFrames')

# 手动验证：发送帧数 > 0 且 接收帧数 == 发送帧数（无丢包）
if (txfames > 0) and (rxfames != txfames):
    atf_logs(f'流量出现丢包!,发出报文数{txfames},接收报文数{rxfames}','error')
else:
    ars.append(True)
```

❌ **不推荐使用**：`CheckPortStats`（端口级统计，容易包含背景流量）
```python
# 不要使用 CheckPortStats 进行流量验证
gl.TestMaster1.PORT2.CheckPortStats('验证PORT2接收到IPv6流量',
    rx_pkt=1,  # ← 只检查1个包，太宽松
    errors='100%',  # ← 允许100%偏差
    stop_max_attempt=5,
    wait_fixed=2)
```

**规则2: 流级统计验证（可以使用 CheckStreamStats）**

✅ **使用场景**：验证特定流的统计信息
```python
gl.TestMaster1.PORT1.CheckStreamStats(
    '验证TestMaster1 PORT1发送IPv6流量成功',
    stream='ipv6_default_traffic',  # ← 指定流名称
    tx_pkt=1000,  # ← 期望1000个包
    errors='5%',  # ← 允许5%偏差
    stop_max_attempt=5,
    wait_fixed=2)
```

**规则3: 禁止使用 CheckPortStats 验证接收流量**

❌ **禁止使用**：`CheckPortStats` 验证接收流量
```python
# ❌ 错误：CheckPortStats 验证接收流量
gl.TestMaster1.PORT2.CheckPortStats('验证TestMaster1 PORT2接收到IPv6流量',
    rx_pkt=1,  # ← 太宽松
    errors='100%',
    stop_max_attempt=5,
    wait_fixed=2)

# ✅ 正确：使用 GetStreamStats 验证接收流量
rxrate,rxfames = staEngine1.GetStreamStats('stream1','RxRateFrames','RxFrames')
if (txfames > 0) and (rxfames != txfames):
    atf_logs(f'流量出现丢包!,发出报文数{txfames},接收报文数{rxfames}','error')
```

**强制要求**：
1. ✅ 优先使用 `CreateStaEngine` + `GetStreamStats` + 手动验证
2. ✅ 禁止使用 `CheckPortStats` 验证接收流量
3. ✅ 可以使用 `CheckStreamStats` 验证发送流量（需要指定流名称）
4. ✅ 验证逻辑必须是：发送帧数 == 接收帧数（无丢包）

**文档来源优先级**：
1. ⭐⭐⭐ **测试仪L3流量/**：用户提供的标准文档（CreateStaEngine + GetStreamStats）
2. ⭐⭐ **01_L23流量接口/**：API参考文档（CheckPortStats/CheckStreamStats）
3. ⭐ **examples/**：补充示例

---

## 3. 通用约束与原则

### 3.1 代码生成原则
- **单需求/测试点单脚本**：每个测试需求生成一个脚本文件。
- **不生成空文件**：禁止生成无用的 `__init__.py`。
- **头文件明确模块引入**：
例如：
  ```python
  import pytest
  from pytest_atf.atf_globalvar import globalVar as gl
  from pytest_atf import *
  from .conftest import *
  ```

### 3.2 资料引用规范
所有设计与代码实现必须有据可查：
- **环境背景**：参考用户提供的 `conftest.py`。
- **业务逻辑**：来源 `design_ke` / `press_config_des`。
- **代码参考**：来源 `example_ke`。
- **具体命令**：来源 `cmd_ke`。

### 3.3 设备与配置一致性
- **命名一致**：脚本中的设备名（`gl.DUTx`）必须与 `.topox` 拓扑文件严格对应。
- **配置优先**：**优先复用 目录下用户提供的配置**。
- **清理强制**：所有 `teardown_class` 必须实现完整配置清除逻辑。

### 3.4 **核心原则**：Flat is better than nested
- **禁止二次封装**：严禁在脚本内定义非必要的 Helper Function。
- **风格一致性**：代码结构必须严格对齐 `example_ke` 中检索到的范例。

### 3.5 **目录访问黑名单（重要）**
- **禁止读取**：**严禁** Agent 读取、检索或引用 `{当前文件夹}/templeate/` 目录及其子目录下的任何文件内容。该目录仅作为“黑洞”用于存放归档文件。

---

## 4. 拓扑与基础配置准备流程

### 4.1 查找与评估阶段
**交付物**: `topoConfig.md`

**执行流程**:
1. **检查用户输入**: 确认目录下是否存在用户提供的 `conftest.py` 和 `*.topox`。
2. **全库迭代检索**: 即使是分析拓扑，也必须后台运行所有 6 个检索工具 (`background_ke` 至 `press_config_des`)。
3. **迭代优化**: 如果初次检索返回的配置或背景不够匹配，根据返回内容中的关键词优化 `--description` 参数，再次检索。
4. **评估匹配度**: 确认用户提供的文件是否满足当前测试需求。

### 4.2 生成topoConfig.md
**文档模板**:
```markdown
# 拓扑与基础配置说明

## 1. 现有资源状态（必须检查）
- conftest.py: [用户已提供/未提供]
- topox文件: [用户已提供/未提供]

## 2. 数据库检索与迭代记录 (强制记录)
- 后台遍历索引: [必须包含全部4个索引名]
- 迭代次数: [记录优化检索词的次数]
- 最终使用的关键词: [关键词]
- 关键参考来源: [example_ke/press_config_des等]

## 3. 需求对齐分析
- 用户提供的配置是否满足需求: [是/否]
- 拓扑连接: [分析topox中的连接关系]

## 4. 结论
- 状态: "配置就绪" 或 "等待用户补充"
- 警告: [若用户未上传conftest.py，此处必须警示]
```

---

### 5.0 步骤 0：加载 GL 对象属性知识库（⭐ 最高优先级）

**⚠️ 必须在开始 Phase 1 之前完成！**

1. **强制读取**：
   ```bash
   使用 Read 工具读取 /home/h16540/.claude/skills/test-script-generate/knowledge/gl_object_properties.md
   ```

2. **强制遵守原则**：
   - 物理接口的IP地址、MAC地址等属性必须使用gl对象引用
   - 严禁硬编码物理接口的IP地址
   - 配置验证时使用gl对象属性，而非硬编码值

3. **代码示例**：
   ```python
   # ✅ 正确
   gl.DUT1.CheckCommand('验证接口IP',
       cmd=f'display interface {gl.DUT1.PORT1.l3intf}',
       expect=[f'Internet Address is {gl.DUT1.PORT1.ip}/{gl.DUT1.PORT1.masklen6}'])

   # ❌ 错误
   gl.DUT1.CheckCommand('验证接口IP',
       cmd='display interface GigabitEthernet1/0/1',
       expect=['Internet Address is 11.91.255.79/24'])
   ```

---

## 5. Phase 1: Specification（测试规范）

### 5.1 拓扑与基础配置确认（⚠️ 独立任务）
**执行动作**：
1. 检查目录下的 `conftest.py` 和 `topox`。
2. **全库检索**：后台运行 2.1 至 2.4 所有检索工具。
3. **分析与迭代**：阅读返回的 JSON/文本，若发现不明确的术语，将其加入新检索词重新搜索。
4. 产出 `topoConfig.md`。

### 5.2 测试点分析与场景设计
**执行动作**：
1. 再次**全库检索**：重点关注 `design_ke` 和 `example_ke`，但必须同时查询 `cmd_ke`以验证可行性。
2. 产出 `spec.md`，明确：
   - **测试点英文缩写 (`test_abbr`)**：必须定义一个简洁的英文缩写（如 `vlan_iso`, `ospf_basic`），后续归档将使用此名称。
   - **测试场景**: Given-When-Then 格式。
   - **数据需求**: 输入数据与预期输出。
   - **检索依据**: 标注每个场景主要参考的检索结果索引。

---

## 6. Phase 2: Tasks（任务清单）

### 6.1 设计模板
```python
class Test[模块名][功能名]:
    @classmethod
    def setup_class(cls):
        """
        必须依赖用户提供的 conftest.py。
        此处仅编写脚本特有的额外配置（如有），
        严禁修改或重新生成 conftest.py 的内容。
        """
            
    def test_step_1(self):
        """基于 example_ke 与 cmd_ke 综合检索结果"""
```

### 6.2 任务拆解清单

#### Task 0: 拓扑与配置确认
- [ ] 确认 `conftest.py` 已由用户上传（**不生成**）。
- [ ] 确认 `topox` 文件已存在。
- [ ] 阅读 `conftest.py` 了解预置环境。

#### Task 1: 深度代码调研（迭代检索）
while True:
  - [ ] **后台全库遍历**：后台运行全部 4 个索引检索。
  - [ ] **迭代优化**：根据每次索引检索返回的内容，加深对业务的了解。然后变更搜索词，用具体的命令再次运行4个索引检索。
  - [ ] **评估匹配度**：确认检索提示的知识是否满足当前测试需求。
- 产出: `__reference_code__` 引用定义（记录在tasks.md中），必须包含经过验证的最佳匹配片段。

#### Task 2: 编写setup/teardown
- [ ] 编写测试类中的 `setup_class` (仅调用必要的configure，不生成fixture文件)。
- [ ] 编写 `teardown_class` 清理逻辑。

#### Task 3: 实现test_step
- **文件**: `{当前文件夹}/test_case_序号.py`
- **要求**: 
  - 逻辑参考 `press_config_des`。
  - 代码参考 `example_ke`。
  - 命令参考 `cmd_ke`。
  - **必须确认所有步骤都经过全库检索验证**。

---

## 7. Phase 3: Implementation & Archiving

### 7.1 脚本实现

#### ⚠️ 严格要求：test_case_*.py 必须是纯Python代码

**禁止内容**（绝对不能出现在 test_case_*.py 文件中）：
- ❌ Markdown格式：`# 标题`、`## 章节`、`- [x] 任务`、`- [ ] 待办`
- ❌ Bash脚本：```bash ... ```、```shell ... ```
- ❌ 任务清单：`## Task 0:`、`## Task 1:`、`- [ ] 检查`
- ❌ 思考过程：`## 分析`、`## 推理`、`## 结论`
- ❌ 归档脚本：`mkdir -p`、`mv`、`ls` 等bash命令
- ❌ 文档内容：`## Phase 1:`、`## Phase 2:`、`## Phase 3:`

**正确内容**（test_case_*.py 文件应该只包含）：
- ✅ Python代码和必要注释
- ✅ import语句
- ✅ 测试类定义和测试方法

---

### 7.2 脚本矫正流程（⭐ 强制执行）

**执行时机**: 脚本生成完成后，立即执行矫正流程

**⚠️ 强制要求**: 禁止跳过矫正流程，每次生成脚本后必须执行

#### Step 1: 加载矫正规则库

**必须读取以下文件**：
```bash
# 1. 矫正规则库
Read {skill路径}/knowledge/corrector_rules.md

# 2. 测试仪API校验库
Read {skill路径}/knowledge/testmaster_api_validator.md

# 3. GL对象属性知识库
Read {skill路径}/knowledge/gl_object_properties.md
```

#### Step 2: 执行错误扫描

对生成的 `test_case_*.py` 执行以下检查（**强制全部检查**）：

**P0级检查（禁止内容）**：
- [ ] Markdown格式检测：`# 标题`、`## 章节`、`- [x]`、`- [ ]`
- [ ] Bash命令检测：`mkdir`、`mv`、`ls`、`cp`、`rm`
- [ ] 任务清单检测：`## Task`、`## Phase`

**P1级检查（设备API格式）**：
- [ ] **send函数格式检查**: 检测 `send(` 但不是 `gl.DUT*.send(`
- [ ] **CheckCommand格式检查**: 检测 `CheckCommand(` 但不是 `gl.DUT*.CheckCommand(`
- [ ] **设备命名一致性检查**: 检查设备名是否与topox定义一致

**P1级检查（测试仪API）**：
- [ ] **API存在性检查**: API名称是否在合法列表中
- [ ] **参数名检查**: 参数名是否正确（如 `EthDst` → `DesMac`）
- [ ] **参数类型检查**: `FrameLen` 是否为列表类型
- [ ] **必需参数检查**: IPv6流量是否有 `Ipv6Gateway`

**P2级检查（GL对象引用）**：
- [ ] **硬编码IP检查**: 物理接口IP是否硬编码
- [ ] **硬编码接口名检查**: 接口名是否硬编码

**P2级检查（expect参数）**：
- [ ] **正则元字符检查**: expect字符串中是否有 `*`、`+`、`?` 等

#### Step 3: AI自动修正

**修正执行规范**：

1. **使用search_replace工具**修正每个错误
2. **按优先级修正**：P0 → P1 → P2
3. **记录修正详情**：错误代码、行号、修正前后对比

**常见修正示例**：

```python
# ❌ 检测到错误：send函数格式错误
# 原代码
DUT1.send('display version')

# ✅ 修正后
gl.DUT1.send('display version')
```

```python
# ❌ 检测到错误：测试仪参数名错误
# 原代码
gl.TM.PORT1.CreateIPv6Stream(EthDst='00:11:22:33:44:55')

# ✅ 修正后
gl.TM.PORT1.CreateIPv6Stream(DesMac='00:11:22:33:44:55')
```

```python
# ❌ 检测到错误：FrameLen类型错误
# 原代码
gl.TM.PORT1.CreateStream(FrameLen=128)

# ✅ 修正后
gl.TM.PORT1.CreateStream(FrameLen=[128])
```

```python
# ❌ 检测到错误：IPv6流量缺少网关
# 原代码
gl.TM.PORT1.CreateIPv6Stream(DesIP='2001::1', SrcIP='2001::2')

# ✅ 修正后
gl.TM.PORT1.CreateIPv6Stream(
    DesIP='2001::1',
    SrcIP='2001::2',
    Ipv6Gateway=gl.DUT1.PORT1.ip6  # ← 新增
)
```

#### Step 4: 二次验证

修正完成后，**再次执行Step 2扫描**：

- 如果仍有错误 → 继续修正（最多3次迭代）
- 如果全部通过 → 进入Step 5输出报告

#### Step 5: 输出矫正报告

生成 `{test_abbr}_correction_report.md`，记录：

```markdown
# 脚本矫正报告

## 矫正统计
- 原始脚本: test_case_*.py
- 矫正时间: YYYY-MM-DD HH:MM:SS
- 原始错误数: X个
- 已矫正数: Y个
- 剩余问题: Z个（需人工确认）

## 矫正详情
| 错误代码 | 行号 | 原内容 | 修正后 | 状态 |
|----------|------|--------|--------|------|
| SEND_FORMAT_ERROR | 50 | DUT1.send(...) | gl.DUT1.send(...) | ✅已修正 |
| ETH_PARAM_ERROR | 120 | EthDst=... | DesMac=... | ✅已修正 |
```

---

### 7.3 禁止内容自动清理

**以下内容必须从生成的脚本中移除**：

| 禁止内容 | 检测正则 | 处理方式 |
|----------|----------|----------|
| Markdown标题 | `^#\s+[A-Za-z]`（排除编码声明） | DELETE |
| 任务清单 | `-\s+\[[x ]\]`、`##\s+Task` | DELETE |
| Bash命令 | `mkdir|mv\s+|ls\s+|cp\s+|rm\s+` | DELETE |
| 思考过程 | `##\s+(分析|推理|结论)` | DELETE |

**清理执行**：使用search_replace工具删除所有检测到的禁止内容。

---

## ⭐ H3C设备验证逻辑规范（基于真实pypilot框架示例）

### 核心原则

**验证对象存在**：使用 `expect` 参数
```python
# ✅ 正确：验证ISIS邻居状态为UP（来自真实示例）
gl.DUT1.CheckCommand('验证DUT1与DUT2的ISIS邻居状态为UP',
    cmd='display isis peer',
    expect=['State: Up'],
    not_expect=[],
    stop_max_attempt=15,
    wait_fixed=4)
```

**验证对象不存在**：使用 `not_expect` 参数
```python
# ✅ 正确：验证FIB表项删除成功（来自真实示例）
gl.DUT1.CheckCommand('检查FIB表项删除成功',
    cmd='display fib 0.0.0.0',
    not_expect=['0.0.0.0/0'],
    stop_max_attempt=2,
    wait_fixed=3)
```

### 重要说明

**H3C设备行为特性**：
- 当对象不存在时（路由、邻居、ACL等），H3C设备**不返回 "No matching route found" 等消息**
- 命令直接执行完毕，输出为空或不包含该对象
- 因此，验证"不存在"时使用 `not_expect`，**不要**在 `expect` 中包含 "not found" 类消息

**错误示例**（不要这样做）：
```python
# ❌ 错误：H3C不会返回 "No matching route found"
gl.DUT1.CheckCommand('验证路由不存在',
    cmd='display ip routing-table 192.168.1.0',
    expect=['No matching route found'],  # ← 错误！
    not_expect=['192.168.1.0'])
```

**正确示例**：
```python
# ✅ 正确：使用not_expect验证（来自真实示例）
gl.DUT1.CheckCommand('检查VN表项删除成功',
    cmd=f'display system internal fib vn index {vn_index1}',
    not_expect=['Nexthop: 1.1.1.99', 'LclAddr: 1.1.1.100'],
    stop_max_attempt=2,
    wait_fixed=3)
```

### 参考文档

**H3C验证逻辑详细说明**：
- `knowledge/h3c_verification/README.md` - 基于真实pypilot框架示例

**真实示例来源**：
- `example_ke` 数据库（使用 data_search_h3c_example.py 检索）

---

## ⭐ expect参数使用规范（强制遵守）

### 规则1：禁止在字符串中使用正则表达式语法

**❌ 错误**：在字符串中使用 `*`、`+`、`?`、`$`、`^` 等正则表达式元字符
```python
# ❌ 错误：在字符串中使用通配符
gl.DUT.CheckCommand('验证邻居状态为UP',
    cmd='display isis peer',
    expect=['State: *Up*'],  # ← 错误！这不是pypilot支持的语法
    not_expect=[],
    stop_max_attempt=3,
    wait_fixed=2)
```

**✅ 正确**：使用精确字符串匹配
```python
# ✅ 正确：使用精确字符串
gl.DUT.CheckCommand('验证邻居状态为UP',
    cmd='display isis peer',
    expect=['State: Up'],  # ← 正确：精确匹配
    not_expect=[],
    stop_max_attempt=3,
    wait_fixed=2)
```

**原因**：
- pypilot框架的expect参数支持：**字符串**、**re.compile对象**、元组、列表
- **字符串使用精确匹配**（自动忽略空格差异、默认忽略大小写）
- **正则表达式必须使用 `re.compile()` 编译**
- 在字符串中使用 `*`、`+` 等元字符会被当作字面量，导致匹配失败

---

### 规则2：如需使用正则表达式，必须使用 re.compile

**✅ 正确**：使用正则表达式对象（仅用于复杂场景）
```python
import re

# ✅ 正确：使用re.compile对象
pattern = re.compile(r'Area: 0.0.0.0(?!Area:).*LS ID\s+: 192.168.0.2', re.S)
gl.DUT.CheckCommand('期望LS ID:192.168.0.2信息在Area：0.0.0.0里',
    cmd='display ospf 1 lsdb network',
    expect=[pattern],
    stop_max_attempt=3,
    wait_fixed=2)
```

**适用场景**：
- 需要复杂的模式匹配（如负向前瞻、多行匹配）
- 其他检查方式（字符串、表格、分组）无法满足需求

**注意**：
- **大多数场景使用字符串匹配即可**
- 正则表达式应谨慎使用，优先使用框架提供的 `_table`、`_group`、`_range` 等方法
- 必须保证正则表达式的正确性

---

### 规则3：优先使用框架提供的检查方法

#### 3.1 字符串匹配（推荐，适用于大多数场景）

```python
# ✅ 推荐：精确字符串匹配
gl.DUT.CheckCommand('验证ISIS邻居状态为UP',
    cmd='display isis peer',
    expect=['State: Up'],
    not_expect=[],
    stop_max_attempt=15,
    wait_fixed=4)
```

#### 3.2 表格检查（推荐用于表格数据）

```python
# ✅ 推荐：使用_table检查表格
gl.DUT.CheckCommand('检查路由表信息，预期0.0.0.0的NextHop、Interface值正确',
    cmd='display ip routing-table',
    expect=['_table(Destination/Mask, NextHop, Interface, 0.0.0.0/32, 127.0.0.1, InLoop0)'],
    stop_max_attempt=3,
    wait_fixed=2)
```

#### 3.3 分组检查（推荐用于多行数据）

```python
# ✅ 推荐：使用_group检查多行数据
gl.DUT.CheckCommand('检查cfd ais的信息，预期Service instance: 20的AIS报文的发送级别和抑制告警的状态正确',
    cmd='display cfd ais',
    expect=['_group(Service instance: 20, AIS level: 3, AIS period: 60s)'],
    stop_max_attempt=3,
    wait_fixed=2)
```

#### 3.4 范围检查（推荐用于数字范围）

```python
# ✅ 推荐：使用_range检查数字范围
gl.DUT.CheckCommand('检查ip statistics的信息，预期Input的sum统计在指定范围',
    cmd='display ip statistics',
    expect=['_group(Input:, sum _range(270,280), flag=indent)'],
    stop_max_attempt=3,
    wait_fixed=2)
```

#### 3.5 正则表达式对象（谨慎使用）

```python
# ⚠️  谨慎使用：仅在复杂场景使用
import re

pattern = re.compile(r'State:\s+\w+', re.S)
gl.DUT.CheckCommand('验证邻居状态',
    cmd='display isis peer',
    expect=[pattern],
    stop_max_attempt=3,
    wait_fixed=2)
```

---

### 常见错误示例

#### 错误1：在字符串中使用通配符

```python
# ❌ 错误
gl.DUT.CheckCommand('验证路由存在',
    cmd='display ip routing-table',
    expect=['192.168.*'])  # ← 错误！*会被当作字面量

# ✅ 正确
gl.DUT.CheckCommand('验证路由存在',
    cmd='display ip routing-table',
    expect=['192.168.1.0'])  # ← 精确匹配
```

#### 错误2：在字符串中使用正则表达式元字符

```python
# ❌ 错误
gl.DUT.CheckCommand('验证接口状态',
    cmd='display interface GigabitEthernet1/0/1',
    expect=['State: .+'])  # ← 错误！.+不会被解释为正则表达式

# ✅ 正确
gl.DUT.CheckCommand('验证接口状态',
    cmd='display interface GigabitEthernet1/0/1',
    expect=['Line protocol current state: UP'])  # ← 精确匹配
```

#### 错误3：混淆Shell通配符与正则表达式

```python
# ❌ 错误：混淆Shell通配符
gl.DUT.CheckCommand('验证邻居状态',
    cmd='display isis peer',
    expect=['State: Up', 'Down'])  # ← 误以为可以匹配 "Up" 或 "Down"

# ✅ 正确：使用relationship参数
gl.DUT.CheckCommand('验证邻居状态',
    cmd='display isis peer',
    expect=['State: Up', 'State: Down'],  # ← 明确列出所有可能
    relationship='or',
    stop_max_attempt=3,
    wait_fixed=2)
```

---

### 验证检查清单

生成CheckCommand后，必须检查以下项目：

**expect参数检查**：
- [ ] expect中不包含 `*`、`+`、`?`、`$`、`^` 等正则表达式元字符（除非是re.compile对象）
- [ ] 优先使用字符串精确匹配
- [ ] 复杂场景优先使用 `_table`、`_group`、`_range` 等方法
- [ ] 如需正则表达式，必须使用 `re.compile()` 编译

**参考文档**：
- pypilot框架文档：`/home/h16540/project/pypilot/6_.rst`（第549-599行：基于正则表达式对象检查）
- expect参数使用规范：`knowledge/h3c_verification/expect_usage_rules.md`
