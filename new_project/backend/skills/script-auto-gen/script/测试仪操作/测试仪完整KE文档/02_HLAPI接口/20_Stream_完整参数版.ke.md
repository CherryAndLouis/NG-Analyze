---
tags: [test-automation, testmaster, hlapi, stream]
keywords: [Stream, STMStreamBlock, HeaderCreator, PacketBuilder, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.stream
category: HLAPI接口
source: 测试仪源文档
---

# Stream (STMStreamBlock, HeaderCreator, PacketBuilder) 完整参数文档

## 类概述

TestMaster Stream模块包含3个核心类,用于创建和定制化流量报文:

### 1. STMStreamBlock
**类名**: `testmaster.hlapi.stream.STMStreamBlock`
**基类**: `object`
**描述**: 创建bound流的基础类,提供PDU管理和IPv4选项配置功能

### 2. HeaderCreator
**类名**: `testmaster.hlapi.stream.HeaderCreator`
**基类**: `object`
**描述**: 报文头创建器,用于创建各种协议报文头(Ethernet, VLAN, IP, TCP, UDP等)

### 3. PacketBuilder
**类名**: `testmaster.hlapi.stream.PacketBuilder`
**基类**: `object`
**描述**: 完整报文构建器,用于创建完整的协议报文(PPP, IGMP, ARP, ICMP等)

---

## STMStreamBlock 类方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | AddPdu | 添加PDU到流 |
| 2 | RemovePdu | 从流中移除PDU |
| 3 | DestroyPdu | 销毁PDU |
| 4 | AddIpv4HeaderOption_NOP | 添加IPv4 NOP选项 |
| 5 | AddIpv4HeaderOption_EndOfOptions | 添加IPv4选项结束标记 |
| 6 | AddIpv4HeaderOption_Security | 添加IPv4安全选项 |
| 7 | AddIpv4HeaderOption_LooseSrcRoute | 添加IPv4松散源路由选项 |
| 8 | AddIpv4HeaderOption_StrictSrcRoute | 添加IPv4严格源路由选项 |
| 9 | AddIpv4HeaderOption_StreamId | 添加IPv4流ID选项 |
| 10 | AddIpv4HeaderOption_MtuProbe | 添加IPv4 MTU探测选项 |
| 11 | AddIpv4HeaderOption_TraceRoute | 添加IPv4跟踪路由选项 |
| 12 | AddIpv4HeaderOption_AddrExt | 添加IPv6地址扩展选项 |
| 13 | AddIpv4HeaderOption_RouterAlert | 添加IPv4路由器警告选项 |
| 14 | AddIpv4HeaderOption_SelectiveDirectedBroadcast | 添加IPv4选择性定向广播选项 |
| 15 | AddDHCPv6HeaderOption_ClientId | 添加DHCPv6客户端ID选项 |

---

## HeaderCreator 类方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | CreateL2tpHeader | 创建L2TP报文头 |
| 2 | CreateEthHeader | 创建以太网报文头 |
| 3 | CreateVlanHeader | 创建VLAN报文头 |
| 4 | CreateIPV4Header | 创建IPv4报文头 |
| 5 | CreateIPV6Header | 创建IPv6报文头 |
| 6 | CreateTCPHeader | 创建TCP报文头 |
| 7 | CreateUDPHeader | 创建UDP报文头 |
| 8 | CreateNeighborSolicitationHeader | 创建ND(邻居发现)报文头 |
| 9 | CreateIPV6RoutingHeader | 创建IPv6路由扩展头 |
| 10 | CreateIPV6FragmentHeader | 创建IPv6分片扩展头 |
| 11 | ConfigEthHeader | 配置以太网报文头 |
| 12 | DestroyPdu | 销毁PDU |
| 13 | CreateMPLSHeader | 创建MPLS报文头 |
| 14 | CreateMLDPkt | 创建MLD报文 |
| 15 | CreateGREHeader | 创建GRE报文头 |
| 16 | CreateOspfHelloHeader | 创建OSPF Hello报文头 |
| 17 | CreateOspfDBHeader | 创建OSPF Database Description报文头 |
| 18 | CreateOspfHdrHeader | 创建OSPF Header报文头 |

---

## PacketBuilder 类方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | CreatePPPPkt | 创建PPP报文 |
| 2 | CreateIGMPPkt | 创建IGMP报文 |
| 3 | CreateArpPkt | 创建ARP报文 |
| 4 | CreateCustomPkt | 创建自定义数据包 |
| 5 | CreateICMPPkt | 创建ICMP报文 |
| 6 | CreatePPPoEPkt | 创建PPPoE报文 |
| 7 | CreateDHCPPkt | 创建DHCP报文 |
| 8 | CreateDHCPv6Pkt | 创建DHCPv6报文 |
| 9 | DestroyPdu | 销毁PDU |
| 10 | CreateICMPv6Pkt | 创建ICMPv6报文 |

---

## STMStreamBlock 方法详细说明

### 1. AddPdu

**方法功能**: 添加PDU到流

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | PDU名称 | - |
| PduIndex | int | ⚪ | PDU索引位置 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
stream1.AddPdu(PduName="pdu1", PduIndex=0)
```

---

### 2. RemovePdu

**方法功能**: 从流中移除PDU

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | PDU名称 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
stream1.RemovePdu(PduName="pdu1")
```

---

### 3. DestroyPdu

**方法功能**: 销毁PDU

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | list | ✅ | PDU名称列表 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
stream1.DestroyPdu(PduName=["pdu1", "pdu2"])
```

---

### 4. AddIpv4HeaderOption_NOP

**方法功能**: 添加IPv4 NOP选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 1 |
| length | int | ⚪ | 长度 | 1 |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_NOP(optclass=0, option=1, length=1)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 5. AddIpv4HeaderOption_EndOfOptions

**方法功能**: 添加IPv4选项结束标记(EOL)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 0 |
| length | int | ⚪ | 长度 | 1 |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_EndOfOptions(optclass=0, option=0, length=1)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 6. AddIpv4HeaderOption_Security

**方法功能**: 添加IPv4安全选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 2 |
| length | int | ⚪ | 长度 | 11 |
| security | list | ⚪ | 安全参数列表 | - |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_Security(
    optclass=0,
    option=2,
    length=11,
    security=[0x0000, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000, 0x0000]
)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 7. AddIpv4HeaderOption_LooseSrcRoute

**方法功能**: 添加IPv4松散源路由选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 3 |
| length | int | ⚪ | 长度 | 3 |
| pointer | int | ⚪ | 指针 | - |
| addrlist | list | ⚪ | IP地址列表 | - |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_LooseSrcRoute(
    optclass=0,
    option=3,
    pointer=4,
    addrlist=["10.1.1.1", "10.1.1.2"]
)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 8. AddIpv4HeaderOption_StrictSrcRoute

**方法功能**: 添加IPv4严格源路由选项

**入口参数**: 与LooseSrcRoute相同

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_StrictSrcRoute(
    optclass=0,
    option=9,
    pointer=4,
    addrlist=["10.1.1.1", "10.1.1.2", "10.1.1.3"]
)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 9. AddIpv4HeaderOption_StreamId

**方法功能**: 添加IPv4流ID选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 8 |
| length | int | ⚪ | 长度 | 4 |
| streamid | int | ⚪ | 流ID | - |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_StreamId(optclass=0, option=8, length=4, streamid=12345)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 10. AddIpv4HeaderOption_MtuProbe

**方法功能**: 添加IPv4 MTU探测选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 4 |
| length | int | ⚪ | 长度 | 4 |
| mtuid | int | ⚪ | MTU ID | - |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_MtuProbe(optclass=0, option=4, length=4, mtuid=1500)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 11. AddIpv4HeaderOption_TraceRoute

**方法功能**: 添加IPv4跟踪路由选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 7 |
| length | int | ⚪ | 长度 | - |
| pointer | int | ⚪ | 指针 | - |
| originaddrlist | list | ⚪ | 源地址列表 | - |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_TraceRoute(
    optclass=0,
    option=7,
    pointer=4,
    originaddrlist=["10.1.1.1", "10.1.1.2"]
)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 12. AddIpv4HeaderOption_AddrExt

**方法功能**: 添加IPv6地址扩展选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 9 |
| length | int | ⚪ | 长度 | - |
| addrlist | list | ⚪ | IPv6地址列表 | - |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_AddrExt(
    optclass=0,
    option=9,
    addrlist=["2000::1", "2000::2"]
)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 13. AddIpv4HeaderOption_RouterAlert

**方法功能**: 添加IPv4路由器警告选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 20 (14h) |
| length | int | ⚪ | 长度 | 4 |
| routeralert | int | ⚪ | 路由器警告值 | 0 |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_RouterAlert(optclass=0, option=20, length=4, routeralert=0)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 14. AddIpv4HeaderOption_SelectiveDirectedBroadcast

**方法功能**: 添加IPv4选择性定向广播选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| copy_flag | int | ⚪ | 复制标志 | 1 |
| optclass | int | ⚪ | 选项类 | 0 |
| option | str | ⚪ | 选项值(16进制) | 15 |
| addrlist | list | ⚪ | 地址列表 | - |

**出口参数**: 无

**Python示例**:
```python
stream1.AddIpv4HeaderOption_SelectiveDirectedBroadcast(
    copy_flag=1,
    optclass=0,
    option=15,
    addrlist=["10.1.1.1", "10.1.1.2"]
)
```

**作者**: wanglin 43730
**日期**: 2024-01-04

---

### 15. AddDHCPv6HeaderOption_ClientId

**方法功能**: 构造DHCPv6客户端ID选项

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| code | int | ⚪ | 选项代码 | 1 |
| length | int | ⚪ | 长度 | 0 |
| duid | str | ⚪ | DUID类型 | - |

**DUID类型参数**:

**DUID_LLT** (默认值1):
| 参数名 | 类型 | 默认值 |
|-------|------|--------|
| type | int | 1 |
| hwtype | int | 1 |
| timeval | int | 0 |
| lladdr | str | 00:00:00:00:00:00 |

**DUID_EN** (默认值2):
| 参数名 | 类型 | 默认值 |
|-------|------|--------|
| type | int | 2 |
| enterprisenum | int | 311 |
| id | str | 2 |

**DUID_LL** (默认值3):
| 参数名 | 类型 | 默认值 |
|-------|------|--------|
| type | int | 3 |
| hwtype | int | 1 |
| lladdr | str | 00 |

**DUID_UUID** (默认值4):
| 参数名 | 类型 | 默认值 |
|-------|------|--------|
| type | int | 4 |
| uuid | str(HexStr) | 00 |

**出口参数**: 无

**Python示例**:
```python
# DUID_LLT
stream1.AddDHCPv6HeaderOption_ClientId(
    code=1,
    duid="DUID_LLT",
    type=1,
    hwtype=1,
    timeval=0,
    lladdr="00:00:00:00:00:01"
)

# DUID_EN
stream1.AddDHCPv6HeaderOption_ClientId(
    code=1,
    duid="DUID_EN",
    type=2,
    enterprisenum=311,
    id="2"
)

# DUID_LL
stream1.AddDHCPv6HeaderOption_ClientId(
    code=1,
    duid="DUID_LL",
    type=3,
    hwtype=1,
    lladdr="00:00:00:00:00:01"
)

# DUID_UUID
stream1.AddDHCPv6HeaderOption_ClientId(
    code=1,
    duid="DUID_UUID",
    type=4,
    uuid="00112233-4455-6677-8899-aabbccddeeff"
)
```

**作者**: xuekunwei 31941
**日期**: 2025-01-15

---

## HeaderCreator 方法详细说明

### 1. CreateL2tpHeader

**方法功能**: 创建L2TP报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| hdr | str | ✅ | 头字段 | - |
| version | int | ⚪ | 版本 | - |
| tunnelid | int | ⚪ | 隧道ID | - |
| sessionid | int | ⚪ | 会话ID | - |

**hdr参数**: 取值参考testmaster手工页面,可取值"res00,res01,res02,res03,priority,offset,res06,sequence,res08,res09,length,control"

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateL2tpHeader(
    PduName="pdu1",
    hdr="res00,res01,res02,res03,priority,offset,res06,sequence,res08,res09,length,control"
)
```


**作者**: wanglin 43730
**日期**: 2024-06-30

---

### 2. CreateEthHeader

**方法功能**: 创建以太网报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| DA | str | ✅ | 目的MAC | - |
| SA | str | ✅ | 源MAC | - |
| EthType | str | ⚪ | 以太网类型(16进制) | auto |
| SALIST | list | ⚪ | 源MAC列表(list模式) | - |
| DALIST | list | ⚪ | 目的MAC列表(list模式) | - |
| DAMask | str | ⚪ | 目的MAC掩码 | 00:00:FF:FF:FF:FF |
| SAMask | str | ⚪ | 源MAC掩码 | 00:00:FF:FF:FF:FF |
| saRepeatCounter | str | ⚪ | 源MAC变化方式 | fixed |
| saStep | str | ⚪ | 源MAC变化步长 | 1 |
| SrcOffset | int | ⚪ | 源MAC变化开始位置 | 0 |
| daRepeatCounter | str | ⚪ | 目的MAC变化方式 | fixed |
| daStep | str | ⚪ | 目的MAC变化步长 | 1 |
| DstOffset | int | ⚪ | 目的MAC变化开始位置 | 0 |
| numDA | int | ⚪ | 变化的目的MAC数量 | 1 |
| numSA | int | ⚪ | 变化的源MAC数量 | 1 |
| EthTypeMode | str | ⚪ | EtherType变化方式 | fixed |
| EthTypeStep | int | ⚪ | EtherType变化步长 | 1 |
| EthTypeCount | int | ⚪ | EtherType数量 | 1 |
| EthTypeList | list | ⚪ | EtherType列表(list模式) | - |
| ethTypeMask | str | ⚪ | EtherType掩码 | 65535 |

**变化模式**: fixed | increment | decrement | list | random

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01"
)

