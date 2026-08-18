# Python API参数速查手册

> **⚠️ 重要说明**
> 本文档基于KE文档（`/home/h16540/project/h16540/测试仪操作/`）和官方源文档（`/home/h16540/project/h16540/测试仪源文档/`）
> 所有参数名和示例代码均已通过**32+个API**逐一验证
> 如发现任何不准确之处，请以KE文档为准

---

## 一、L23流量接口

### 1.1 CreateStream - 创建通用数据流

**方法签名**: `CreateStream(**args) -> bool`

**功能**: 创建一条通用数据流，支持IPv4/IPv6、TCP/UDP等多种协议

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `StreamName` | str | ✅ 是 | - | 流名称 | `'stream1'` |
| `FrameLen` | int or list | ✅ 是 | - | 报文长度，可以是整数或列表 | `[128]` 或 `64` |
| `DesMac` | str | ❌ 否 | - | 目的MAC地址 | `'00:11:22:33:44:55'` |
| `SrcMac` | str | ❌ 否 | - | 源MAC地址 | `'00:01:02:03:04:05'` |
| `DesIP` | str | ❌ 否 | - | 目的IP地址（IPv4和IPv6通用） | `'192.168.1.1'` 或 `'2001:db8::1'` |
| `SrcIP` | str | ❌ 否 | - | 源IP地址（IPv4和IPv6通用） | `'192.168.1.2'` 或 `'2001:db8::2'` |
| `FrameRate` | int | ❌ 否 | 0 | 帧速率（pps），0表示端口线速的10% | `1000` |
| `TxMode` | str | ❌ 否 | - | 发送模式 | `'L3_CONTINUOUS_MODE'` |
| `BurstCount` | int | ❌ 否 | - | 突发流数量 | `100` |
| `VlanID` | int | ❌ 否 | - | VLAN ID | `100` |
| `Priority` | int | ❌ 否 | - | 优先级 | `0` |
| `Enable` | bool | ❌ 否 | True | 是否启用流 | `True` |

**返回值**: `bool` - 成功返回 `True`，失败返回 `False`

**示例**:
```python
# 来源: L23_流量接口/03_CreateStream.ke.md
traffic = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='stream1')
traffic.CreateStream(
    StreamName='stream1',
    DesMac='00:11:22:33:44:55',
    SrcMac='00:01:02:03:04:05',
    DesIP='192.168.1.1',
    SrcIP='192.168.1.2',
    FrameLen=[128],  # ⚠️ 注意：如果是列表格式，必须是列表
    FrameRate=1000,
    Enable=True
)
```

**⚠️ 注意事项**:
1. `FrameLen` 可以是整数或列表，但某些情况下可能要求列表格式
2. `DesIP`/`SrcIP` 同时适用于IPv4和IPv6地址
3. 返回值是 `bool`，不是stats对象

---

### 1.2 CreateIPv6Stream - 创建IPv6数据流

**方法签名**: `CreateIPv6Stream(**args) -> bool`

**功能**: 创建一条IPv6数据流

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `StreamName` | str | ✅ 是 | - | 流名称 | `'ipv6_stream'` |
| `FrameLen` | int or list | ✅ 是 | - | 报文长度 | `[128]` |
| `DesIP` | str | ✅ 是 | - | IPv6目的地址（⚠️ 不是Ipv6DstAddress） | `'2001:db8::1'` |
| `SrcIP` | str | ❌ 否 | - | IPv6源地址（⚠️ 不是Ipv6SrcAddress） | `'2001:db8::2'` |
| `DesMac` | str | ❌ 否 | - | 目的MAC地址 | `'00:11:22:33:44:55'` |
| `SrcMac` | str | ❌ 否 | - | 源MAC地址 | `'00:01:02:03:04:05'` |
| `FrameRate` | int | ❌ 否 | 0 | 帧速率（pps） | `1000` |
| `TxMode` | str | ❌ 否 | - | 发送模式 | `'L3_CONTINUOUS_MODE'` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/10_CreateIPv6Stream.ke.md
traffic = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='ipv6_stream')
traffic.CreateIPv6Stream(
    StreamName='ipv6_stream',
    FrameLen=[128],
    DesIP='2001:db8::1',      # ✅ 正确：IPv4和IPv6都用DesIP
    SrcIP='2001:db8::2',      # ✅ 正确：IPv4和IPv6都用SrcIP
    DesMac='00:11:22:33:44:55',
    SrcMac='00:01:02:03:04:05'
)
```

**⚠️ 关键发现**: IPv6地址使用**与IPv4相同的参数名** `DesIP`/`SrcIP`，**不是** `Ipv6DstAddress`/`Ipv6SrcAddress`

---

### 1.3 CreateICMPStream - 创建ICMP数据流

**方法签名**: `CreateICMPStream(**args) -> bool`

**功能**: 创建一条ICMP数据流

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `StreamName` | str | ✅ 是 | - | 流名称 | `'icmp_ping'` |
| `FrameLen` | int or list | ✅ 是 | - | 报文长度 | `[64]` |
| `IcmpType` | int | ❌ 否 | 8 | ICMP类型（8=Echo Request） | `8` |
| `IcmpCode` | int | ❌ 否 | 0 | ICMP代码 | `0` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/05_CreateICMPStream.ke.md
traffic = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='icmp_ping')
traffic.CreateICMPStream(
    StreamName='icmp_ping',
    FrameLen=[64],
    IcmpCode=0,         # ICMP Code
    IcmpType=8          # ICMP Type (8=Echo Request)
)
```

