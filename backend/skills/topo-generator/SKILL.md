---
name: topo-generator
description: 生成并配置用于新华三技术有限公司H3C网络设备自动化的default.topox文件，负责自动化环境的组网描述搭建。
---

# 网络测试环境生成器

## 目标
参考工作流程制定`Todo List`, 按照任务列表, 生成 `default.topox` 文件，该文件是网络设备测试背景的代码文件。它负责测试背景搭建和测试背景清理，确保所有网络测试用例在统一的组网环境中执行并提供设备资源、拓扑配置和测试数据的共享机制。

## 工作流程

### 步骤 1：初始化检查
目标：确保工作区内存在一个可用的 `default.topox` 基准文件。

1. **检查文件**：使用 `Ls` 检查当前工作区是否存在 `default.topox`。
2. **执行拷贝 (如果缺失)**：
   - **若文件不存在**：
     - 参考`{当前skill路径}/templates/default.topox`进行步骤 2生成default.topox文件

   - **若文件已存在**：
     - 需要判断当前topo文件是否满足测试点需求，如果满足则不用修改直接退出，如果不满足需要进行步骤 2生成default.topox文件。

### 步骤 2：生成default.topox文件
目标：在当前工作区下生成符合xml格式的default.topox文件

**严禁事项：**
- **严禁**不能使用GigabitEthernet1/0/1这种实际端口的名字在topox文件中
例如：
<NODE>
  <DEVICE>DUT1</DEVICE>
  <PORT>
    <NAME>GigabitEthernet1/0/1</NAME> ----- 是错误的要写成<NAME>PORT1</NAME>
    <TYPE/>
    <IPAddr>10.1.1.1</IPAddr>
    <IPv6Addr/>
    <SLOT_TYPE/>
    <TAG/>
  </PORT>
</NODE>

- **必须**生成完default.topox后一定要进行步骤3的校验

**必做事项**
- **Todo List**：根据测试点设计基础组网，H3C交换机设备类型统一为CmwDevice，测试仪类型统一为TestMaster，主机类型为LocalHost
- **⭐ 重要**：必须根据测试用例的实际需求决定是否包含测试仪（见步骤 2.X）
- **更新计划**：每轮生成完topo后需要校验是否和测试点需求符合，不符合需要修改Todo List。

---

### 步骤 2.X：根据测试用例需求调整 topox（⭐ 新增，关键）

**目的**：确保生成的 topox 文件只包含测试用例实际需要的设备，避免添加不必要的测试仪。

**问题背景**：
- 模板文件（tempates/default.topox）中包含测试仪（TestMaster1、LocalHost1）
- 但并非所有测试用例都需要测试仪
- 如果测试用例只需要纯设备配置，不应该包含测试仪

**执行步骤**：

#### 2.X.1 读取并分析测试用例

**1. 读取 test_case.yaml**：
```bash
Read: test_case.yaml
```

**2. 读取 testCase.json**：
```bash
Read: testCase.json
```

#### 2.X.2 判断是否需要测试仪

**判断标准**（满足任一条件即表示需要测试仪）：

**标准1：检查 devices 字段**
```yaml
# ✅ 需要测试仪
test_background:
  topology:
    devices:
      - "RT1"
      - "RT2"
      - "TestMaster"  # ← 明确包含测试仪
```

**标准2：检查 tasks 中的 device 字段**
```yaml
# ✅ 需要测试仪
tasks:
  - name: "配置测试仪发送流量"
    device: "TestMaster"  # ← device 字段为 "TestMaster"
    commands: [...]
```

**标准3：检查 commands 中的测试仪命令**
```yaml
# ✅ 需要测试仪
tasks:
  - device: "RT1"
    commands:
      - "_testmaster_config: port=Port1, stream=arp_request"  # ← 测试仪命令
      - "_testmaster_capture: ..."
      - "_testmaster_stats: ..."
```

**测试仪命令特征**：
- 以 `_testmaster_` 开头
- 常见前缀：
  - `_testmaster_config:` - 配置测试仪流量
  - `_testmaster_capture:` - 捕获测试仪流量
  - `_testmaster_stats:` - 读取测试仪统计

#### 2.X.3 调整 topox 内容

**如果不需要测试仪**：
- ✅ 从 topox 中删除所有 TestMaster 相关的 `<DEVICE>` 定义
- ✅ 从 topox 中删除所有 TestMaster 相关的 `<LINK>` 定义
- ✅ 只保留测试用例中实际需要的设备（如 DUT1、DUT2）