# 带MAC地址变化
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01",
    saRepeatCounter="increment",
    saStep="00-00-00-00-00-01",
    numSA=100
)

# 使用list模式
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01",
    SALIST=["00-00-00-00-00-01", "00-00-00-00-00-02", "00-00-00-00-00-03"]
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 3. CreateVlanHeader

**方法功能**: 创建VLAN报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| vlanID | int | ✅ | VLAN值 | 1 |
| userPriority | int | ⚪ | 用户优先级 | - |
| cfi | int | ⚪ | CFI值 | - |
| protocolTagId | str | ⚪ | TPID(8100, 9100等) | - |
| Stack | int | ⚪ | VLAN头顺序(0-3) | - |
| mode | str | ⚪ | VLAN变化方式 | fixed |
| repeat | int | ⚪ | VLAN变化数量 | 10 |
| step | int | ⚪ | VLAN变化步长 | 1 |
| maskval | str | ⚪ | VLAN掩码 | 65535 |
| vlanlist | list | ⚪ | VLAN列表(list模式) | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 单层VLAN
Header1.CreateVlanHeader(
    PduName="pdu1",
    vlanID=101,
    userPriority=1,
    cfi=0
)

# 双层VLAN(QinQ)
Header1.CreateVlanHeader(
    PduName="pdu1",
    vlanID=100,
    Stack=0
)
Header1.CreateVlanHeader(
    PduName="pdu1",
    vlanID=200,
    Stack=1
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 4. CreateIPV4Header

**方法功能**: 创建IPv4报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| precedence | str | ⚪ | TOS优先转发 | routine |
| delay | str | ⚪ | TOS最小延时 | normalDelay |
| throughput | str | ⚪ | TOS最大吞吐量 | normalThruput |
| reliability | str | ⚪ | TOS最佳可靠性 | normalReliability |
| cost | str | ⚪ | TOS开销 | normalCost |
| identifier | str | ⚪ | 包标记 | - |
| reserved | str | ⚪ | 保留位 | - |
| totalLength | str | ⚪ | 总长度 | - |
| lengthOverride | bool | ⚪ | 长度是否自定义 | False |
| fragment | str | ⚪ | 能否分片(0/1) | 1 |
| lastFragment | str | ⚪ | 是否最后一片(0/1) | 1 |
| fragmentOffset | str | ⚪ | 分片偏移量 | 0 |
| ttl | str | ⚪ | 生存期 | 64 |
| ipProtocol | str/int | ⚪ | 协议类型 | 6 (TCP) |
| useValidChecksum | bool | ⚪ | CRC是否自动计算 | True |
| sourceIpAddr | str | ✅ | 源IP | - |
| sourceIpMask | str | ⚪ | 源IP掩码 | 255.0.0.0 |
| sourceIpAddrMode | str | ⚪ | 源IP变化方式 | fixed |
| sourceIpAddrOffset | int | ⚪ | 源IP变化开始位置 | 0 |
| sourceIpAddrRepeatCount | int | ⚪ | 源IP变化数量 | 10 |
| sourceIpAddrStep | str | ⚪ | 源IP变化步长 | 0.0.0.1 |
| sourceipaddrlist | list | ⚪ | 源IP列表(list模式) | - |
| destIpAddr | str | ✅ | 目的IP | - |
| destIpMask | str | ⚪ | 目的IP掩码 | 255.0.0.0 |
| destIpAddrMode | str | ⚪ | 目的IP变化方式 | fixed |
| destIpAddrOffset | int | ⚪ | 目的IP变化开始位置 | 0 |
| destIpAddrRepeatCount | int | ⚪ | 目的IP变化数量 | 10 |
| destIpAddrStep | str | ⚪ | 目的IP变化步长 | 0.0.0.1 |
| destIpAddrlist | list | ⚪ | 目的IP列表(list模式) | - |
| destDutIpAddr | str | ⚪ | DUT IP地址(网关) | 192.85.1.1 |
| qosMode | str | ⚪ | QoS类型 | tos/dscp |
| qosvalue | int | ⚪ | QoS值(DSCP 0-63, TOS 0-255) | - |
| Stack | int | ⚪ | IPv4头顺序 | - |

**precedence枚举值**: priority | immediate | flash | flash_override | critical | internetwork_control | network_control | routine

**ipProtocol枚举值**: 1(ICMP), 2(IGMP), 6(TCP), 17(UDP), 等等

**变化模式**: fixed | random | increment | decrement | list

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本IPv4头
Header1.CreateIPV4Header(
    PduName="pdu1",
    sourceIpAddr="10.9.9.1",
    destIpAddr="20.1.1.2"
)

# 完整配置
Header1.CreateIPV4Header(
    PduName="pdu1",
    sourceIpAddr="10.9.9.1",
    destIpAddr="20.1.1.2",
    qosMode="dscp",
    precedence="priority",
    delay="lowDelay",
    throughput="HighThruput",
    reliability="HighReliability",
    identifier="0",
    lastFragment="0",
    ipProtocol=6,
    ttl="64",
    fragment="0",
    fragmentOffset="0",
    totalLength="60"
)

# 带IP地址变化
Header1.CreateIPV4Header(
    PduName="pdu1",
    sourceIpAddr="10.1.1.1",
    sourceIpAddrMode="increment",
    sourceIpAddrRepeatCount=100,
    sourceIpAddrStep="0.0.0.1",
    destIpAddr="20.1.1.1"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 5. CreateIPV6Header

**方法功能**: 创建IPv6报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| TrafficClass | str | ⚪ | 流分类等级 | 0 |
| FlowLabel | str | ✅ | 流标记 | - |
| PayLoadLen | str | ⚪ | 负荷长度 | 20 |
| NextHeader | str | ⚪ | 下一个头类型 | 59 |
| HopLimit | str | ⚪ | Hop限制 | - |
| SourceAddress | str | ✅ | 源IPv6地址 | - |
| DestinationAddress | str | ✅ | 目的IPv6地址 | - |
| SourceAddressList | list | ⚪ | 源IPv6地址列表 | - |
| SourceAddressMode | str | ⚪ | 源地址变化方式 | fixed |
| SourceAddressCount | int | ⚪ | 源地址数量 | 1 |
| SourceAddressStep | str | ⚪ | 源地址变化步长 | ::1 |
| SourceAddressOffset | int | ⚪ | 源地址变化开始位置 | 0 |
| DestAddressMode | str | ⚪ | 目的地址变化方式 | fixed |
| DestAddressCount | int | ⚪ | 目的地址数量 | 1 |
| DestAddressStep | str | ⚪ | 目的地址变化步长 | ::1 |
| DestAddressOffSet | int | ⚪ | 目的地址变化开始位置 | 0 |
| DestinationAddressList | list | ⚪ | 目的IPv6地址列表 | - |

**变化模式**: fixed | increment | decrement | list | random

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本IPv6头
Header1.CreateIPV6Header(
    PduName="pdu1",
    TrafficClass="0",
    SourceAddress="2000::1",
    DestinationAddress="2002::1"
)

# 带地址变化
Header1.CreateIPV6Header(
    PduName="pdu1",
    SourceAddress="2000::1",
    SourceAddressMode="increment",
    SourceAddressCount=100,
    SourceAddressStep="0000:0000:0000:0000:0000:0000:0000:0001",
    DestinationAddress="2002::1"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 6. CreateTCPHeader

**方法功能**: 创建TCP报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| sourcePort | str | ✅ | 源端口 | 0 |
| srcPortMode | str | ⚪ | 源端口变化方式 | fixed |
| srcPortCount | int | ⚪ | 源端口数量 | 1 |
| srcPortStep | str | ⚪ | 源端口变化步长 | 1 |
| sourceportlist | list | ⚪ | 源端口列表(list模式) | - |
| destPort | str | ✅ | 目的端口 | 0 |
| dstPortMode | str | ⚪ | 目的端口变化方式 | fixed |
| dstPortCount | int | ⚪ | 目的端口数量 | 1 |
| dstPortStep | str | ⚪ | 目的端口变化步长 | 1 |
| destPortList | list | ⚪ | 目的端口列表(list模式) | - |
| sequenceNumber | str | ⚪ | 序列号 | 0 |
| acknowledgementNumber | str | ⚪ | 确认号 | 0 |
| window | str | ⚪ | 窗口 | 0 |
| urgentPointerValid | bool | ⚪ | URG标志 | False |
| acknowledgeValid | bool | ⚪ | ACK标志 | False |
| pushFunctionValid | bool | ⚪ | PSH标志 | False |
| resetConnection | bool | ⚪ | RST标志 | False |
| synchronize | bool | ⚪ | SYN标志 | False |
| finished | bool | ⚪ | FIN标志 | False |

**变化模式**: fixed | increment | decrement | list | random

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本TCP头
Header1.CreateTCPHeader(
    PduName="pdu1",
    sourcePort="2000",
    destPort="3000"
)

# 完整TCP头
Header1.CreateTCPHeader(
    PduName="pdu1",
    sourcePort="2000",
    destPort="3000",
    sequenceNumber="2",
    acknowledgementNumber="5",
    synchronize=True,
    acknowledgeValid=True
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 7. CreateUDPHeader

**方法功能**: 创建UDP报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| sourcePort | str | ✅ | 源端口 | 0 |
| srcPortMode | str | ⚪ | 源端口变化方式 | fixed |
| srcPortCount | int | ⚪ | 源端口数量 | 1 |
| srcPortStep | str | ⚪ | 源端口变化步长 | 1 |
| sourcePortList | list | ⚪ | 源端口列表(list模式) | - |
| destPort | str | ✅ | 目的端口 | 0 |
| dstPortMode | str | ⚪ | 目的端口变化方式 | fixed |
| dstPortCount | int | ⚪ | 目的端口数量 | 1 |
| dstPortStep | str | ⚪ | 目的端口变化步长 | 1 |
| dstPortList | list | ⚪ | 目的端口列表(list模式) | - |
| checksum | int | ⚪ | 校验和 | 0 |
| length | int | ⚪ | 长度 | 0 |
| lengthOverride | bool | ⚪ | 长度是否可重写 | True |
| enableChecksumOverride | bool | ⚪ | 是否使能校验和重写 | True |

**变化模式**: fixed | increment | decrement | list

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本UDP头
Header1.CreateUDPHeader(
    PduName="pdu1",
    sourcePort="2000",
    destPort="3000"
)

# 带端口变化
Header1.CreateUDPHeader(
    PduName="pdu1",
    sourcePort="2000",
    destPort="3000",
    dstPortMode="increment",
    dstPortCount=100,
    dstPortStep="1"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 8. CreateNeighborSolicitationHeader

**方法功能**: 创建ND(邻居发现)报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| Type | str | ✅ | ND类型 | NeighborSolicitation |
| TargetAddr | str | ✅ | 目标地址 | 2000::1 |
| SrcLinkLayerAddr | str | ✅ | 链路源MAC地址 | - |
| SrcLinkLayerAddrMode | str | ⚪ | MAC地址变化模式 | INCR/DECR |
| SrcLinkLayerAddrCnt | int | ⚪ | MAC地址变化个数 | 1 |
| SrcLinkLayerAddrStep | str | ⚪ | MAC地址变化步长 | 00:00:00:00:00:01 |
| srclinklayeraddrlist | list | ⚪ | MAC地址列表(list模式) | - |

**Type枚举值**: RouterSolicitation | RouterAdvertisement | NeighborSolicitation | NeighborAdvertisement

**变化模式**: INCR | DECR | list | random

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 邻居请求
Header1.CreateNeighborSolicitationHeader(
    PduName="pdu1",
    Type="NeighborSolicitation",
    TargetAddr="FF2F::2",
    SrcLinkLayerAddr="00:00:00:00:00:34"
)

# 路由器通告
Header1.CreateNeighborSolicitationHeader(
    PduName="pdu1",
    Type="RouterAdvertisement",
    TargetAddr="2000::1",
    SrcLinkLayerAddr="00:00:00:00:00:01"
)
```

**作者**: liuxia 18695
**日期**: 2023-11-17

---

### 9. CreateIPV6RoutingHeader

**方法功能**: 创建IPv6路由扩展头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| RoutingType | int | ⚪ | 路由类型 | 0 |
| RoutesList | list | ⚪ | 路由地址列表 | [] |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateIPV6RoutingHeader(
    PduName="pdu1",
    RoutingType=0,
    RoutesList=['1::1', '2::2']
)
```

**作者**: wanglin 43730
**日期**: 2023-09-13

---

### 10. CreateIPV6FragmentHeader

**方法功能**: 创建IPv6分片扩展头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| Offset | str | ⚪ | 分片偏移量 | 0 |
| Res1 | str | ⚪ | 保留位1 | 0 |
| Res2 | str | ⚪ | 保留位2 | 0 |
| M | str | ⚪ | 更多分片标志 | 0 |
| Id | int | ⚪ | 分片ID | 0 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateIPV6FragmentHeader(
    PduName="pdu1",
    Offset=0
)
```

**作者**: wanglin 43730
**日期**: 2023-09-25

---

### 11. ConfigEthHeader

**方法功能**: 配置以太网报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| DA | str | ✅ | 目的MAC | - |
| SA | str | ✅ | 源MAC | - |
| saRepeatCounter | str | ⚪ | 源MAC变化方式 | fixed |
| saStep | str | ⚪ | 源MAC变化步长 | 1 |
| SrcOffset | int | ⚪ | 源MAC变化开始位置 | 0 |
| daRepeatCounter | str | ⚪ | 目的MAC变化方式 | fixed |
| daStep | str | ⚪ | 目的MAC变化步长 | 1 |
| DstOffset | int | ⚪ | 目的MAC变化开始位置 | 0 |
| numDA | int | ⚪ | 变化的目的MAC数量 | 1 |
| numSA | int | ⚪ | 变化的源MAC数量 | 1 |
| EthType | str | ⚪ | 以太网类型 | auto |
| EthTypeMode | str | ⚪ | EtherType变化方式 | fixed |
| EthTypeStep | str | ⚪ | EtherType变化步长 | 1 |
| EthTypeCount | int | ⚪ | EtherType数量 | 1 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.ConfigEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01",
    saRepeatCounter="fixed",
    daRepeatCounter="fixed"
)
```

**作者**: wanglin 43730
**日期**: 2023-10-09

---

### 12. DestroyPdu (HeaderCreator)

**方法功能**: 销毁PDU

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str/list | ✅ | PDU名称 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.DestroyPdu(PduName="pdu1")
Header1.DestroyPdu(PduName=["pdu1", "pdu2"])
```

**作者**: wanglin 43730
**日期**: 2022-10-07

---

### 13. CreateMPLSHeader

**方法功能**: 创建MPLS报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| type | str | ⚪ | MPLS标记类型 | mplsUnicast |
| label | int | ⚪ | MPLS标记值 | 0 |
| exp | int | ⚪ | EXP值 | 2 |
| TTL | int | ⚪ | TTL | 64 |
| bottomOfStack | int | ⚪ | 栈底标志 | 0 |
| LabelCount | int | ⚪ | 标签递变数量 | 1 |
| LabelMode | str | ⚪ | 标签递变模式 | fixed |
| LabelStep | str | ⚪ | 标签递变步长 | 1 |
| labellist | list | ⚪ | 标签列表(list模式) | - |

**type枚举值**: mplsUnicast | mplsMulticast

**LabelMode**: fixed | increment | decrement | list | random

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本MPLS头
Header1.CreateMPLSHeader(
    PduName="pdu1",
    type="mplsUnicast",
    label=100,
    exp=3,
    TTL=64
)

# MPLS标签栈
Header1.CreateMPLSHeader(
    PduName="pdu1",
    label=100,
    bottomOfStack=0
)
Header1.CreateMPLSHeader(
    PduName="pdu1",
    label=200,
    bottomOfStack=1
)
```

---

### 14. CreateMLDPkt

**方法功能**: 创建MLD报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| type | str | ✅ | MLD消息类型 | - |
| MaxRespDelay | int | ⚪ | MLDv1最大响应延迟 | - |
| ProtocolVer | str | ⚪ | MLD版本 | MLDv1/MLDv2 |
| MulticastAddr | str | ⚪ | MLDv1组播地址 | - |
| GroupRecords | list | ⚪ | MLDv2组记录 | - |

**type枚举值**: ListenerDone | ListenerReport

**GroupRecords结构**:
```python
[
    {
        "MulticastAddr": "FF02::1",
        "RecordType": "MODE_IS_INCLUDE",
        "SOURCESIpv6AddrList": ["2000::5", "2000::6"]
    }
]
```

**RecordType枚举值**:
- ALLOW_NEW_SOURCES
- BLOCK_OLD_SOURCES
- CHANGE_TO_EXCLUDE_MODE
- CHANGE_TO_INCLUDE_MODE
- MODE_IS_EXCLUDE
- MODE_IS_INCLUDE

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# MLDv1
Header1.CreateMLDPkt(
    PduName="pdu1",
    type="ListenerReport",
    protocolver="mldv1",
    MulticastAddr="FF02::1"
)

# MLDv2
Header1.CreateMLDPkt(
    PduName="pdu1",
    type="ListenerReport",
    protocolver="mldv2",
    GroupRecords=[
        {
            "MulticastAddr": "FF02::1",
            "RecordType": "MODE_IS_INCLUDE",
            "SOURCESIpv6AddrList": ["2000::5", "2000::6"]
        }
    ]
)
```

---

### 15. CreateGREHeader

**方法功能**: 创建GRE报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| ChecksumPresent | str | ⚪ | 校验和存在 | 0 |
| RoutingPresent | str | ⚪ | 路由存在 | 0 |
| KeyPresent | str | ⚪ | 密钥存在 | 0 |
| SepnumPresent | str | ⚪ | 序列号存在 | 0 |
| StrictRouteSource | str | ⚪ | 严格路由源 | 0 |
| RecursionControl | str | ⚪ | 递归控制 | 0 |
| Flags | str | ⚪ | 标志 | 0 |
| Proto | str | ⚪ | 协议 | 0 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateGREHeader(
    PduName="pdu1",
    ChecksumPresent="0",
    RoutingPresent="0",
    KeyPresent="0",
    StrictRouteSource="0"
)
```

---

### 16. CreateOspfHelloHeader

**方法功能**: 创建OSPF Hello报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| Mask | str | ⚪ | 子网掩码 | 255.255.255.0 |
| HelloInterval | str | ⚪ | Hello间隔 | 10 |
| Prio | str | ⚪ | 优先级 | 1 |
| Deadinterval | str | ⚪ | Dead间隔 | 40 |
| Router | str | ⚪ | 路由器ID | 0.0.0.0 |
| Backup | str | ⚪ | 备份路由器ID | 0.0.0.0 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateOspfHelloHeader(
    PduName="pdu1",
    Mask="255.255.255.0",
    HelloInterval="20",
    Prio="10",
    Deadinterval="40"
)
```

---

### 17. CreateOspfDBHeader

**方法功能**: 创建OSPF Database Description报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| Mtu | str | ⚪ | MTU | 0 |
| Options | str | ⚪ | 选项 | 0 |
| Dbdescr | str | ⚪ | DB描述 | 0 |
| Ddseq | str | ⚪ | DD序列号 | 0 |
| Lsaheaders | list | ⚪ | LSA头列表 | [] |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateOspfDBHeader(
    PduName="pdu1",
    Mtu="15000",
    Ddseq="1"
)
```

---

### 18. CreateOspfHdrHeader

**方法功能**: 创建OSPF Header报文头

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| Type | str | ⚪ | OSPF类型 | 1 |
| Len | str | ⚪ | 长度 | 0 |
| Src | str | ⚪ | 源地址 | 1.1.1.1 |
| Area | str | ⚪ | 区域ID | 0.0.0.0 |
| Authtype | str | ⚪ | 认证类型 | 0 |
| Authdata | str | ⚪ | 认证数据 | 0 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateOspfHdrHeader(
    PduName="pdu1",
    Type="1",
    Len="2",
    Src="10.1.10.1",
    Area="40.0.0.0"
)
```

---

## PacketBuilder 方法详细说明

### 1. CreatePPPPkt

**方法功能**: 创建PPP报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| protocol | str | ⚪ | 协议类型 | - |

**protocol枚举值**: Ipv4 | Ipv6 | Mpls

**Python示例**:
```python
packet1.CreatePPPPkt(PduName="pdu1", protocol="ipv6")
```


---

### 2. CreateIGMPPkt

**方法功能**: 创建IGMP报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| ProtocolVer | str | ⚪ | IGMP版本 | IGMPv1/IGMPv2/IGMPv3 |
| Type | str | ✅ | IGMP消息类型 | - |
| GroupAddr | str | ✅ | 组播组起始地址 | - |
| GroupCount | int | ⚪ | 组播组数目 | 1 |
| IncreaseStep | int | ⚪ | 组播组地址递增值 | 1 |
| MaxReponseTime | int | ⚪ | 最大响应时间(IGMPv2) | - |
| Checksum | int | ⚪ | 校验和 | 自动计算 |
| SuppressFlag | int | ⚪ | 抑制标志(IGMPv3) | 0或1 |
| QRV | int | ⚪ | QRV字段(IGMPv3) | 0或1 |
| QQIC | int | ⚪ | QQIC字段(IGMPv3) | 0或1 |
| SrcIpList | list | ⚪ | 源IP列表(IGMPv3) | - |
| Reserved | int | ⚪ | 保留字段(IGMPv3) | - |
| RecordType | str | ⚪ | 记录类型(IGMPv3) | - |
| AuxiliaryDataLen | int | ⚪ | 辅助数据长度(IGMPv3) | - |

**Type枚举值**: MembershipReport | MembershipQuery | LeaveGroup

**RecordType枚举值**(IGMPv3):
1. MODE_IS_INCLUDE
2. MODE_IS_EXCLUDE
3. CHANGE_TO_INCLUDE_MODE
4. CHANGE_TO_EXCLUDE_MODE
5. ALLOW_NEW_SOURCES
6. BLOCK_OLD_SOURCES

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# IGMPv2 Report
packet1.CreateIGMPPkt(
    PduName="pdu1",
    Type="MembershipReport",
    GroupAddr="239.0.0.1"
)

# IGMPv3 Report with sources
packet1.CreateIGMPPkt(
    PduName="pdu1",
    ProtocolVer="IGMPv3",
    Type="MembershipReport",
    GroupAddr="239.0.0.1",
    SrcIpList=["192.168.1.1", "192.168.1.2"],
    RecordType="MODE_IS_INCLUDE"
)
```


---

### 3. CreateArpPkt

**方法功能**: 创建ARP报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| operation | str | ⚪ | ARP操作类型 | request/reply |
| sourceHardwareAddr | str | ⚪ | 发送方硬件地址 | 00:00:01:00:00:02 |
| sourceHardwareAddrMode | str | ⚪ | 源硬件地址变化方式 | fixed |
| sourceHardwareAddrRepeatCount | int | ⚪ | 源硬件地址变化次数 | 1 |
| sourceHardwareAddrRepeatStep | str | ⚪ | 源硬件地址变化步长 | 00-00-00-00-00-01 |
| destHardwareAddr | str | ⚪ | 目标硬件地址 | 00:00:01:00:00:02 |
| destHardwareAddrMode | str | ⚪ | 目标硬件地址变化方式 | fixed |
| destHardwareAddrRepeatCount | int | ⚪ | 目标硬件地址变化次数 | 1 |
| destHardwareAddrRepeatStep | str | ⚪ | 目标硬件地址变化步长 | 00-00-00-00-00-01 |
| sourceProtocolAddr | str | ⚪ | 发送方协议地址(IP) | 192.85.1.2 |
| sourceProtocolAddrMode | str | ⚪ | 源协议地址变化方式 | fixed |
| sourceProtocolAddrRepeatCount | int | ⚪ | 源协议地址变化次数 | 1 |
| sourceProtocolAddrRepeatStep | str | ⚪ | 源协议地址变化步长 | 0.0.0.1 |
| destProtocolAddr | str | ⚪ | 目标协议地址(IP) | 192.85.1.2 |
| destProtocolAddrMode | str | ⚪ | 目标协议地址变化方式 | fixed |
| destProtocolAddrRepeatCount | int | ⚪ | 目标协议地址变化次数 | 1 |
| destProtocolAddrRepeatStep | str | ⚪ | 目标协议地址变化步长 | 0.0.0.1 |
| desthardwareaddrlist | list | ⚪ | 目标硬件地址列表(list模式) | - |
| sourcehardwareaddrlist | list | ⚪ | 源硬件地址列表(list模式) | - |
| sourceprotocoladdrlist | list | ⚪ | 源协议地址列表(list模式) | - |
| destprotocoladdrlist | list | ⚪ | 目标协议地址列表(list模式) | - |

**operation枚举值**: request | reply

**变化模式**: fixed | increment | decrement | list | random

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# ARP Request
packet1.CreateArpPkt(
    PduName="pdu_arp",
    operation="request",
    sourceProtocolAddr="1.1.1.1",
    destProtocolAddr="2.2.2.2",
    sourceHardwareAddr="00:00:00:00:02:01"
)

# ARP Reply
packet1.CreateArpPkt(
    PduName="pdu_arp",
    operation="reply",
    sourceProtocolAddr="2.2.2.2",
    destProtocolAddr="1.1.1.1",
    sourceHardwareAddr="00:00:00:00:02:02"
)
```


---

### 4. CreateCustomPkt

**方法功能**: 创建自定义数据包

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| HexString | str | ✅ | 数据包内容(16进制字符串) | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.CreateCustomPkt(
    PduName='pdu1',
    HexString="aabbccdd"
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 5. CreateICMPPkt

**方法功能**: 创建ICMP报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| IcmpType | str/int | ✅ | ICMP包类型 | - |
| Code | int | ⚪ | ICMP包代码(0-255) | - |
| SequNum | int | ⚪ | 序列号 | - |
| Identifier | str | ⚪ | 标识符 | - |

**IcmpType枚举值**(关键字或数字):
- echo_request (8)
- echo_reply (0)
- destination_unreachable (3)
- source_quench (4)
- redirect (5)
- time_exceeded (11)
- parameter_problem (12)
- timestamp_request (13)
- timestamp_reply (14)
- information_request (15)
- information_reply (16)

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# ICMP Echo Request (Ping)
Header1.CreateICMPPkt(
    PduName='pdu1',
    IcmpType=8
)

# ICMP Destination Unreachable
Header1.CreateICMPPkt(
    PduName='pdu1',
    IcmpType="destination_unreachable",
    Code=0
)

# ICMP with Identifier and Sequence
Header1.CreateICMPPkt(
    PduName='pdu1',
    IcmpType=8,
    Identifier=12345,
    SequNum=1
)
```


**作者**: wanglin 43730
**日期**: 2023-09-21

---

### 6. CreatePPPoEPkt

**方法功能**: 创建PPPoE报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| Version | str | ⚪ | 协议版本号 | - |
| Type | str | ⚪ | 协议类型 | - |
| Code | str | ⚪ | 报文代码 | - |
| SessionId | int | ⚪ | 会话ID | - |
| Length | int | ⚪ | 报文长度 | - |
| PPPoEType | str | ⚪ | PPPoE报文类型 | - |

**PPPoEType枚举值**: PPPoE_Session | PPPoE_Discovery

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# PPPoE Session阶段
Header1.CreatePPPoEPkt(
    PduName='pdu1',
    PPPoEType="PPPoE_Session"
)

# PPPoE Discovery阶段
Header1.CreatePPPoEPkt(
    PduName='pdu1',
    PPPoEType="PPPoE_Discovery",
    Code=0x09,
    SessionId=0x0001
)
```


**作者**: wanglin 43730
**日期**: 2023-09-21

---

### 7. CreateDHCPPkt

**方法功能**: 创建DHCP报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| op | str | ⚪ | 报文类型 | discover |
| MessageType | int | ⚪ | DHCP消息类型 | 1 |
| ClientHwAddr | str | ⚪ | 客户端硬件地址 | 00:00:01:00:00:02 |
| ServerIp | str | ⚪ | 服务器IP(request/release/decline) | 0.0.0.0 |
| DeclineIp | str | ⚪ | Decline IP(decline报文) | 0.0.0.0 |
| ClientIp | str | ⚪ | 客户端IP(inform/release/decline) | 0.0.0.0 |

**op枚举值**:
- discover (默认)
- request
- decline
- release
- inform
- offer
- ack
- nak
- force_renew
- lease_query
- lease_unassigned
- lease_unknown
- lease_active

**MessageType**: 正整数,默认1

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# DHCP Discover
Header1.CreateDHCPPkt(
    PduName='pdu1',
    op='discover'
)

# DHCP Request
Header1.CreateDHCPPkt(
    PduName='pdu1',
    op='request',
    MessageType=3,
    ClientHwAddr='00:00:01:00:00:02'
)

# DHCP Release
Header1.CreateDHCPPkt(
    PduName='pdu1',
    op='release',
    MessageType=2,
    ClientHwAddr='000001000002',
    ServerIp='1.0.0.1',
    DeclineIp='1.0.0.2',
    ClientIp='1.0.0.3'
)
```


**作者**: xuekunwei 31941
**日期**: 2024-10-10

---

### 8. CreateDHCPv6Pkt

**方法功能**: 创建DHCPv6报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| op | str | ⚪ | 报文类型 | solicit |
| transactionid | int | ⚪ | 事务ID | 0 |

**op枚举值**:
- solicit (默认)
- advertise
- request
- confirm
- inform
- renew
- rebind
- reply
- release
- decline
- reconfigure
- information-request
- relay-forw
- relay-repl

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# DHCPv6 Solicit
Header1.CreateDHCPv6Pkt(
    PduName='pdu1',
    op='solicit'
)

# DHCPv6 Release
Header1.CreateDHCPv6Pkt(
    PduName='pdu1',
    op='release',
    transactionid=1
)
```


**作者**: xuekunwei 31941
**日期**: 2024-10-10

---

### 9. DestroyPdu (PacketBuilder)

**方法功能**: 销毁PDU

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | list | ✅ | PDU名称列表 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
Header1.DestroyPdu(PduName=['pdu1'])
Header1.DestroyPdu(PduName=['pdu1', 'pdu2'])
```


**作者**: wanglin 43730
**日期**: 2022-10-07

---

### 10. CreateICMPv6Pkt

**方法功能**: 创建ICMPv6报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PduName | str | ✅ | 报头对象名称 | - |
| IcmpType | str | ✅ | ICMPv6包类型 | - |

**IcmpType枚举值**:
- Icmpv6DestUnreach
- Icmpv6EchoReply
- Icmpv6EchoRequest
- Icmpv6PacketTooBig
- Icmpv6ParameterProblem
- Icmpv6TimeExceeded

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# ICMPv6 Echo Request (Ping6)
Header1.CreateICMPv6Pkt(
    PduName='pdu1',
    IcmpType="Icmpv6EchoRequest"
)

# ICMPv6 Destination Unreachable
Header1.CreateICMPv6Pkt(
    PduName='pdu1',
    IcmpType="Icmpv6DestUnreach"
)
```


**作者**: wanglin 43730
**日期**: 2023-09-21

---

## 使用说明

### Stream模块概述

Stream模块是TestMaster用于创建定制化流量的核心模块,包含3个类:

1. **STMStreamBlock**: 流的基础类,提供PDU管理和IPv4选项功能
2. **HeaderCreator**: 报文头创建器,支持L2-L4层各种协议头
3. **PacketBuilder**: 完整报文构建器,创建完整的应用层协议报文

### 基本使用流程

1. **创建流对象**: 通过Port.CreateStream()创建
2. **添加报文头**: 使用HeaderCreator创建各种协议头
3. **添加PDU**: 使用AddPdu将PDU添加到流
4. **定制化配置**: 配置地址变化、协议选项等
5. **发送流量**: 使用Traffic控制流量的发送和停止

### 典型应用场景

#### 场景1: 创建基本IPv4/TCP流量

```python
# 1. 创建以太网头
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01"
)

# 2. 创建IPv4头
Header1.CreateIPV4Header(
    PduName="pdu1",
    sourceIpAddr="10.1.1.1",
    destIpAddr="20.1.1.1"
)

# 3. 创建TCP头
Header1.CreateTCPHeader(
    PduName="pdu1",
    sourcePort="2000",
    destPort="80"
)

# 4. 添加到流
stream1.AddPdu(PduName="pdu1")
```

#### 场景2: 创建带VLAN的IPv6/UDP流量

```python
# 1. 创建以太网头
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01"
)

# 2. 创建VLAN头
Header1.CreateVlanHeader(
    PduName="pdu1",
    vlanID=100,
    Stack=0
)

# 3. 创建IPv6头
Header1.CreateIPV6Header(
    PduName="pdu1",
    SourceAddress="2000::1",
    DestinationAddress="2001::1"
)

# 4. 创建UDP头
Header1.CreateUDPHeader(
    PduName="pdu1",
    sourcePort="2000",
    destPort="3000"
)
```

#### 场景3: 创建MPLS流量

```python
# 1. 以太网头
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01",
    EthType="0x8847"  # MPLS unicast
)

# 2. MPLS标签栈(两层)
Header1.CreateMPLSHeader(
    PduName="pdu1",
    label=100,
    exp=3,
    TTL=64,
    bottomOfStack=0  # 不是最后一个标签
)

Header1.CreateMPLSHeader(
    PduName="pdu1",
    label=200,
    exp=3,
    TTL=64,
    bottomOfStack=1  # 最后一个标签
)

# 3. IPv4头
Header1.CreateIPV4Header(
    PduName="pdu1",
    sourceIpAddr="10.1.1.1",
    destIpAddr="20.1.1.1"
)
```

#### 场景4: 创建带IP选项的IPv4流量

```python
# 1. IPv4头
Header1.CreateIPV4Header(
    PduName="pdu1",
    sourceIpAddr="10.1.1.1",
    destIpAddr="20.1.1.1"
)

# 2. 添加IPv4选项
stream1.AddIpv4HeaderOption_RouterAlert(
    optclass=0,
    option=20,
    length=4,
    routeralert=0
)

# 3. 添加选项结束标记
stream1.AddIpv4HeaderOption_EndOfOptions(
    optclass=0,
    option=0,
    length=1
)
```

#### 场景5: 创建完整应用层报文

```python
# 创建ARP报文
packet1.CreateArpPkt(
    PduName="arp_request",
    operation="request",
    sourceProtocolAddr="10.1.1.1",
    destProtocolAddr="10.1.1.2",
    sourceHardwareAddr="00:00:00:00:00:01"
)

# 创建ICMP Echo Request
Header1.CreateICMPPkt(
    PduName='icmp_ping',
    IcmpType=8,
    Identifier=12345,
    SequNum=1
)

# 创建IGMPv3 Report
packet1.CreateIGMPPkt(
    PduName="igmp_report",
    ProtocolVer="IGMPv3",
    Type="MembershipReport",
    GroupAddr="239.0.0.1",
    SrcIpList=["192.168.1.1", "192.168.1.2"],
    RecordType="MODE_IS_INCLUDE"
)
```

#### 场景6: 创建DHCP报文

```python
# DHCPv4 Discover
Header1.CreateDHCPPkt(
    PduName='dhcp_discover',
    op='discover',
    ClientHwAddr='00:00:01:00:00:02'
)

# DHCPv6 Solicit
Header1.CreateDHCPv6Pkt(
    PduName='dhcpv6_solicit',
    op='solicit',
    transactionid=12345
)
```

### 地址变化模式

所有地址类参数都支持变化模式:

```python
# 固定模式(fixed)
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01",
    saRepeatCounter="fixed"
)

# 递增模式(increment)
Header1.CreateIPV4Header(
    PduName="pdu1",
    sourceIpAddr="10.1.1.1",
    sourceIpAddrMode="increment",
    sourceIpAddrRepeatCount=100,
    sourceIpAddrStep="0.0.0.1"
)

# 递减模式(decrement)
Header1.CreateIPV4Header(
    PduName="pdu1",
    destIpAddr="20.1.1.100",
    destIpAddrMode="decrement",
    destIpAddrRepeatCount=100,
    destIpAddrStep="0.0.0.1"
)

# 列表模式(list)
Header1.CreateEthHeader(
    PduName="pdu1",
    DA="00-00-00-00-00-02",
    SA="00-00-00-00-00-01",
    SALIST=["00-00-00-00-00-01", "00-00-00-00-00-02", "00-00-00-00-00-03"]
)

# 随机模式(random)
Header1.CreateIPV6Header(
    PduName="pdu1",
    SourceAddress="2000::1",
    SourceAddressMode="random",
    SourceAddressCount=100
)
```

### VLAN配置

单层和双层VLAN(QinQ):

```python
# 单层VLAN
Header1.CreateVlanHeader(
    PduName="pdu1",
    vlanID=100,
    userPriority=1,
    Stack=0
)

# 双层VLAN(QinQ)
Header1.CreateVlanHeader(
    PduName="pdu1",
    vlanID=100,  # 内层VLAN
    Stack=0
)
Header1.CreateVlanHeader(
    PduName="pdu1",
    vlanID=200,  # 外层VLAN
    protocolTagId="0x8100",
    Stack=1
)
```

### IPv6扩展头

```python
# IPv6路由头
Header1.CreateIPV6RoutingHeader(
    PduName="pdu1",
    RoutingType=0,
    RoutesList=['1::1', '2::2', '3::3']
)

# IPv6分片头
Header1.CreateIPV6FragmentHeader(
    PduName="pdu1",
    Offset=0,
    M=1  # 还有更多分片
)
```

### MPLS标签栈

```python
# 三层MPLS标签
Header1.CreateMPLSHeader(
    PduName="pdu1",
    label=100,
    bottomOfStack=0  # 继续有标签
)
Header1.CreateMPLSHeader(
    PduName="pdu1",
    label=200,
    bottomOfStack=0
)
Header1.CreateMPLSHeader(
    PduName="pdu1",
    label=300,
    bottomOfStack=1  # 最后一个标签
)
```

---

## 注意事项

1. **PduName必须唯一**: 同一个流中所有PDU的名称必须唯一
2. **报文头顺序**: 添加报文头的顺序必须符合协议栈顺序(以太网→VLAN→MPLS→IP→传输层→应用层)
3. **地址变化模式**:
   - fixed: 固定值
   - increment: 递增
   - decrement: 递减
   - list: 列表枚举
   - random: 随机值
4. **VLAN Stack参数**:
   - 0: 第一层VLAN(最靠近以太网头)
   - 1: 第二层VLAN
   - 2: 第三层VLAN
   - 3: 第四层VLAN
5. **IPv4选项**: 必须按顺序添加,最后必须添加EndOfOptions
6. **MPLS bottomOfStack**:
   - 0: 不是最后一个标签
   - 1: 是最后一个标签(必须)
7. **ICMP类型**: 支持关键字和数字两种形式
8. **DHCP op参数**: 区分大小写,必须使用小写
9. **IPv6地址**: 必须使用完整的IPv6地址格式
10. **PDU销毁**: 使用DestroyPdu删除不需要的PDU

---

## 协议栈参考

### L2层协议头顺序

```
Ethernet → VLAN(可选) → MPLS(可选) → L3层
```

### L3层协议头顺序

```
IPv4/IPv6 → IPv4选项(可选) → IPv6扩展头(可选) → L4层
```

### L4层协议头

```
TCP/UDP → 应用层数据
```

### 典型协议栈组合

1. **基本IPv4/TCP**: Ethernet → IPv4 → TCP
2. **VLAN + IPv4/UDP**: Ethernet → VLAN → IPv4 → UDP
3. **MPLS + IPv4**: Ethernet → MPLS → IPv4 → TCP
4. **QinQ + IPv6**: Ethernet → VLAN → VLAN → IPv6 → UDP
5. **MPLS + QinQ + IPv4**: Ethernet → VLAN → VLAN → MPLS → MPLS → IPv4 → TCP

---

## 常见问题排查

1. **报文无法发送**:
   - 检查PduName是否唯一
   - 确认报文头顺序正确
   - 验证必选参数都已填写

2. **地址变化不生效**:
   - 检查变化模式是否正确(fixed/increment/decrement/list/random)
   - 确认变化步长合理
   - 验证变化数量设置正确

3. **VLAN配置错误**:
   - 检查Stack参数(0-3)
   - 确认protocolTagId(8100/9100等)
   - 验证VLAN ID范围(1-4094)

4. **IPv4选项错误**:
   - 确认选项按顺序添加
   - 最后必须添加EndOfOptions
   - 检查option值(16进制)

5. **MPLS标签栈错误**:
   - 最后一个标签的bottomOfStack必须为1
   - 其他标签的bottomOfStack必须为0
   - 检查label范围(0-1048575)

6. **ICMP/ICMPv6错误**:
   - 验证IcmpType值
   - 检查Code范围(0-255)
   - 确认Identifier和SequNum合理

---

**文档版本**: 1.0
**最后更新**: 2025-01-15
**维护人员**: zhouyuanhui(24755), wanglin(43730), liuxia(18695), xuekunwei(31941)