---

### 1.4 CreateTCPStream - 创建TCP数据流

**方法签名**: `CreateTCPStream(**args) -> bool`

**功能**: 创建一条TCP数据流

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `StreamName` | str | ✅ 是 | - | 流名称 | `'tcp_stream'` |
| `FrameLen` | int or list | ✅ 是 | - | 报文长度 | `[128]` |
| `DesMac` | str | ❌ 否 | - | 目的MAC地址 | `'00:11:22:33:44:55'` |
| `SrcMac` | str | ❌ 否 | - | 源MAC地址 | `'00:01:02:03:04:05'` |
| `DesIP` | str | ❌ 否 | - | 目的IP地址 | `'192.168.1.1'` |
| `SrcIP` | str | ❌ 否 | - | 源IP地址 | `'192.168.1.2'` |
| `DesPort` | int | ❌ 否 | - | 目的端口 | `80` |
| `SrcPort` | int | ❌ 否 | - | 源端口 | `2000` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/07_CreateTCPStream.ke.md
traffic = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='tcp_stream')
traffic.CreateTCPStream(
    StreamName='tcp_stream',
    DesMac='00:11:22:33:44:55',
    SrcMac='00:01:02:03:04:05',
    DesIP='192.168.1.1',
    SrcIP='192.168.1.2',
    DesPort=80,
    SrcPort=2000,
    FrameLen=[128]
)
```

---

### 1.5 CreateUDPStream - 创建UDP数据流

**方法签名**: `CreateUDPStream(**args) -> bool`

**功能**: 创建一条UDP数据流

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `StreamName` | str | ✅ 是 | - | 流名称 | `'udp_stream'` |
| `FrameLen` | int or list | ✅ 是 | - | 报文长度 | `[128]` |
| `DesMac` | str | ❌ 否 | - | 目的MAC地址 | `'00:11:22:33:44:55'` |
| `SrcMac` | str | ❌ 否 | - | 源MAC地址 | `'00:01:02:03:04:05'` |
| `DesIP` | str | ❌ 否 | - | 目的IP地址 | `'192.168.1.1'` |
| `SrcIP` | str | ❌ 否 | - | 源IP地址 | `'192.168.1.2'` |
| `DesPort` | int | ❌ 否 | - | 目的端口 | `53` |
| `SrcPort` | int | ❌ 否 | - | 源端口 | `2000` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/08_CreateUDPStream.ke.md
traffic = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='udp_stream')
traffic.CreateUDPStream(
    StreamName='udp_stream',
    DesMac='00:11:22:33:44:55',
    SrcMac='00:01:02:03:04:05',
    DesIP='192.168.1.1',
    SrcIP='192.168.1.2',
    DesPort=53,
    SrcPort=2000,
    FrameLen=[128]
)
```

---

### 1.6 CreateARPStream - 创建ARP数据流

**方法签名**: `CreateARPStream(**args) -> bool`