**示例：删除测试仪**
```xml
<!-- ❌ 删除这些 DEVICE 定义 -->
<DEVICE>
  <PROPERTY>
    <NAME>TestMaster1</NAME>
    <TYPE>TestMaster</TYPE>
    ...
  </PROPERTY>
</DEVICE>
<DEVICE>
  <PROPERTY>
    <NAME>TestMaster2</NAME>
    <TYPE>TestMaster</TYPE>
    ...
  </PROPERTY>
</DEVICE>

<!-- ❌ 删除这些 LINK 定义 -->
<LINK>
  <NODE>
    <DEVICE>TestMaster1</DEVICE>
    <PORT><NAME>PORT1</NAME>...</PORT>
  </NODE>
  <NODE>
    <DEVICE>DUT1</DEVICE>
    <PORT><NAME>PORT3</NAME>...</PORT>
  </NODE>
</LINK>
<LINK>
  <NODE>
    <DEVICE>TestMaster2</DEVICE>
    <PORT><NAME>PORT1</NAME>...</PORT>
  </NODE>
  <NODE>
    <DEVICE>DUT2</DEVICE>
    <PORT><NAME>PORT3</NAME>...</PORT>
  </NODE>
</LINK>
```

**如果需要测试仪**：
- ✅ 保留模板中的测试仪定义
- ✅ 根据实际需求调整测试仪数量（1个或多个）
- ✅ 根据实际需求调整测试仪连线

#### 2.X.4 设备名称映射

**设备名称对应关系**：
```
testCase.json / test_case.yaml  →  default.topox
----------------------------------------
RT1                              →  DUT1
RT2                              →  DUT2
RT3                              →  DUT3
TestMaster                       →  TestMaster1
TestMaster1                      →  TestMaster1
TestMaster2                      →  TestMaster2
```

**映射规则**：
- `RTx` → `DUTx`（被测设备）
- `TestMaster` / `TestMaster1` → `TestMaster1`（测试仪）
- `TestMaster2` → `TestMaster2`（第二个测试仪）

#### 2.X.5 调整示例

**示例1：不需要测试仪的测试用例（如 TC003）**

**test_case.yaml**:
```yaml
test_background:
  topology:
    devices:
      - "RT1"
      - "RT2"  # ← 只有 RT1 和 RT2

tasks:
  - device: "RT1"  # ← 只操作 RT1
    commands: [...]
```

**生成的 default.topox**:
```xml
<DEVICE_LIST>
  <DEVICE>
    <PROPERTY>
      <NAME>DUT1</NAME>
      <TYPE>CmwDevice</TYPE>
      ...
    </PROPERTY>
  </DEVICE>
  <DEVICE>
    <PROPERTY>
      <NAME>DUT2</NAME>
      <TYPE>CmwDevice</TYPE>
      ...
    </PROPERTY>
  </DEVICE>
  <!-- ❌ 不包含 TestMaster1 和 TestMaster2 -->
</DEVICE_LIST>
<LINK_LIST>
  <LINK>
    <NODE>
      <DEVICE>DUT1</DEVICE>
      <PORT><NAME>PORT1</NAME>...</PORT>
    </NODE>
    <NODE>
      <DEVICE>DUT2</DEVICE>
      <PORT><NAME>PORT1</NAME>...</PORT>
    </NODE>
  </LINK>
  <LINK>
    <NODE>
      <DEVICE>DUT1</DEVICE>
      <PORT><NAME>PORT2</NAME>...</PORT>
    </NODE>
    <NODE>
      <DEVICE>DUT2</DEVICE>
      <PORT><NAME>PORT2</NAME>...</PORT>
    </NODE>
  </LINK>
  <!-- ❌ 不包含 TestMaster 相关的 LINK -->
</LINK_LIST>
```

**示例2：需要测试仪的测试用例**

**test_case.yaml**:
```yaml
test_background:
  topology:
    devices:
      - "RT1"
      - "RT2"
      - "TestMaster"  # ← 明确需要测试仪

tasks:
  - name: "配置测试仪发送ARP Request流"
    device: "TestMaster"  # ← 使用测试仪
    commands:
      - "_testmaster_config: port=Port1, stream=arp_request"
```

