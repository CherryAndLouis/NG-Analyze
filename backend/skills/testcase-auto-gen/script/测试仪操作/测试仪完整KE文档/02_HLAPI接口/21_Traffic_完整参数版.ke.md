---
tags: [test-automation, testmaster, hlapi, traffic]
keywords: [Traffic, STMTraffic, Profile, Stream, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.traffic
category: HLAPI接口
source: 测试仪源文档
---

# Traffic (STMTraffic) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.traffic.STMTraffic`
**基类**: `object`
**描述**: 流量管理类,用于创建和管理流量发送引擎(Profile)和数据流(Stream),控制流量的创建、配置和销毁

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | CreateProfile | 创建流量发送引擎的特性参数(Profile) |
| 2 | ConfigProfile | 配置流量发送引擎的特性参数 |
| 3 | CreateStream | 在指定端口创建数据流(bound流或raw流) |
| 4 | DestroyProfile | 删除流量发送引擎的特性参数 |
| 5 | DestroyStream | 销毁已创建的Stream |
| 6 | ConfigStream | 配置流对象及设置PDU属性信息 |

---

## 方法详细说明

### 1. CreateProfile

**方法功能**: 创建流量发送引擎的特性参数(Profile)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Name | str | ✅ | Profile的名字 | - |
| Type | str | ⚪ | 发送类型 | Constant |
| TrafficLoad | int/float | ⚪ | 流量负荷(结合单位设置该值) | 10 |
| TrafficLoadUnit | str | ⚪ | 流量单位 | percent |
| BurstSize | int | ⚪ | Burst中连续发送的报文数量 | 1 |
| FrameNum | int | ⚪ | 一次发送报文的数量(BurstSize的整数倍) | 100 |
| Blocking | bool | ⚪ | 堵塞模式 | False |

**Type枚举值**:
- Constant: 恒定速率发送
- Burst: 突发发送模式

**TrafficLoadUnit枚举值**:
- fps: 每秒帧数(Frames Per Second)
- kbps: 千比特每秒
- mbps: 兆比特每秒
- percent: 线路百分比

**出口参数**: 成功返回创建的profile对象,失败返回False

**Python示例**:
```python
# 创建基本Profile - 50%线路速率
Traffic1.CreateProfile(
    Name="profile1",
    TrafficLoad=50,
    TrafficLoadUnit="percent",
    FrameNum=1000,
    BurstSize=10
)

# 创建恒定速率Profile - 1000 fps
Traffic1.CreateProfile(
    Name="profile2",
    Type="Constant",
    TrafficLoad=1000,
    TrafficLoadUnit="fps",
    FrameNum=10000
)

# 创建突发模式Profile
Traffic1.CreateProfile(
    Name="profile3",
    Type="Burst",
    TrafficLoad=100,
    TrafficLoadUnit="mbps",
    FrameNum=500,
    BurstSize=50,
    Blocking=True
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-22

---

### 2. ConfigProfile

**方法功能**: 配置流量发送引擎的特性参数(Profile)

**入口参数**: 与CreateProfile相同

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Name | str | ✅ | Profile的名字 | - |
| Type | str | ⚪ | 发送类型 | Constant |
| TrafficLoad | int/float | ⚪ | 流量负荷 | 10 |
| TrafficLoadUnit | str | ⚪ | 流量单位 | percent |
| BurstSize | int | ⚪ | Burst中连续发送的报文数量 | 1 |
| FrameNum | int | ⚪ | 一次发送报文的数量 | 100 |
| Blocking | bool | ⚪ | 堵塞模式 | False |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 修改Profile的速率
Traffic1.ConfigProfile(
    Name="profile1",
    TrafficLoad=80,
    TrafficLoadUnit="percent"
)

# 修改Profile的发送模式
Traffic1.ConfigProfile(
    Name="profile1",
    Type="Burst",
    BurstSize=20
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-22

---

### 3. CreateStream

**方法功能**: 在指定端口创建数据流(bound流或普通的raw流均可使用本接口)

**入口参数**(核心参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| StreamName | str | ✅ | 数据流名称 | - |
| FrameLen | int | ⚪ | 数据帧长度(字节) | 128 |
| StreamOnlyGeneration | bool | ⚪ | 是否使能stream only generation | - |
| StreamType | str | ⚪ | 流量模板类型 | Normal |
| insertsignature | bool | ⚪ | 插入signature field | true |
| StreamLoad | int | ⚪ | 数据流发送速率 | 100 |
| StreamLoadUnit | str | ⚪ | 数据流发送速率单位 | fps |
| ProfileName | str | ⚪ | Profile的名字 | - |
| FillType | str | ⚪ | Payload填充方式 | constant |
| ConstantFillPattern | int | ⚪ | 填充值(FillType为Constant时) | 0 |
| L2 | str | ⚪ | 二层封装 | Ethernet |
| L3 | str | ⚪ | 三层封装 | NONE |
| L4 | str | ⚪ | 四层封装 | NONE |

**StreamType枚举值**:
- Normal: 普通流
- VPN: VPN流
- PPPoX: PPPoX流
- DHCP: DHCP流
- DHCPPD: DHCP PD流
- PPPoX-IPv4: PPPoX双栈时的IPv4流

**FillType枚举值**:
- constant: 恒定填充
- increment: 递增填充
- decrement: 递减填充
- PRBS: 伪随机序列

**L2枚举值**:
- Ethernet: 以太网
- Ethernet_Vlan: 带VLAN的以太网
- Ethernet_MPLS: 带MPLS的以太网
- Ethernet_Vlan_MPLS: 带VLAN和MPLS的以太网

**L3枚举值**:
- IPv4: IPv4协议
- IPv6: IPv6协议
- ARP: ARP协议
- NONE: 无三层协议

**L4枚举值**:
- ICMP: ICMP协议
- TCP: TCP协议
- UDP: UDP协议
- IGMP: IGMP协议
- RIP: RIP协议
- DHCP: DHCP协议
- OSPFV2/V3: OSPF协议
- NONE: 无四层协议
- IPv6ExtHdrSegmentRouting: IPv6 Segment Routing扩展头

**入口参数**(以太网头参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| EthDst | str | ⚪ | 目的MAC | 00:00:00:02:00:00 |
| EthSrc | str | ⚪ | 源MAC | 00:00:00:01:00:00 |
| EthSrcMode | str | ⚪ | 源MAC变化方式 | fixed |
| EthSrcStep | str | ⚪ | 源MAC变化步长 | 1 |
| EthSrcOffset | int | ⚪ | 源MAC开始变化的位置 | 0 |
| EthSrcCount | int | ⚪ | 源MAC地址变化数量 | 1 |
| EthDstMode | str | ⚪ | 目的MAC变化方式 | fixed |
| EthDstStep | str | ⚪ | 目的MAC变化步长 | 1 |
| EthDstOffset | int | ⚪ | 目的MAC开始变化的位置 | 0 |
| EthDstCount | int | ⚪ | 目的MAC地址变化数量 | 1 |
| EthType | str | ⚪ | 以太网类型(16进制) | auto |
| EthSrcList | list | ⚪ | 源MAC列表(list模式) | [] |
| EthDstList | list | ⚪ | 目的MAC列表(list模式) | [] |
| EthTypeList | list | ⚪ | EthType列表(list模式) | [] |

**入口参数**(VLAN参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| VlanId | int | ⚪ | VLAN值 | 0 |
| VlanUserPriority | int | ⚪ | 用户优先级 | 0 |
| VlanCfi | int | ⚪ | Cfi值 | 0 |
| VlanIdMode | str | ⚪ | VLAN值变化方式 | fixed |
| VlanIdCount | int | ⚪ | VLAN变化数量 | 1 |
| VlanIdStep | int | ⚪ | VLAN变化步长 | 1 |
| VlanIdList | list | ⚪ | VLAN列表(list模式) | [] |
| VlanId2 | int | ⚪ | 第二层VLAN值 | 0 |
| VlanUserPriority2 | int | ⚪ | 第二层VLAN用户优先级 | 0 |
| VlanCfi2 | int | ⚪ | 第二层VLAN Cfi值 | 0 |
| VlanIdMode2 | str | ⚪ | 第二层VLAN值变化方式 | fixed |
| VlanIdCount2 | int | ⚪ | 第二层VLAN变化数量 | 1 |
| VlanIdStep2 | int | ⚪ | 第二层VLAN变化步长 | 1 |
| VlanId2List | list | ⚪ | 第二层VLAN列表(list模式) | [] |

**入口参数**(IPv4参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| IpPrecedence | str | ⚪ | TOS优先转发 | routine |
| IpDelay | str | ⚪ | TOS最小延时 | normalDelay |
| IpThroughput | str | ⚪ | TOS最大吞吐量 | normalThruput |
| IpReliability | str | ⚪ | TOS最佳可靠性 | normalReliability |
| IpCost | str | ⚪ | TOS开销 | normalCost |
| IpIdentifier | int | ⚪ | 流ID | auto |
| IpIdentifierMode | str | ⚪ | 流ID递变模式 | - |
| IpIdentifierCount | int | ⚪ | 流ID递变数量 | - |
| IpIdentifierStep | int | ⚪ | 流ID递变步长 | - |
| IpIdentifierOffset | int | ⚪ | 流ID偏移值 | - |
| IpReserved | int | ⚪ | 保留位 | 0 |
| IpFragment | bool | ⚪ | 是否分片 | True |
| IpLastFragment | bool | ⚪ | 是否最后一片 | True |
| IpTtl | int | ⚪ | TTL | 64 |
| IpProtocolType | str | ⚪ | 协议类型(tcp/udp/icmp) | - |
| IpSrcAddr | str | ⚪ | 源IP | 1.1.1.1 |
| IpSrcAddrMode | str | ⚪ | 源IP变化类型 | fixed |
| IpSrcAddrCount | int | ⚪ | 源IP变化数量 | 1 |
| IpSrcAddrStep | str | ⚪ | 源IP地址变化步长 | 0.0.0.1 |
| ipSrcAddrOffset | int | ⚪ | 源IP偏移 | 0 |
| IpSrcAddrList | list | ⚪ | 源IP列表(list模式) | [] |
| IpDstAddr | str | ⚪ | 目的IP | 2.2.2.2 |
| IpDstAddrMode | str | ⚪ | 目的IP变化类型 | fixed |
| IpDstAddrCount | int | ⚪ | 目的IP变化数量 | 1 |
| IpDstAddrStep | str | ⚪ | 目的IP地址变化步长 | 0.0.0.1 |
| IpDstAddrOffset | int | ⚪ | 目的IP偏移 | 0 |
| IpDstAddrList | list | ⚪ | 目的IP列表(list模式) | [] |
| Ipv4Gateway | str | ⚪ | IPv4网关 | 192.85.1.1 |
| IpqosMode | str | ⚪ | QoS类型 | dscp |
| Ipqosvalue | int | ⚪ | QoS值(DSCP 0-63, TOS 0-255) | 0 |
| Ipv4ProtocolValueList | list | ⚪ | 协议类型列表(list模式) | [] |
| IpIdentifierList | list | ⚪ | 流ID列表(list模式) | [] |

**IpPrecedence枚举值**: priority | immediate | flash | flash_override | critical | internetwork_control | network_control | routine

**IpDelay枚举值**: normalDelay | lowDelay

**IpThroughput枚举值**: normalThruput | HighThruput

**IpReliability枚举值**: normalReliability | HighReliability

**IpCost枚举值**: normalCost | LowCost

**IpqosMode枚举值**: tos | dscp

**入口参数**(IPv6参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Ipv6TrafficClass | int | ⚪ | 流分类等级 | 0 |
| Ipv6FlowLabel | int | ⚪ | Flow标记值 | 0 |
| Ipv6PayLoadLen | int | ⚪ | IPv6负荷长度 | 20 |
| Ipv6NextHeAder | int | ⚪ | IPv6下一个头类型 | 59 |
| Ipv6HopLimit | int | ⚪ | Hop限制 | 64 |
| Ipv6SrcAddress | str | ⚪ | 源IPv6地址 | 2001::1 |
| Ipv6SrcAddressMode | str | ⚪ | 源IPv6地址变化类型 | fixed |
| Ipv6SrcAddressCount | int | ⚪ | 源IPv6地址变化数量 | 1 |
| Ipv6SrcAddressStep | str | ⚪ | 源IPv6地址变化步长 | ::1 |
| Ipv6SrcAddrOffset | int | ⚪ | 源IPv6地址偏移 | 0 |
| Ipv6SrcAddressList | list | ⚪ | 源IPv6地址列表(list模式) | [] |
| ipv6srcaddressmask | str | ⚪ | 源IPv6地址变化步长掩码 | ::FFFF:FFFF |
| Ipv6DstAddress | str | ⚪ | 目的IPv6地址 | 2002::1 |
| Ipv6DstAddressMode | str | ⚪ | 目的IPv6地址变化类型 | fixed |
| Ipv6DstAddressCount | int | ⚪ | 目的IPv6地址变化数量 | 1 |
| Ipv6DstAddressStep | str | ⚪ | 目的IPv6地址变化步长 | ::1 |
| Ipv6DstAddrOffSet | int | ⚪ | 目的IPv6地址偏移 | 0 |
| Ipv6DstAddressList | list | ⚪ | 目的IPv6地址列表(list模式) | [] |
| ipv6dstaddressmask | str | ⚪ | 目的IPv6地址变化步长掩码 | ::FFFF:FFFF |
| Ipv6Gateway | str | ⚪ | IPv6网关地址 | ::0 |

**入口参数**(TCP参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| TcpSrcPort | int | ⚪ | TCP源端口 | 0 |
| TcpSrcPortMode | str | ⚪ | TCP源端口变化类型 | fixed |
| TcpSrcPortCount | int | ⚪ | TCP源端口变化数量 | 1 |
| TcpSrcPortStep | int | ⚪ | TCP源端口变化步长 | 1 |
| TcpSrcPortList | list | ⚪ | TCP源端口列表(list模式) | [] |
| TcpDstPort | int | ⚪ | TCP目的端口 | 0 |
| TcpDstPortMode | str | ⚪ | TCP目的端口变化类型 | fixed |
| TcpDstPortCount | int | ⚪ | TCP目的端口变化数量 | 1 |
| TcpDstPortStep | int | ⚪ | TCP目的端口变化步长 | 1 |
| TcpDstPortList | list | ⚪ | TCP目的端口列表(list模式) | [] |
| TcpSequenceNumber | int | ⚪ | 次序号 | 0 |
| TcpAcknowledgementNumber | int | ⚪ | 回应号 | 0 |
| TcpWindow | int | ⚪ | 窗口大小 | 0 |
| TcpFlagURG | bool | ⚪ | 是否置位URG | False |
| TcpFlagACk | bool | ⚪ | 是否置位ACK | False |
| TcpFlagPSH | bool | ⚪ | 是否置位PSH | False |
| TcpFlagRST | bool | ⚪ | 是否重置TCP连接 | False |
| TcpFlagSYC | bool | ⚪ | 是否同步(SYN) | False |
| TcpFlagFIN | bool | ⚪ | 是否结束(FIN) | False |

**入口参数**(UDP参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| UdpSrcPort | int | ⚪ | UDP源端口 | 0 |
| UdpSrcPortMode | str | ⚪ | UDP源端口变化类型 | fixed |
| UdpSrcPortCount | int | ⚪ | UDP源端口变化数量 | 1 |
| UdpDstPort | int | ⚪ | UDP目的端口 | 0 |
| UdpDstPortMode | str | ⚪ | UDP目的端口变化类型 | fixed |
| UdpDstPortCount | int | ⚪ | UDP目的端口变化数量 | 1 |
| UdpDstPortStep | int | ⚪ | UDP目的端口变化步长 | 1 |
| UdpSrcPortList | list | ⚪ | UDP源端口列表(list模式) | [] |
| UdpDstPortList | list | ⚪ | UDP目的端口列表(list模式) | [] |

**入口参数**(ICMP参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| IcmpType | int | ⚪ | ICMP包类型 | 8 |
| IcmpCode | int | ⚪ | ICMP包代码 | 0 |
| IcmpId | int | ⚪ | ICMP包标识符 | 0 |
| IcmpIdMode | str | ⚪ | ICMP包标识符变化类型 | fixed |
| IcmpIdCount | int | ⚪ | ICMP包标识符变化数量 | 1 |
| IcmpIdStep | int | ⚪ | ICMP包标识符变化步长 | 1 |
| IcmpIdList | list | ⚪ | ICMP ID列表(list模式) | [] |
| IcmpSeq | int | ⚪ | ICMP包序列号 | 0 |
| IcmpSeqMode | str | ⚪ | ICMP包序列号变化类型 | fixed |
| IcmpSeqCount | int | ⚪ | ICMP包序列号变化数量 | 1 |
| IcmpSeqStep | int | ⚪ | ICMP包序列号变化步长 | 1 |
| IcmpSeqList | list | ⚪ | ICMP序列号列表(list模式) | [] |

**入口参数**(ARP参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ArpSrcHwAddr | str | ⚪ | ARP源硬件地址 | 00:00:00:00:00:00 |
| ArpSrcHwAddrMode | str | ⚪ | ARP源硬件地址变化类型 | fixed |
| ArpSrcHwAddrCount | int | ⚪ | ARP源硬件地址变化数量 | 1 |
| ArpSrcHwAddrStep | str | ⚪ | ARP源硬件地址变化步长 | 00:00:00:00:00:01 |
| ArpSrcHwAddrOffset | int | ⚪ | ARP源硬件地址偏移 | 0 |
| ArpSrcHwAddrList | list | ⚪ | ARP源硬件地址列表 | [] |
| ArpDstHwAddr | str | ⚪ | ARP目的硬件地址 | 00:00:00:00:00:00 |
| ArpDstHwAddrMode | str | ⚪ | ARP目的硬件地址变化类型 | fixed |
| ArpDstHwAddrCount | int | ⚪ | ARP目的硬件地址变化数量 | 1 |
| ArpDstHwAddrStep | str | ⚪ | ARP目的硬件地址变化步长 | 00:00:00:00:00:01 |
| ArpDstHwAddrOffset | int | ⚪ | ARP目的硬件地址偏移 | 0 |
| ArpDstHwAddrList | list | ⚪ | ARP目的硬件地址列表 | [] |
| ArpOperation | str | ⚪ | ARP报文类型 | 1 |
| ArpSrcProtocolAddr | str | ⚪ | ARP源协议地址 | 0.0.0.0 |
| ArpSrcProtocolAddrMode | str | ⚪ | ARP源协议地址变化类型 | fixed |
| ArpSrcProtocolAddrCount | int | ⚪ | ARP源协议地址变化数量 | 1 |
| ArpSrcProtocolAddrStep | str | ⚪ | ARP源协议地址变化步长 | 00:00:00:00:00:01 |
| ArpSrcProtocolAddrOffset | int | ⚪ | ARP源协议地址偏移 | 0 |
| ArpSrcProtocolAddrList | list | ⚪ | ARP源协议地址列表 | [] |
| ArpDstProtocolAddr | str | ⚪ | ARP目的协议地址 | 0.0.0.0 |
| ArpDstProtocolAddrMode | str | ⚪ | ARP目的协议地址变化类型 | fixed |
| ArpDstProtocolAddrCount | int | ⚪ | ARP目的协议地址变化数量 | 1 |
| ArpDstProtocolAddrStep | str | ⚪ | ARP目的协议地址变化步长 | 00:00:00:00:00:01 |
| ArpDstProtocolAddrOffset | int | ⚪ | ARP目的协议地址偏移 | 0 |
| ArpDstProtocolAddrList | list | ⚪ | ARP目的协议地址列表 | [] |

**ArpOperation枚举值**: arpRequest | arpReply

**入口参数**(MPLS参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| MplsLabel | int | ⚪ | MPLS标记值(10进制) | -1 |
| MplsExp | int | ⚪ | EXP值(0-7) | 0 |
| MplsTTL | int | ⚪ | TTL(10进制) | 64 |
| MplsBottomOfStack | str/int | ⚪ | MPLS标记栈位置 | 1 |

**MplsBottomOfStack枚举值**: 0 | 1 | AUTO

**入口参数**(IPv6 Segment Routing参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| IPv6ExtHdrSegmentRoutingnh | str | ⚪ | NH字段 | 59 |
| IPv6ExtHdrSegmentRoutinglen | int | ⚪ | len字段 | 0 |
| IPv6ExtHdrSegmentRoutingtype | str | ⚪ | type字段 | 4 |
| IPv6ExtHdrSegmentRoutingsegleft | int | ⚪ | segleft字段 | 0 |
| IPv6ExtHdrSegmentRoutinglastentry | int | ⚪ | lastentry字段 | 0 |
| IPv6ExtHdrSegmentRoutingunused1 | str | ⚪ | unused1字段 | 0 |
| IPv6ExtHdrSegmentRoutingprotected | str | ⚪ | protected字段 | 0 |
| IPv6ExtHdrSegmentRoutingoam | str | ⚪ | oam字段 | 0 |
| IPv6ExtHdrSegmentRoutingalert | str | ⚪ | alert字段 | 0 |
| IPv6ExtHdrSegmentRoutinghmac | str | ⚪ | hmac字段 | 0 |
| IPv6ExtHdrSegmentRoutingunused2 | str | ⚪ | unused2字段 | 0 |
| IPv6ExtHdrSegmentRoutingtag | str | ⚪ | tag字段 | 0 |
| IPv6ExtHdrSegmentRoutingaddresses | list | ⚪ | addresses字段 | ["::1"] |
| IPv6ExtHdrSegmentRoutingtlvobjects | list | ⚪ | tlvobjects字段 | [] |

**入口参数**(Bound Stream参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| SrcPoolName | str/list | ⚪ | 用作流量源地址的Pool名 | 1 |
| DstPoolName | str/list | ⚪ | 用作流量目的地址的Pool名 | 2 |
| L3BoundType | str | ⚪ | bound stream的L3 Type(双栈时) | - |

**SrcPoolName/DstPoolName说明**:
- 支持字符串: `SrcPoolName="BGPRouter2"`
- 支持列表: `SrcPoolName=["BGPRouter1", "BGPRouter2"]`

**L3BoundType枚举值**: IPv4 | IPv6 (当DstPoolName/SrcPoolName为IPv4v6双栈时使用)

**入口参数**(帧长参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| FrameLenMode | str | ⚪ | 帧长模式 | - |
| FrameLenImix | list | ⚪ | IMIX帧长配置 | - |

**FrameLenMode枚举值**: fixed | increment | decrement | random | auto | imix

**FrameLenImix示例**: `[64, "9%", 128, "20%", 512, "30%", 1500, "41%"]`

**入口参数**(正交变化参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| linkmodifier | list | ⚪ | 用于流量绑定正交变化 | - |

**linkmodifier示例**: `linkmodifier = ['IpSrcAddrMode', 'TcpSrcPortMode']`

**出口参数**: 成功返回创建的stream对象,失败返回False

**Python示例**:

```python
# 基本IPv4/TCP流
traffic2.CreateStream(
    StreamName="stream1",
    FrameLen=64,
    L2="Ethernet",
    L3="IPv4",
    L4="TCP",
    EthDst="00:00:00:00:00:02",
    EthSrc="00:00:00:00:00:01",
    IpSrcAddr="10.1.1.1",
    IpDstAddr="20.1.1.1",
    TcpSrcPort=2000,
    TcpDstPort=80
)

# Bound流 - 使用BGP Router作为源/目的
traffic2.CreateStream(
    StreamName="stream2",
    FrameLen=64,
    SrcPoolName="BGPRouter2",
    DstPoolName="block1",
    streamType="bgp",
    ProfileName="profile1"
)

# 多个Pool作为源/目的
traffic2.CreateStream(
    StreamName="stream3",
    SrcPoolName=["BGPRouter1", "BGPRouter2"],
    DstPoolName=["block1", "block2"]
)

# IPv6/UDP流 + VLAN
traffic2.CreateStream(
    StreamName="stream4",
    FrameLen=128,
    L2="Ethernet_Vlan",
    L3="IPv6",
    L4="UDP",
    VlanId=100,
    Ipv6SrcAddress="2000::1",
    Ipv6DstAddress="2001::1",
    UdpSrcPort=2000,
    UdpDstPort=3000
)

# QinQ VLAN流
traffic2.CreateStream(
    StreamName="stream5",
    L2="Ethernet_Vlan",
    VlanId=100,    # 内层VLAN
    VlanId2=200,   # 外层VLAN
    L3="IPv4"
)

# 带地址变化的流
traffic2.CreateStream(
    StreamName="stream6",
    IpSrcAddr="10.1.1.1",
    IpSrcAddrMode="increment",
    IpSrcAddrCount=1000,
    IpSrcAddrStep="0.0.0.1",
    IpDstAddr="20.1.1.1",
    TcpSrcPort=2000,
    TcpSrcPortMode="increment",
    TcpSrcPortCount=100,
    TcpSrcPortStep=1
)

# 使用list模式的流
traffic2.CreateStream(
    StreamName="stream7",
    IpSrcAddrList=["10.1.1.1", "10.1.1.2", "10.1.1.3"],
    IpDstAddrList=["20.1.1.1", "20.1.1.2", "20.1.1.3"],
    TcpSrcPortList=[2000, 2001, 2002]
)

# MPLS流
traffic2.CreateStream(
    StreamName="stream8",
    L2="Ethernet_MPLS",
    L3="IPv4",
    MplsLabel=100,
    MplsExp=3,
    MplsTTL=64,
    MplsBottomOfStack=1
)

# IPv6 Segment Routing流
traffic2.CreateStream(
    StreamName="stream9",
    L3="IPv6",
    L4="IPv6ExtHdrSegmentRouting",
    IPv6ExtHdrSegmentRoutingaddresses=["2000::1", "2000::2", "2000::3"]
)

# ICMP流(Ping)
traffic2.CreateStream(
    StreamName="stream10",
    L3="IPv4",
    L4="ICMP",
    IcmpType=8,  # Echo Request
    IcmpCode=0,
    IcmpId=12345,
    IcmpSeq=1
)

# ARP流
traffic2.CreateStream(
    StreamName="stream11",
    L3="ARP",
    ArpOperation="arpRequest",
    ArpSrcHwAddr="00:00:00:00:00:01",
    ArpSrcProtocolAddr="10.1.1.1",
    ArpDstProtocolAddr="10.1.1.2"
)

# 带正交变化的流
traffic2.CreateStream(
    StreamName="stream12",
    IpSrcAddr="10.1.1.1",
    IpSrcAddrMode="increment",
    IpSrcAddrCount=10,
    TcpSrcPort=2000,
    TcpSrcPortMode="increment",
    TcpSrcPortCount=10,
    linkmodifier=['IpSrcAddrMode', 'TcpSrcPortMode']
)

# DHCP流
traffic2.CreateStream(
    StreamName="stream13",
    StreamType="DHCP",
    L2="Ethernet",
    L3="IPv4",
    L4="UDP"
)

# PPPOE流
traffic2.CreateStream(
    StreamName="stream14",
    StreamType="PPPoX",
    L2="Ethernet",
    L3="IPv4"
)

# IMIX帧长流
traffic2.CreateStream(
    StreamName="stream15",
    FrameLenMode="imix",
    FrameLenImix=[64, "9%", 512, "30%", 1500, "61%"]
)

# IPv4v6双栈 - 指定使用IPv4
traffic2.CreateStream(
    StreamName="stream16",
    SrcPoolName="DualStackRouter1",
    DstPoolName="DualStackRouter2",
    L3BoundType="IPv4"
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-03

---

### 4. DestroyProfile

**方法功能**: 删除流量发送引擎的特性参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Name | str | ✅ | Profile的名字 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Traffic1.DestroyProfile(Name="profile1")
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-22

---

### 5. DestroyStream

**方法功能**: 销毁已创建的Stream

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| StreamName | str | ⚪ | 销毁的Stream的名称 | - |

**注意**: 如果不指定StreamName,则销毁所有Stream

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 销毁指定Stream
traffic2.DestroyStream(StreamName="stream2")

# 销毁所有Stream
traffic2.DestroyStream()
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-03

---

### 6. ConfigStream

**方法功能**: 在指定端口配置流对象及设置PDU的属性信息

**入口参数**(常用参数):

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| StreamName | str | ✅ | 数据流名称 | - |
| TcpDstPort | int | ⚪ | TCP目的端口 | - |
| TcpSrcPort | int | ⚪ | TCP源端口 | - |
| EthType | str | ⚪ | 以太网类型(16进制) | auto |
| ethdst | str | ⚪ | 目的MAC | - |
| ethsrc | str | ⚪ | 源MAC | - |
| ipv6srcaddress | str | ⚪ | 源IPv6地址 | - |
| ipv6dstaddress | str | ⚪ | 目的IPv6地址 | - |
| ipdstaddr | str | ⚪ | 目的IP | - |
| ipv4gateway | str | ⚪ | IPv4网关 | - |
| ipqosvalue | int | ⚪ | QoS值 | - |
| ipprotocoltype | str | ⚪ | 协议类型 | - |
| ipv6trafficclass | int | ⚪ | 流分类等级 | - |
| ipv6flowlabel | int | ⚪ | Flow标记值 | - |
| ipv6hoplimit | int | ⚪ | Hop限制 | - |
| vlanid | int | ⚪ | VLAN值 | - |
| udpsrcport | int | ⚪ | UDP源端口 | - |
| udpdstport | int | ⚪ | UDP目的端口 | - |
| tcpflagurg | bool | ⚪ | 是否置位URG | - |
| TcpFlagACk | bool | ⚪ | 是否置位ACK | - |
| TcpFlagPSH | bool | ⚪ | 是否置位PSH | - |
| TcpFlagRST | bool | ⚪ | 是否重置TCP | - |
| TcpFlagSYC | bool | ⚪ | 是否同步(SYN) | - |
| TcpFlagFIN | bool | ⚪ | 是否结束(FIN) | - |
| ipv6nextheader | int | ⚪ | IPv6下一个头类型 | - |
| profilename | str | ⚪ | Profile的名字 | - |
| streamload | int | ⚪ | 数据流发送速率 | - |
| streamloadunit | str | ⚪ | 数据流发送速率单位 | - |
| framelen | int | ⚪ | 数据帧长度 | - |
| framelenmode | str | ⚪ | 帧长模式 | - |
| ipsrcaddr | str | ⚪ | 源IP | - |

**framelenmode枚举值**: fixed | increment | decrement | random | auto | imix

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 修改TCP端口
traffic2.ConfigStream(
    StreamName="stream2",
    TcpDstPort=3000,
    TcpSrcPort=3001
)

# 修改以太网类型
traffic2.ConfigStream(
    StreamName="stream2",
    EthType="0800"
)

# 修改IP地址
traffic2.ConfigStream(
    StreamName="stream2",
    ipsrcaddr="10.1.1.1",
    ipdstaddr="20.1.1.1"
)

# 修改Profile和速率
traffic2.ConfigStream(
    StreamName="stream2",
    profilename="profile2",
    streamload=50,
    streamloadunit="percent"
)

# 修改帧长
traffic2.ConfigStream(
    StreamName="stream2",
    framelen=128,
    framelenmode="fixed"
)

# 设置TCP标志位
traffic2.ConfigStream(
    StreamName="stream2",
    TcpFlagSYC=True,
    TcpFlagACk=True
)

# 修改IPv6参数
traffic2.ConfigStream(
    StreamName="stream2",
    ipv6srcaddress="2000::1",
    ipv6dstaddress="2001::1",
    ipv6hoplimit=64
)

# 修改VLAN
traffic2.ConfigStream(
    StreamName="stream2",
    vlanid=100
)

# 修改QoS
traffic2.ConfigStream(
    StreamName="stream2",
    ipqosvalue=10
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-03

---

## 使用说明

### Traffic模块概述

Traffic模块是TestMaster用于流量管理的核心模块,主要功能包括:

1. **Profile管理**: 创建和配置流量发送引擎的特性参数
2. **Stream管理**: 创建和配置数据流
3. **流量控制**: 通过Profile和Stream控制流量的发送速率和模式

### 基本使用流程

1. **创建Traffic对象**: 通过Port.CreateTraffic()创建
2. **创建Profile**: 使用CreateProfile创建流量发送引擎
3. **创建Stream**: 使用CreateStream创建数据流
4. **配置流**: 使用ConfigStream修改流属性
5. **发送流量**: 使用Traffic控制流量的发送和停止
6. **清理资源**: 使用DestroyStream和DestroyProfile清理

### Profile vs Stream

**Profile(发送引擎)**:
- 定义流量的发送模式(恒定/突发)
- 定义流量的发送速率(fps/kbps/mbps/percent)
- 控制发送参数(BurstSize, FrameNum)
- 一个Profile可以被多个Stream使用

**Stream(数据流)**:
- 定义数据包的内容(L2/L3/L4协议)
- 定义数据包的地址(MAC, IP, 端口等)
- 定义数据包的变化模式
- Stream必须关联到Profile才能发送

### 典型应用场景

#### 场景1: 创建基本IPv4/TCP流量

```python
# 1. 创建Profile
Traffic1.CreateProfile(
    Name="profile1",
    TrafficLoad=50,
    TrafficLoadUnit="percent"
)

# 2. 创建Stream
Traffic1.CreateStream(
    StreamName="stream1",
    FrameLen=64,
    ProfileName="profile1",
    L2="Ethernet",
    L3="IPv4",
    L4="TCP",
    EthDst="00:00:00:00:00:02",
    EthSrc="00:00:00:00:00:01",
    IpSrcAddr="10.1.1.1",
    IpDstAddr="20.1.1.1",
    TcpSrcPort=2000,
    TcpDstPort=80
)
```

#### 场景2: 创建Bound流(BGP路由流量)

```python
# 1. 创建BGP Router(协议配置)
BGPRouter1.BgpSetSession(...)
BGPRouter1.BgpCreateRouteBlock(...)

# 2. 创建Profile
Traffic1.CreateProfile(
    Name="profile_bgp",
    TrafficLoad=1000,
    TrafficLoadUnit="fps"
)

# 3. 创建Bound流 - 使用BGP Router的地址池
Traffic1.CreateStream(
    StreamName="bgp_stream",
    FrameLen=64,
    ProfileName="profile_bgp",
    SrcPoolName="BGPRouter1",
    DstPoolName="block1",
    streamType="bgp"
)
```

#### 场景3: 创建带地址变化的流量

```python
# 创建Profile
Traffic1.CreateProfile(
    Name="profile_multi",
    TrafficLoad=10000,
    TrafficLoadUnit="fps"
)

# 创建带IP地址变化的流
Traffic1.CreateStream(
    StreamName="stream_multi_src",
    FrameLen=128,
    ProfileName="profile_multi",
    IpSrcAddr="10.1.1.1",
    IpSrcAddrMode="increment",
    IpSrcAddrCount=10000,
    IpSrcAddrStep="0.0.0.1",
    IpDstAddr="20.1.1.1"
)

# 创建带端口变化的流
Traffic1.CreateStream(
    StreamName="stream_multi_port",
    FrameLen=64,
    ProfileName="profile_multi",
    IpSrcAddr="10.1.1.1",
    IpDstAddr="20.1.1.1",
    TcpSrcPort=2000,
    TcpSrcPortMode="increment",
    TcpSrcPortCount=65535,
    TcpSrcPortStep=1,
    TcpDstPort=80
)
```

#### 场景4: 创建VLAN流量

```python
# 单层VLAN
Traffic1.CreateStream(
    StreamName="stream_vlan",
    L2="Ethernet_Vlan",
    VlanId=100,
    VlanUserPriority=1,
    L3="IPv4"
)

# 双层VLAN(QinQ)
Traffic1.CreateStream(
    StreamName="stream_qinq",
    L2="Ethernet_Vlan",
    VlanId=100,    # 内层VLAN
    VlanId2=200,   # 外层VLAN
    L3="IPv4"
)
```

#### 场景5: 创建IPv6流量

```python
Traffic1.CreateStream(
    StreamName="stream_ipv6",
    FrameLen=128,
    L2="Ethernet",
    L3="IPv6",
    L4="UDP",
    Ipv6SrcAddress="2000::1",
    Ipv6DstAddress="2001::1",
    UdpSrcPort=2000,
    UdpDstPort=3000
)
```

#### 场景6: 创建MPLS流量

```python
# 单层MPLS标签
Traffic1.CreateStream(
    StreamName="stream_mpls",
    L2="Ethernet_MPLS",
    L3="IPv4",
    MplsLabel=100,
    MplsExp=3,
    MplsTTL=64,
    MplsBottomOfStack=1
)

# MPLS标签栈(两层标签)
Traffic1.CreateStream(
    StreamName="stream_mpls_stack",
    L2="Ethernet_MPLS",
    MplsLabel=100,
    MplsBottomOfStack=0  # 不是最后一个标签
)
# 需要再创建一个MPLS头作为第二层
```

#### 场景7: 创建IMIX流量

```python
Traffic1.CreateStream(
    StreamName="stream_imix",
    FrameLenMode="imix",
    FrameLenImix=[
        64, "7%",      # 64字节帧, 占7%
        512, "4%",     # 512字节帧, 占4%
        1500, "89%"    # 1500字节帧, 占89%
    ],
    ProfileName="profile1"
)
```

#### 场景8: 创建ICMP流量(Ping)

```python
Traffic1.CreateStream(
    StreamName="stream_ping",
    L3="IPv4",
    L4="ICMP",
    IcmpType=8,  # Echo Request
    IcmpCode=0,
    IcmpId=12345,
    IcmpSeq=1
)
```

#### 场景9: 修改现有流的配置

```python
# 修改流的速率
Traffic1.ConfigStream(
    StreamName="stream1",
    profilename="profile2",
    streamload=80,
    streamloadunit="percent"
)

# 修改流的TCP端口
Traffic1.ConfigStream(
    StreamName="stream1",
    TcpSrcPort=3000,
    TcpDstPort=8080
)

# 修改流的IP地址
Traffic1.ConfigStream(
    StreamName="stream1",
    ipsrcaddr="10.2.2.2",
    ipdstaddr="20.2.2.2"
)
```

### 地址变化模式详解

所有地址类参数都支持变化模式:

```python
# 固定模式(fixed)
Traffic1.CreateStream(
    StreamName="stream_fixed",
    IpSrcAddr="10.1.1.1",
    IpSrcAddrMode="fixed"  # 默认值
)

# 递增模式(increment)
Traffic1.CreateStream(
    StreamName="stream_inc",
    IpSrcAddr="10.1.1.1",
    IpSrcAddrMode="increment",
    IpSrcAddrCount=100,
    IpSrcAddrStep="0.0.0.1"
)

# 递减模式(decrement)
Traffic1.CreateStream(
    StreamName="stream_dec",
    IpSrcAddr="10.1.1.100",
    IpSrcAddrMode="decrement",
    IpSrcAddrCount=100,
    IpSrcAddrStep="0.0.0.1"
)

# 列表模式(list)
Traffic1.CreateStream(
    StreamName="stream_list",
    IpSrcAddrList=["10.1.1.1", "10.1.1.2", "10.1.1.3"],
    IpDstAddrList=["20.1.1.1", "20.1.1.2", "20.1.1.3"]
)

# 随机模式(random)
Traffic1.CreateStream(
    StreamName="stream_random",
    IpSrcAddr="10.1.1.1",
    IpSrcAddrMode="random",
    IpSrcAddrCount=1000
)
```

### 正交变化(Orthogonal Variation)

正交变化允许多个字段同时变化并组合:

```python
# IP地址和端口同时变化
Traffic1.CreateStream(
    StreamName="stream_ortho",
    IpSrcAddr="10.1.1.1",
    IpSrcAddrMode="increment",
    IpSrcAddrCount=10,
    TcpSrcPort=2000,
    TcpSrcPortMode="increment",
    TcpSrcPortCount=10,
    linkmodifier=['IpSrcAddrMode', 'TcpSrcPortMode']
)
# 生成 10*10=100 种组合
```

### 流量单位换算

| 单位 | 说明 | 示例 |
|-----|------|------|
| fps | 每秒帧数 | 1000 fps = 每秒发送1000个帧 |
| kbps | 千比特每秒 | 1000 kbps = 125 KB/s |
| mbps | 兆比特每秒 | 100 mbps = 12.5 MB/s |
| percent | 线路百分比 | 50% = 线路带宽的50% |

**计算公式**:
```
fps = (mbps * 1000000) / (FrameLen * 8)
```

示例: 100 mbps, 64字节帧
```
fps = (100 * 1000000) / (64 * 8) = 195312 fps
```

---

## 注意事项

1. **Profile必须先创建**: Stream引用的Profile必须已经存在
2. **FrameNum必须是BurstSize的整数倍**: 在Burst模式下
3. **StreamName必须唯一**: 同一个Traffic对象中所有Stream的名称必须唯一
4. **地址变化模式**:
   - fixed: 固定值
   - increment: 递增
   - decrement: 递减
   - list: 列表枚举
   - random: 随机值
5. **VLAN Stack参数**:
   - 单层VLAN: 只需设置VlanId
   - 双层VLAN: 需要同时设置VlanId和VlanId2
6. **MPLS BottomOfStack**:
   - 单层标签: 设置为1
   - 多层标签: 最后一层设置为1,其他层设置为0
7. **Bound Stream**:
   - SrcPoolName和DstPoolName引用的Router/Block必须已经创建
   - IPv4v6双栈时使用L3BoundType指定IP版本
8. **IP协议类型**:
   - 设置L4参数后会自动设置IpProtocolType
   - 手动设置IpProtocolType会覆盖L4参数
9. **Ethernet Type**:
   - 默认为auto,会根据L3/L4自动设置
   - 手动设置会覆盖自动值
10. **DestroyStream不指定参数**: 会销毁所有Stream,谨慎使用

---

## Profile配置建议

### 性能测试Profile

```python
# 线速测试
Traffic1.CreateProfile(
    Name="profile_line_rate",
    TrafficLoad=100,
    TrafficLoadUnit="percent",
    Type="Constant"
)

# 吞吐量测试
Traffic1.CreateProfile(
    Name="profile_throughput",
    TrafficLoad=1000,
    TrafficLoadUnit="mbps",
    Type="Constant"
)

# 帧率测试
Traffic1.CreateProfile(
    Name="profile_fps",
    TrafficLoad=1000000,
    TrafficLoadUnit="fps",
    Type="Constant"
)
```

### 突发流量Profile

```python
# 微突发测试
Traffic1.CreateProfile(
    Name="profile_microburst",
    Type="Burst",
    TrafficLoad=1000,
    TrafficLoadUnit="mbps",
    BurstSize=100,
    FrameNum=1000
)
```

### 控制平面流量Profile

```python
# 低速率控制平面流量
Traffic1.CreateProfile(
    Name="profile_control",
    TrafficLoad=1000,
    TrafficLoadUnit="fps",
    Type="Constant"
)
```

---

## Stream配置建议

### 二层线速流

```python
Traffic1.CreateStream(
    StreamName="stream_l2",
    FrameLen=64,  # 最小帧
    L2="Ethernet",
    # 不设置L3/L4,纯二层流量
)
```

### 三层路由流

```python
Traffic1.CreateStream(
    StreamName="stream_l3",
    FrameLen=64,
    L2="Ethernet",
    L3="IPv4",
    IpSrcAddr="10.1.1.1",
    IpDstAddr="20.1.1.1"
)
```

### 四层应用流

```python
Traffic1.CreateStream(
    StreamName="stream_l4",
    FrameLen=128,
    L2="Ethernet",
    L3="IPv4",
    L4="TCP",
    TcpSrcPort=2000,
    TcpDstPort=80
)
```

### RFC2544测试流

```python
# 创建不同长度的流
for frame_len in [64, 128, 256, 512, 1024, 1280, 1518]:
    Traffic1.CreateStream(
        StreamName=f"stream_rfc2544_{frame_len}",
        FrameLen=frame_len,
        ProfileName="profile_rfc2544",
        L2="Ethernet",
        L3="IPv4"
    )
```

---

**文档版本**: 1.0
**最后更新**: 2022-08-22
**维护人员**: zhouyuanhui(24755)