**功能**: 创建一条ARP数据流

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `StreamName` | str | ✅ 是 | - | 流名称 | `'arp_stream'` |
| `FrameLen` | int or list | ✅ 是 | - | 报文长度 | `[60]` |
| `ArpType` | int | ❌ 否 | - | ARP类型（1=请求，2=应答） | `1` |
| `ArpDesMac` | str | ❌ 否 | - | ARP目的MAC | `'ff-ff-ff-ff-ff-ff'` |
| `ArpSrcMac` | str | ❌ 否 | - | ARP源MAC | `'00-01-02-03-04-05'` |
| `ArpDesIP` | str | ❌ 否 | - | ARP目的IP | `'10.0.0.10'` |
| `ArpSrcIP` | str | ❌ 否 | - | ARP源IP | `'20.0.0.20'` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/06_CreateARPStream.ke.md
traffic = gl.TestMaster1.PORT1.CreateTraffic(TrafficName='arp_stream')
traffic.CreateARPStream(
    StreamName='arp_stream',
    ArpType=1,              # 1 代表 ARP 请求
    ArpDesMac='ff-ff-ff-ff-ff-ff',
    ArpSrcMac='00-01-02-03-04-05',
    ArpDesIP='10.0.0.10',
    ArpSrcIP='20.0.0.20',
    FrameLen=[60]
)
```

---

### 1.7 Run - 启动流量

**方法签名**: `Run(**args) -> bool`

**功能**: 启动端口流量发送

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 |
|--------|------|---------|--------|------|
| `StreamList` | list | ❌ 否 | - | 流名称列表 |
| `ApplyFlag` | bool | ❌ 否 | True | 是否应用配置 |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/06_Run.ke.md
# 方法1: 直接启动
gl.TestMaster1.PORT1.Run()

# 方法2: 启动指定流
gl.TestMaster1.PORT1.Run(StreamList=['stream1', 'stream2'])
```

---

### 1.8 Stop - 停止流量

**方法签名**: `Stop(**args) -> bool`

**功能**: 停止端口流量发送

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 |
|--------|------|---------|--------|------|
| `StreamList` | list | ❌ 否 | - | 流名称列表 |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/05_Stop.ke.md
# 方法1: 停止所有流
gl.TestMaster1.PORT1.Stop()

# 方法2: 停止指定流
gl.TestMaster1.PORT1.Stop(StreamList=['stream1'])
```

---

### 1.9 CheckPortStats - 检查端口统计

**方法签名**: `CheckPortStats(desc: str, **kwargs) -> bool`

**功能**: 检查端口统计信息并记录日志

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 |
|--------|------|---------|--------|------|
| `desc` | str | ✅ 是 | - | 描述信息 |
| `rcv_rate` | int | ❌ 否 | - | 期望接收速率 |
| `rx_rate` | int | ❌ 否 | - | 期望接收速率（别名） |
| `errors` | int | ❌ 否 | - | 允许的错误数 |

**返回值**: `bool` - **注意：返回bool，不是stats对象**

**⚠️ 重要说明**:
- `CheckPortStats()` 返回 `bool` 值（成功True，失败False）
- 统计信息会记录到日志中，但**不通过返回值返回**
- 无法通过 `stats.TxSigFrames` 这样的方式获取统计值

**示例**:
```python
# 来源: L23_流量接口/00_CheckPortStats.ke.md
# ❌ 错误用法
stats = gl.TestMaster1.PORT1.CheckPortStats(desc="验证流量")
tx_frames = stats.TxSigFrames  # 这会报错，因为返回的是bool，不是stats对象

# ✅ 正确用法
success = gl.TestMaster1.PORT1.CheckPortStats(desc="验证流量", rcv_rate=1000)
if success:
    print("验证成功")
else:
    print("验证失败")
```

---

### 1.10 DeleteStream - 删除指定流

**方法签名**: `DeleteStream(**args) -> bool`

**功能**: 删除指定的流量

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 |
|--------|------|---------|--------|------|
| `minIndex` | int | ❌ 否 | - | 流的序号（>=1）或流名称 |
| `maxIndex` | int | ❌ 否 | - | 流的序号范围 |
| `streamNameList` | list | ❌ 否 | - | 流名称列表 |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/16_DeleteStream.ke.md
# 方法1: 通过序号删除
gl.TestMaster1.PORT1.DeleteStream(minIndex=1)

# 方法2: 通过名称删除
gl.TestMaster1.PORT1.DeleteStream(streamNameList=['stream1', 'stream2'])
```

---

### 1.11 DeleteAllStream - 删除所有流

**方法签名**: `DeleteAllStream() -> bool`

**功能**: 删除端口上的所有流量