**生成的 default.topox**:
```xml
<DEVICE_LIST>
  <DEVICE>
    <PROPERTY>
      <NAME>DUT1</NAME>
      <TYPE>CmwDevice</TYPE>
      ...
    </PROPERTY>
  </DEVICE>
  <DEVICE>
    <PROPERTY>
      <NAME>DUT2</NAME>
      <TYPE>CmwDevice</TYPE>
      ...
    </PROPERTY>
  </DEVICE>
  <!-- ✅ 包含 TestMaster1 -->
  <DEVICE>
    <PROPERTY>
      <NAME>TestMaster1</NAME>
      <TYPE>TestMaster</TYPE>
      ...
    </PROPERTY>
  </DEVICE>
</DEVICE_LIST>
<LINK_LIST>
  <LINK>
    <NODE>
      <DEVICE>DUT1</DEVICE>
      <PORT><NAME>PORT1</NAME>...</PORT>
    </NODE>
    <NODE>
      <DEVICE>DUT2</DEVICE>
      <PORT><NAME>PORT1</NAME>...</PORT>
    </NODE>
  </LINK>
  <!-- ✅ 包含 TestMaster1 的连线 -->
  <LINK>
    <NODE>
      <DEVICE>TestMaster1</DEVICE>
      <PORT><NAME>PORT1</NAME>...</PORT>
    </NODE>
    <NODE>
      <DEVICE>DUT1</DEVICE>
      <PORT><NAME>PORT2</NAME>...</PORT>
    </NODE>
  </LINK>
</LINK_LIST>
```

#### 2.X.6 校验清单

生成 topox 后，必须校验：

- [ ] 设备数量与 test_case.yaml 一致
  - 如果 test_case.yaml 中 devices = ["RT1", "RT2"]
  - topox 中应该只有 DUT1 和 DUT2，不应该有 TestMaster
- [ ] 如果不需要测试仪，topox 中不包含任何 TestMaster 相关的 DEVICE 和 LINK
- [ ] 如果需要测试仪，topox 中包含正确数量的 TestMaster 设备
- [ ] 所有端口名称使用逻辑命名（PORT1, PORT2, ...），不使用实际端口名
- [ ] XML 格式正确

#### 2.X.7 测试用例端口配置规则（⭐ 新增，关键）

**目的**：根据测试用例类型生成正确的端口配置，避免映射错误

**问题背景**：
- 路由协议测试用例需要使用三层接口（`Ethernet(L3)`），否则会导致脚本中接口映射错误
- **所有测试用例都不应该在topox中预配置IP地址**，IP地址应该在测试脚本中动态配置
- 预配置IP地址会导致与测试脚本中的配置冲突或引入不确定性

**⭐ 核心规则**：
1. **所有测试用例的 `IPAddr` 和 `IPv6Addr` 都必须为空**
2. **路由协议测试用例的 `TYPE` 必须为 `Ethernet(L3)`**
3. **非路由协议测试用例的 `TYPE` 必须为空**

**执行步骤**：

##### 2.X.7.1 识别路由协议测试用例

**判断标准**（满足任一条件即为路由协议测试用例）：

**标准1：检查测试用例目录名**
```bash
# 测试用例目录名包含路由协议关键字
grep -E "OSPF|IS-IS|ISIS|BGP|RIP|OSPFv3|BGP4+|SRv6|IPv6|路由|发布缺省路由|路由聚合|路由引入|路由策略" testCase.json
```

**常见路由协议关键字**（不区分大小写）：
- **OSPF系列**：OSPF、OSPFv2、OSPFv3
- **IS-IS系列**：IS-IS、ISIS
- **BGP系列**：BGP、BGP4+、BGP4、EBGP、IBGP
- **RIP系列**：RIP、RIPng
- **SRv6系列**：SRv6、Segment Routing、SR-MPLS、SRv6 TE、SRv6 VPN
- **IPv6路由**：IPv6静态路由、IPv6路由策略
- **路由功能**：路由策略、路由聚合、发布缺省路由、路由引入、路由过滤、路由优先级

**标准2：检查 L6_name 字段**
```json
// testCase.json
{
  "test_cases": [
    {
      "L6_name": "配置OSPF发布缺省路由"  // ← 包含 OSPF
    },
    {
      "L6_name": "配置SRv6 TE Policy"    // ← 包含 SRv6
    }
  ]
}
```