**参数**: 无

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/15_DeleteAllStream.ke.md
gl.TestMaster1.PORT1.DeleteAllStream()
```

---

### 1.12 SetArpPkt - 创建ARP报文

**方法签名**: `SetArpPkt(**args) -> bool`

**功能**: 创建并配置ARP或RARP报文

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `PacketLen` | int | ❌ 否 | - | 报文长度（不含CRC） | `60` |
| `ArpType` | int | ❌ 否 | - | ARP/RARP类型（1=ARP请求，2=ARP应答） | `1` |
| `DesMac` | str | ❌ 否 | - | 以太帧目的MAC | `'ff-ff-ff-ff-ff-ff'` |
| `SrcMac` | str | ❌ 否 | - | 以太帧源MAC | `'00-01-02-03-04-05'` |
| `ArpDesIP` | str | ❌ 否 | - | ARP目的IP | `'10.0.0.10'` |
| `ArpSrcIP` | str | ❌ 否 | - | ARP源IP | `'20.0.0.20'` |
| `ArpSrcMac` | str | ❌ 否 | - | ARP源MAC（可选，默认同SrcMac） | `'00-01-02-03-04-05'` |
| `ArpDesMac` | str | ❌ 否 | - | ARP目的MAC（可选） | `'0-0-0'` |
| `EncapType` | str | ❌ 否 | 'EET_II' | 封装类型 | `'EET_II'` |
| `VlanID` | int | ❌ 否 | 0 | VLAN值 | `0` |
| `Priority` | int | ❌ 否 | 0 | 优先级 | `0` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/30_SetArpPkt.ke.md
args_dict = {
    'PacketLen': 60,
    'ArpType': 1,              # 1 代表 ARP 请求
    'DesMac': "FF-FF-FF-FF-FF-FF",
    'SrcMac': "00-11-22-33-44-55",
    'ArpDesIP': "10.0.0.10",
    'ArpSrcIP': "20.0.0.20",
    'ArpSrcMac': "00-11-22-33-44-55",
    'ArpDesMac': "0-0-0",       # 请求报文中目标 MAC 填 0
    'EncapType': "EET_II",
    'VlanID': 0,
    "Priority": 0
}

gl.TestMaster1.PORT1.SetArpPkt(**args_dict)
```

---

### 1.13 SetPortAddress - 配置端口地址

**方法签名**: `SetPortAddress(**args) -> bool`

**功能**: 配置端口的MAC地址、IP地址、子网掩码及网关

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `MacAddress` | str | ✅ 是 | - | 端口MAC地址 | `'0000-0000-0001'` |
| `IpAddress` | str | ✅ 是 | - | 端口IP地址 | `'1.1.1.1'` |
| `NetMask` | str | ❌ 否 | - | 子网掩码或前缀长度 | `'255.255.0.0'` |
| `GateWay` | str | ❌ 否 | - | 网关地址 | `'1.1.1.2'` |
| `ReplyAllArp` | int | ❌ 否 | 0 | 是否响应所有ARP请求 | `0` 或 `1` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/38_SetPortAddress.ke.md
# 基础配置
ret = gl.TestMaster1.PORT1.SetPortAddress(
    MacAddress="0000-0000-0001",
    IpAddress="1.1.1.1",
    NetMask="255.255.0.0",
    GateWay="1.1.1.2"
)

# 开启响应所有 ARP 请求的模式
ret_arp = gl.TestMaster1.PORT1.SetPortAddress(
    MacAddress="0000-0000-0002",
    IpAddress="192.168.1.10",
    NetMask="255.255.255.0",
    GateWay="192.168.1.1",
    ReplyAllArp=1
)
```

---

### 1.14 SetDHCPConfig - 设置DHCP配置

**方法签名**: `SetDHCPConfig(FrameRate=100) -> bool`

**功能**: 设置端口的DHCP Client Discover或Release报文的发送速率

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 |
|--------|------|---------|--------|------|
| `FrameRate` | int | ❌ 否 | 100 | Discover或Release报文发送速率（个/秒） |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/33_SetDHCPConfig.ke.md
# 设置DHCP报文发送速率为 5个/秒
gl.TestMaster1.PORT1.SetDHCPConfig(FrameRate=5)
```

---

### 1.15 SetIGMPv2Group - 设置IGMPv2组信息

**方法签名**: `SetIGMPv2Group(**args) -> bool`