**标准3：检查 description 字段**
```json
{
  "description": "验证 IPv4 IS-IS 发布 Level-2 缺省路由的基本功能"  // ← 包含 IS-IS
}
```

**标准4：检查 test_background 的 base_config**
```json
{
  "test_background": {
    "base_config": {
      "isis_process": "isis 1",     // ← 包含路由协议配置
      "ospf_process": "ospf 1",
      "bgp_process": "bgp 100",
      "srv6_enabled": "true"
    }
  }
}
```

**标准5：检查 test_case.yaml 中的任务**
```yaml
# test_case.yaml
tasks:
  - name: "配置IS-IS进程"
    commands:
      - "isis 1"
      - "network 10.1.1.0 0.0.0.255"

  - name: "配置SRv6"
    commands:
      - "segment-routing ipv6"
      - "locator abc ipv6 prefix 2001:DB8:::64 32"
```

##### 2.X.7.2 路由协议测试用例的端口配置

**如果识别为路由协议测试用例**：

**端口配置规则**：
```xml
<PORT>
  <NAME>PORT1</NAME>
  <TYPE>Ethernet(L3)</TYPE>    <!-- ⭐ 必须为 Ethernet(L3) -->
  <IPAddr/>                     <!-- ⭐ 必须为空 -->
  <IPv6Addr/>                   <!-- ⭐ 必须为空 -->
  <SLOT_TYPE/>
  <TAG/>
</PORT>
```

**关键规则**：
1. ✅ **TYPE 必须明确设置为 `Ethernet(L3)`**
2. ✅ **IPAddr 必须为空标签 `<IPAddr/>`**
3. ✅ **IPv6Addr 必须为空标签 `<IPv6Addr/>`**
4. ✅ **不要预配置任何IP地址**

**生成示例（路由协议测试用例）**：
```xml
<LINK_LIST>
  <LINK>
    <NODE>
      <DEVICE>DUT1</DEVICE>
      <PORT>
        <NAME>PORT1</NAME>
        <TYPE>Ethernet(L3)</TYPE>    <!-- 三层接口 -->
        <IPAddr/>                     <!-- IP为空 -->
        <IPv6Addr/>                   <!-- IPv6为空 -->
        <SLOT_TYPE/>
        <TAG/>
      </PORT>
    </NODE>
    <NODE>
      <DEVICE>DUT2</DEVICE>
      <PORT>
        <NAME>PORT1</NAME>
        <TYPE>Ethernet(L3)</TYPE>    <!-- 三层接口 -->
        <IPAddr/>                     <!-- IP为空 -->
        <IPv6Addr/>                   <!-- IPv6为空 -->
        <SLOT_TYPE/>
        <TAG/>
      </PORT>
    </NODE>
  </LINK>
</LINK_LIST>
```

##### 2.X.7.3 非路由协议测试用例的端口配置

**如果识别为非路由协议测试用例**（如端口状态、VLAN、链路聚合、接口配置等）：

**端口配置规则**：
```xml
<PORT>
  <NAME>PORT1</NAME>
  <TYPE/>              <!-- ⭐ 必须为空 -->
  <IPAddr/>             <!-- ⭐ 必须为空 -->
  <IPv6Addr/>           <!-- ⭐ 必须为空 -->
  <SLOT_TYPE/>
  <TAG/>
</PORT>
```

**关键规则**：
1. ✅ **TYPE 必须为空 `<TYPE/>`**
2. ✅ **IPAddr 必须为空 `<IPAddr/>`**
3. ✅ **IPv6Addr 必须为空 `<IPv6Addr/>`**

**⭐ 重要说明**：
- **非路由协议测试用例不需要在topox中预配置IP地址**
- IP地址应该在测试脚本中根据需要动态配置
- 这样可以避免IP冲突和配置不一致的问题

**生成示例（端口状态测试用例）**：
```xml
<LINK_LIST>
  <LINK>
    <NODE>
      <DEVICE>DUT1</DEVICE>
      <PORT>
        <NAME>PORT1</NAME>
        <TYPE/>              <!-- TYPE为空 -->
        <IPAddr/>             <!-- IP为空 -->
        <IPv6Addr/>           <!-- IPv6为空 -->
        <SLOT_TYPE/>
        <TAG/>
      </PORT>
    </NODE>
    <NODE>
      <DEVICE>DUT2</DEVICE>
      <PORT>
        <NAME>PORT1</NAME>
        <TYPE/>              <!-- TYPE为空 -->
        <IPAddr/>             <!-- IP为空 -->
        <IPv6Addr/>           <!-- IPv6为空 -->
        <SLOT_TYPE/>
        <TAG/>
      </PORT>
    </NODE>
  </LINK>
</LINK_LIST>
```