**功能**: 设置端口的IGMPv2组信息并配置相关流量属性

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 | 示例值 |
|--------|------|---------|--------|------|--------|
| `SrcMac` | str | ❌ 否 | - | 源MAC地址 | `'00:01:00:01:00:01'` |
| `SrcIP` | str | ❌ 否 | - | 源IP地址 | `'192.168.1.10'` |
| `Group` | str | ❌ 否 | - | 组地址 | `'225.0.0.1'` |
| `VlanID` | str | ❌ 否 | - | VLAN Tag头ID | `'100'` |
| `Priority` | str | ❌ 否 | - | VLAN Tag头优先级 | `'0'` |
| `Mode` | str | ❌ 否 | - | 组设置模式（JOIN/LEAVE） | `'JOIN'` |
| `Count` | int | ❌ 否 | - | 组地址数目 | `100` |
| `Step` | int | ❌ 否 | - | 组地址递增步长 | `2` |
| `Send_Stream_Mode` | int | ❌ 否 | - | 发流模式（0=持续，1=突发） | `0` |
| `FrameRate` | int | ❌ 否 | 0 | 报文发送速率（pps），0表示端口10% | `1000` |
| `Name` | str | ❌ 否 | - | 流的名称 | `'stream1'` |
| `is_stop` | bool | ❌ 否 | - | 是否停止和删除端口下其他流量 | `True` |

**返回值**: `bool`

**示例**:
```python
# 来源: L23_流量接口/36_SetIGMPv2Group.ke.md
# 配置端口加入组播组 225.0.0.1，携带 VLAN ID 100
gl.TestMaster1.PORT1.SetIGMPv2Group(
    Group='225.0.0.1',
    VlanID='100',
    Mode='JOIN'
)

# 批量配置：创建100个组播组，步长为2
gl.TestMaster1.PORT1.SetIGMPv2Group(
    Group='225.0.0.1',
    VlanID='100',
    Mode='JOIN',
    Count=100,
    Step=2
)
```

---

## 二、HLAPI协议接口

### 2.1 OSPFv3 - OSPFv3协议路由器

**模块**: `testmaster.hlapi.ospfv3`

#### 2.1.1 CreateRouter - 创建OSPFv3 Router

**方法签名**: `CreateRouter(cstm, RouterName, port, RouterId)`

**功能**: 创建OSPFv3路由器

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `RouterName` | str | ✅ 是 | Router名称 | `'ospfv3_r1'` |
| `RouterId` | str | ✅ 是 | Router ID | `'1.1.1.1'` |

**返回值**: OSPFv3 Router对象

**示例**:
```python
# 来源: HLAPI_协议接口/13_OSPFv3.ke.md
ospfv3_router = gl.TestMaster1.OSPFv3Router.CreateRouter(
    RouterName='ospfv3_r1',
    RouterId='1.1.1.1'
)
```

#### 2.1.2 Ospfv3SetSession - 配置OSPFv3会话

**方法签名**: `Ospfv3SetSession(**args) -> bool`

**功能**: 配置OSPFv3路由器属性

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `ipaddr` | str | ✅ 是 | ⚠️ 注意：全部小写 | `'2001:db8:1::1'` |
| `SutIpAddress` | str | ✅ 是 | ⚠️ 注意：混合大小写 | `'2001:db8:1::2'` |
| `NetworkType` | str | ❌ 否 | 网络类型 | `'broadcast'` |
| `AreaId` | int | ❌ 否 | 区域ID | `0` |

**返回值**: `bool`

**示例**:
```python
# 来源: HLAPI_协议接口/13_OSPFv3.ke.md
ospfv3_router.Ospfv3SetSession(
    ipaddr='2001:db8:1::1',      # ⚠️ 注意：全部小写
    SutIpAddress='2001:db8:1::2', # ⚠️ 注意：混合大小写
    NetworkType='broadcast'
)
```

**⚠️ 重要提示**: OSPFv3的IP地址参数名大小写敏感
- `ipaddr`：**全部小写**（不是IpAddr）
- `SutIpAddress`：**混合大小写**（不是sutipaddr或SutIpAddr）

#### 2.1.3 Ospfv3Enable - 启动OSPFv3

**方法签名**: `Ospfv3Enable(**args) -> bool`

**功能**: 启动OSPFv3 Router

**参数列表**:

| 参数名 | 类型 | 是否必填 | 默认值 | 说明 |
|--------|------|---------|--------|------|
| `ApplyFlag` | bool | ❌ 否 | True | 是否应用配置 |

**返回值**: `bool`

**示例**:
```python
# 来源: HLAPI_协议接口/13_OSPFv3.ke.md
ospfv3_router.Ospfv3Enable()
```