##### 2.X.7.4 判断流程图

```
1. 读取 testCase.json 和 test_case.yaml
   │
   ├─ 检查目录名是否包含路由协议关键字？
   ├─ 检查 L6_name 是否包含路由协议关键字？
   ├─ 检查 description 是否包含路由协议关键字？
   ├─ 检查 base_config 是否包含路由协议配置？
   └─ 检查 test_case.yaml 中的命令？

2. 判断结果
   │
   ├─ 是路由协议测试用例
   │  ├─ TYPE = "Ethernet(L3)"
   │  ├─ IPAddr = "" (空)
   │  └─ IPv6Addr = "" (空)
   │
   └─ 非路由协议测试用例
      ├─ TYPE = "" (空)
      ├─ IPAddr = "" (空)
      └─ IPv6Addr = "" (空)
```

##### 2.X.7.5 完整路由协议关键字清单

**必须识别的路由协议关键字**（不区分大小写）：

**动态路由协议**：
- OSPF、OSPFv2、OSPFv3
- IS-IS、ISIS
- BGP、BGP4+、BGP4、EBGP、IBGP
- RIP、RIPng

**SRv6系列**：
- SRv6
- Segment Routing、SR-MPLS
- SRv6 TE、SRv6 TE Policy
- SRv6 VPN、SRv6 L3VPN、SRv6 L2VPN
- SID、Locator、End.X、End.T

**IPv6路由**：
- IPv6静态路由
- IPv6路由策略
- IPv6路由引入

**路由功能**：
- 路由策略
- 路由聚合
- 发布缺省路由
- 路由引入、路由重分发
- 路由过滤
- 路由优先级
- 缺省路由、默认路由
- 静态路由

**组合关键字**（常见描述）：
- "IS-IS发布缺省路由"
- "OSPF路由引入"
- "BGP路由策略"
- "SRv6 TE Policy"
- "配置IPv6静态路由"

##### 2.X.7.6 校验清单

生成 topox 后，必须校验：

**所有测试用例必须满足**：
- [ ] 所有 PORT 的 IPAddr 为空 `<IPAddr/>`
- [ ] 所有 PORT 的 IPv6Addr 为空 `<IPv6Addr/>`

**路由协议测试用例额外必须满足**：
- [ ] 所有 PORT 的 TYPE 为 `Ethernet(L3)`

**非路由协议测试用例额外必须满足**：
- [ ] 所有 PORT 的 TYPE 为空 `<TYPE/>`

#### 2.X.6 3设备拓扑判断逻辑（⭐ 路由协议测试专用）

**目的**：判断路由协议测试用例是否需要3设备拓扑

**判断标准**（满足任一条件即需要3设备拓扑）：

**标准1：路由协议邻居建立**
```yaml
# ✅ 需要3设备：DUT1和DUT2建立路由协议邻居
tasks:
  - name: "配置BGP邻居"
    device: "DUT1"
    commands:
      - "bgp 100"
      - "peer 30.1.1.3 as-number 200"  # ← 邻居IP在DUT2的直连网段

# 拓扑需求：DUT1 --- DUT2 --- DUT3
# - DUT1和DUT2建立BGP邻居
# - DUT2作为中间设备，需要配置直连路由确保端到端连通性
```

**标准2：路由协议流量转发验证**
```yaml
# ✅ 需要3设备：验证路由协议流量转发
tasks:
  - name: "验证BGP路由流量转发"
    device: "TestMaster1"
    commands:
      - "_testmaster_config: port=PORT1, stream=bgp_traffic"
      - "_testmaster_stats: port=PORT1, tx_frames"

# 拓扑需求：TM PORT1 --- DUT1 --- DUT2 --- TM PORT2
# - DUT2作为中间设备转发流量
# - 需要配置静态路由确保基础连通性
```

**标准3：路由聚合/ECMP/FRR等高级功能**
```yaml
# ✅ 需要3设备：验证路由聚合功能
test_background:
  devices:
    - "RT1"
    - "RT2"
    - "RT3"  # ← 3个设备

tasks:
  - name: "配置BGP路由聚合"
    device: "RT2"
    commands:
      - "aggregate 10.0.0.0 255.255.0.0"

# 拓扑需求：DUT1 --- DUT2 (ABR/ASBR) --- DUT3
# - DUT2执行路由聚合
# - 需要验证聚合路由的流量转发
```