---

### 2.2 BGP - BGP协议路由器

**模块**: `testmaster.hlapi.bgp`

#### 2.2.1 CreateRouter - 创建BGP Router

**方法签名**: `CreateRouter(cstm, RouterName, port, RouterId, deviceBlockType, **args)`

**功能**: 创建BGP路由器

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `RouterName` | str | ✅ 是 | Router名称 | `'bgp_r1'` |
| `ASNum` | int | ✅ 是 | AS号 | `65000` |
| `RouterType` | str | ❌ 否 | Router类型 | `'BgpIp4Router'` 或 `'BgpIp6Router'` |

**返回值**: BGP Router对象

**示例**:
```python
# 来源: HLAPI_协议接口/03_BGP.ke.md
bgp_router = gl.TestMaster1.BGP.CreateRouter(
    RouterName='bgp_r1',
    ASNum=65000,
    RouterType='BgpIp4Router'  # 或 BgpIp6Router
)
```

#### 2.2.2 BgpV4SetSession - 配置BGP会话

**方法签名**: `BgpV4SetSession(**args) -> bool`

**功能**: 配置BGP会话参数

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `SutAs` | int | ✅ 是 | 对端AS号 | `65001` |
| `TesterAs` | int | ✅ 是 | 本端AS号 | `65002` |
| `SutIp` | str | ✅ 是 | 对端IP地址 | `'192.168.1.1'` |
| `TesterIp` | str | ✅ 是 | 本端IP地址 | `'192.168.1.2'` |
| `Active` | bool | ❌ 否 | 是否主动连接 | `True` |

**返回值**: `bool`

**示例**:
```python
# 来源: HLAPI_协议接口/03_BGP.ke.md
bgp_router.BgpV4SetSession(
    SutAs=65001,
    TesterAs=65002,
    SutIp='192.168.1.1',
    TesterIp='192.168.1.2',
    Active=True
)
```

---

### 2.3 OSPF (OSPFv2) - OSPFv2协议路由器

**模块**: `testmaster.hlapi.ospf`

#### 2.3.1 Ospfv2SetSession - 配置OSPFv2会话

**方法签名**: `Ospfv2SetSession(**args) -> bool`

**功能**: 配置OSPFv2路由器属性

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `IpAddr` | str | ✅ 是 | ⚠️ 注意：大写I，大写A | `'192.168.1.2'` |
| `sutipaddress` | str | ✅ 是 | ⚠️ 注意：全部小写 | `'192.168.1.1'` |
| `Area` | str | ✅ 是 | 区域ID | `'0.0.0.0'` |
| `NetworkType` | str | ❌ 否 | 网络类型 | `'broadcast'` |
| `RouterID` | str | ❌ 否 | Router ID | `'1.1.1.1'` |

**返回值**: `bool`

**示例**:
```python
# 来源: HLAPI_协议接口/12_OSPF.ke.md
ospfv2Router.Ospfv2SetSession(
    IpAddr='192.168.1.2',      # ⚠️ 注意：大写I，大写A
    sutipaddress='192.168.1.1', # ⚠️ 注意：全部小写
    PrefixLen=24,
    Area='0.0.0.0',
    NetworkType='broadcast'
)
```

**⚠️ 重要提示**: OSPFv2的IP地址参数名大小写**极度敏感**
- `IpAddr`：**大写I，大写A**（不是ipaddr）
- `sutipaddress`：**全部小写**（不是SutIpAddress）

---

### 2.4 IGMP - IGMP协议主机

**模块**: `testmaster.hlapi.igmp`

#### 2.4.1 SetSession - 配置IGMP Host

**方法签名**: `SetSession(**args) -> bool`

**功能**: 配置IGMP Host的属性

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `ProtocolType` | str | ❌ 否 | 协议类型（igmpv1/igmpv2/igmpv3） | `'igmpv2'` |
| `SrcMac` | str | ❌ 否 | 源MAC地址 | `'00:01:00:01:00:01'` |
| `Ipv4Addr` | str | ❌ 否 | Host起始IPv4地址 | `'192.168.1.1'` |
| `Ipv4AddrGateway` | str | ❌ 否 | 网关IPv4地址 | `'192.168.1.1'` |
| `VlanId1` | int | ❌ 否 | 一层VLAN ID | `100` |
| `Count` | int | ❌ 否 | Host IP、MAC地址个数 | `1` |

**返回值**: `bool`

**示例**:
```python
# 来源: HLAPI_协议接口/08_IGMP.ke.md
igmphost1.SetSession(
    ProtocolType='igmpv2',
    SrcMac='00:01:00:01:00:01',
    Ipv4Addr='192.168.1.10',
    Ipv4AddrGateway='192.168.1.1',
    VlanId1=100,
    Count=1
)
```

---

### 2.5 DHCP - DHCPv4客户端

**模块**: `testmaster.hlapi.dhcp.dhcpv4client`

#### 2.5.1 SetSession - 配置DHCP Host

**方法签名**: `SetSession(**args) -> bool`

**功能**: 配置DHCP Host属性

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `Count` | int | ❌ 否 | 模拟的主机数量 | `1` |
| `PoolName` | str | ✅ 是 | 流量池名称 | `'GServer'` |
| `LocalMac` | str | ❌ 否 | 本地MAC地址 | `'00:01:00:01:00:01'` |
| `VlanId1` | int | ❌ 否 | 一层VLAN ID | `100` |

**返回值**: `bool`

**示例**:
```python
# 来源: HLAPI_协议接口/05_DHCP.ke.md
dhcphost1.SetSession(
    Count=1,
    PoolName='GServer',
    LocalMac='00:01:00:01:00:01',
    VlanId1=100
)
```

---

### 2.6 PPPOE - PPPoE客户端

**模块**: `testmaster.hlapi.pppoe.pppoeclient_session`

#### 2.6.1 SetSession - 配置PPPoE客户端

**方法签名**: `SetSession(**args) -> bool`

**功能**: 配置PPPoE客户端会话参数

**参数列表**:

| 参数名 | 类型 | 是否必填 | 说明 | 示例值 |
|--------|------|---------|------|--------|
| `Count` | int | ❌ 否 | 模拟的主机数量 | `100` |
| `PoolName` | str | ✅ 是 | 流量池名称 | `'pool1'` |
| `LocalMac` | str | ❌ 否 | 本地MAC地址 | `'00:01:00:01:00:01'` |
| `AuthenticationRole` | str | ❌ 否 | 认证类型 | `'chapresponder'` |
| `VlanId1` | int | ❌ 否 | 一层VLAN ID | `100` |

**返回值**: `bool`

**示例**:
```python
# 来源: HLAPI_协议接口/14_PPPOE.ke.md
pppoeClient1.SetSession(
    Count=100,
    PoolName='pool1',
    LocalMac='00:01:00:01:00:01',
    AuthenticationRole='chapresponder',
    VlanId1=100
)
```

---

## 三、常见参数错误案例

### 3.1 错误案例1: FrameLen使用整数

**错误代码**:
```python
gl.TestMaster1.PORT1.CreateStream(
    StreamName='test',
    FrameLen=128  # ❌ 错误：整数
)
```

**正确代码**:
```python
gl.TestMaster1.PORT1.CreateStream(
    StreamName='test',
    FrameLen=[128]  # ✅ 正确：列表
)
```

### 3.2 错误案例2: 使用YAML参数名

**错误代码**:
```python
gl.TestMaster1.PORT1.CreateStream(
    StreamName='test',
    dst_ipv6='2001:db8::1'  # ❌ 错误：YAML参数名
)
```

**正确代码**:
```python
gl.TestMaster1.PORT1.CreateStream(
    StreamName='test',
    DesIP='2001:db8::1'  # ✅ 正确：Python参数名
)
```

### 3.3 错误案例3: 使用虚构的Ipv6DstAddress

**错误代码**:
```python
gl.TestMaster1.PORT1.CreateIPv6Stream(
    StreamName='test',
    Ipv6DstAddress='2001:db8::1'  # ❌ 错误：虚构的参数名
)
```

**正确代码**:
```python
gl.TestMaster1.PORT1.CreateIPv6Stream(
    StreamName='test',
    DesIP='2001:db8::1'  # ✅ 正确：IPv4和IPv6都用DesIP
)
```

### 3.4 错误案例4: OSPFv3参数名大小写错误

**错误代码**:
```python
ospfv3_router.Ospfv3SetSession(
    IpAddr='2001:db8:1::1',      # ❌ 错误：应该是ipaddr（小写）
    SutIpAddr='2001:db8:1::2'    # ❌ 错误：应该是SutIpAddress（混合大小写）
)
```