**3设备拓扑配置要求**：

1. **设备列表**：
   ```xml
   <DEVICE_LIST>
     <DEVICE>
       <PROPERTY>
         <NAME>DUT1</NAME>
         <TYPE>CmwDevice</TYPE>
       </PROPERTY>
     </DEVICE>
     <DEVICE>
       <PROPERTY>
         <NAME>DUT2</NAME>  <!-- 中间设备 -->
         <TYPE>CmwDevice</TYPE>
       </PROPERTY>
     </DEVICE>
     <DEVICE>
       <PROPERTY>
         <NAME>DUT3</NAME>
         <TYPE>CmwDevice</TYPE>
       </PROPERTY>
     </DEVICE>
   </DEVICE_LIST>
   ```

2. **链路连接**：
   ```xml
   <LINK_LIST>
     <!-- DUT1 --- DUT2 -->
     <LINK>
       <NODE>
         <DEVICE>DUT1</DEVICE>
         <PORT><NAME>PORT1</NAME><TYPE>Ethernet(L3)</TYPE><IPAddr/><IPv6Addr/></PORT>
       </NODE>
       <NODE>
         <DEVICE>DUT2</DEVICE>
         <PORT><NAME>PORT1</NAME><TYPE>Ethernet(L3)</TYPE><IPAddr/><IPv6Addr/></PORT>
       </NODE>
     </LINK>
     <!-- DUT2 --- DUT3 -->
     <LINK>
       <NODE>
         <DEVICE>DUT2</DEVICE>
         <PORT><NAME>PORT2</NAME><TYPE>Ethernet(L3)</TYPE><IPAddr/><IPv6Addr/></PORT>
       </NODE>
       <NODE>
         <DEVICE>DUT3</DEVICE>
         <PORT><NAME>PORT1</NAME><TYPE>Ethernet(L3)</TYPE><IPAddr/><IPv6Addr/></PORT>
       </NODE>
     </LINK>
   </LINK_LIST>
   ```

3. **关键验证点**：
   - ✅ 所有PORT的TYPE为Ethernet(L3)
   - ✅ IPAddr和IPv6Addr为空（由conftest.py配置）
   - ✅ 中间设备DUT2需要配置静态路由（在conftest.py中）
   - ✅ 需要验证直连路由存在（在测试脚本中）

**2设备拓扑场景**（不需要第3个设备）：
- 纯配置验证（不需要流量转发）
- 单设备功能测试（如接口配置、VLAN等）
- 二层协议测试（如STP、LACP等）

---

### 步骤 3：校验default.topox
目标：校验default.topox，需要满足xml格式要求，同时需要满足测试点需求
测试点需求，包括设备以及连线数量，所有的端口NAME都必须是PORT1，PORT2,PORT3等简洁的逻辑名字命名永远不要用GigabitEthernet1/0/1，GigabitEthernet1/0/2这种长的端口名

**必做满足**
1. 满足测试点需求，包括设备以及连线数量，topox描述中设计的H3C交换机设备不要少于2台
2. LINK中设备端口的PORT NAME必须要用PORT1，PORT2,PORT3等简洁的逻辑名字命名，不能使用GigabitEthernet1/0/1这种实际端口的名字
3. **⭐ 所有测试用例的IPAddr和IPv6Addr必须为空，不要在topox中预配置IP地址**
4. **⭐ 如果是路由协议测试用例（如OSPF/IS-IS/BGP/RIP/SRv6等），所有PORT的TYPE必须为Ethernet(L3)；如果是非路由协议测试用例（如端口状态/VLAN/链路聚合等），TYPE必须为空**
5. 满足xml格式要求
6. H3C交换机设备类型统一为CmwDevice，测试仪类型统一为TestMaster，主机类型为LocalHost(尽量使用设备和测试仪模拟)
7. 需要有NETWORK，DEVICE_LIST，DEVICE，LINK_LIST，LINK，NODE等标签，参考`{当前skill路径}/templates/default.topox`中的内容格式，不允许删除标签
8. 生成的default.topox要放在当前工作区下，如果已经存在则覆盖掉原有的default.topox