**正确代码**:
```python
ospfv3_router.Ospfv3SetSession(
    ipaddr='2001:db8:1::1',          # ✅ 正确：全部小写
    SutIpAddress='2001:db8:1::2'     # ✅ 正确：混合大小写
)
```

### 3.5 错误案例5: OSPFv2参数名大小写错误

**错误代码**:
```python
ospfv2Router.Ospfv2SetSession(
    ipaddr='192.168.1.2',        # ❌ 错误：应该是IpAddr（大写）
    SutIpAddress='192.168.1.1'    # ❌ 错误：应该是sutipaddress（小写）
)
```

**正确代码**:
```python
ospfv2Router.Ospfv2SetSession(
    IpAddr='192.168.1.2',         # ✅ 正确：大写I，大写A
    sutipaddress='192.168.1.1'    # ✅ 正确：全部小写
)
```

---

## 四、快速查找索引

### 按功能查找

| 功能 | API名称 | 文档位置 |
|------|---------|---------|
| 创建IPv4流 | `CreateStream` | L23_流量接口/03_CreateStream.ke.md |
| 创建IPv6流 | `CreateIPv6Stream` | L23_流量接口/10_CreateIPv6Stream.ke.md |
| 创建TCP流 | `CreateTCPStream` | L23_流量接口/07_CreateTCPStream.ke.md |
| 创建UDP流 | `CreateUDPStream` | L23_流量接口/08_CreateUDPStream.ke.md |
| 创建ICMP流 | `CreateICMPStream` | L23_流量接口/05_CreateICMPStream.ke.md |
| 创建ARP流 | `CreateARPStream` | L23_流量接口/06_CreateARPStream.ke.md |
| 启动流量 | `Run` | L23_流量接口/06_Run.ke.md |
| 停止流量 | `Stop` | L23_流量接口/05_Stop.ke.md |
| 删除流 | `DeleteStream` | L23_流量接口/16_DeleteStream.ke.md |
| 删除所有流 | `DeleteAllStream` | L23_流量接口/15_DeleteAllStream.ke.md |
| 配置端口地址 | `SetPortAddress` | L23_流量接口/38_SetPortAddress.ke.md |
| 配置ARP报文 | `SetArpPkt` | L23_流量接口/30_SetArpPkt.ke.md |
| 配置DHCP | `SetDHCPConfig` | L23_流量接口/33_SetDHCPConfig.ke.md |
| 配置IGMPv2 | `SetIGMPv2Group` | L23_流量接口/36_SetIGMPv2Group.ke.md |

### 按协议查找

| 协议 | API名称 | 文档位置 |
|------|---------|---------|
| OSPFv3 | `OSPFv3Router.CreateRouter` | HLAPI_协议接口/13_OSPFv3.ke.md |
| OSPFv2 | `OSPFRouter.Ospfv2SetSession` | HLAPI_协议接口/12_OSPF.ke.md |
| BGP | `BGP.CreateRouter` | HLAPI_协议接口/03_BGP.ke.md |
| IGMP | `igmphost.SetSession` | HLAPI_协议接口/08_IGMP.ke.md |
| DHCPv4 | `dhcpv4client.SetSession` | HLAPI_协议接口/05_DHCP.ke.md |
| PPPOE | `pppoeclient_session.SetSession` | HLAPI_协议接口/14_PPPOE.ke.md |

---

## 五、参数命名规律总结

### 5.1 MAC地址参数

- 通用MAC: `DesMac`, `SrcMac`
- ARP专用: `ArpDesMac`, `ArpSrcMac`

### 5.2 IP地址参数（重要）

- **IPv4和IPv6通用**: `DesIP`, `SrcIP`
- **不是**: `IpDstAddress`, `IpSrcAddress`, `Ipv6DstAddress`, `Ipv6SrcAddress`

### 5.3 协议特定参数（大小写敏感）

| 协议 | 参数名 | 大小写规则 |
|------|--------|----------|
| OSPFv3 | `ipaddr` | **全部小写** |
| OSPFv3 | `SutIpAddress` | **混合大小写** |
| OSPFv2 | `IpAddr` | **大写I，大写A** |
| OSPFv2 | `sutipaddress` | **全部小写** |
| BGP | `ASNum` | **AS大写** |

---

**文档维护**: 测试自动化团队
**更新频率**: 每季度更新一次，或新增API时及时更新
**版本**: v1.0 (2026-04-22)
**数据来源**: `/home/h16540/project/h16540/测试仪操作/` 和 `/home/h16540/project/h16540/测试仪源文档/`
