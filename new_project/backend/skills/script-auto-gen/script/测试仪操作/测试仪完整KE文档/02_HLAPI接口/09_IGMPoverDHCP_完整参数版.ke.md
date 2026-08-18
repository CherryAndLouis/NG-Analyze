---
tags: [test-automation, testmaster, hlapi, igmpoverdhcp]
keywords: [IGMPoverDHCP, igmpoverdhcp, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.igmpoverdhcp.igmpoverdhcp
category: HLAPI接口
source: 测试仪源文档
---

# IGMPoverDHCP (igmpoverdhcp) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.igmpoverdhcp.igmpoverdhcp`
**基类**: `STMAutoNode`
**描述**: IGMP over DHCP组合类,用于模拟通过DHCP获取IP地址的IGMP主机,集成DHCP客户端和IGMP主机功能

## 方法列表

| 序号 | 方法名 | 功能描述 | 类别 |
|-----|--------|---------|------|
| 1 | SetSession | 配置IGMPoDHCP Router参数 | 组合 |
| 2 | Enable | 使能IGMPoDHCP仿真功能 | 组合 |
| 3 | Disable | 关闭IGMPoDHCP仿真功能 | 组合 |
| 4 | DhcpSetSession | 配置DHCP部分参数 | DHCP |
| 5 | DhcpBind | DHCP客户端绑定 | DHCP |
| 6 | DhcpRelease | 释放DHCP地址 | DHCP |
| 7 | DhcpRenew | 续租DHCP地址 | DHCP |
| 8 | DhcpAbort | 中止DHCP会话 | DHCP |
| 9 | IgmpSetSession | 配置IGMP部分参数 | IGMP |
| 10 | IgmpCreateGroupPool | 创建IGMP组播组 | IGMP |
| 11 | IgmpDeleteGroupPool | 删除IGMP组播组 | IGMP |
| 12 | IgmpSendReport | 发送IGMP Join报文 | IGMP |
| 13 | IgmpSendLeave | 发送IGMP Leave报文 | IGMP |
| 14 | IgmpRetrieveRouterStats | 获取IGMP统计信息 | IGMP |
| 15 | SendArpRequest | 发送ARP请求 | 网络 |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置IGMPoDHCP Router的总体参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | 模拟的主机数量 | - |
| LocalMac | str | ✅ | 本地MAC地址,多主机时递增 | - |
| LocalMacModifier | str | ⚪ | MAC地址变化步长 | - |
| flagbroadcast | int | ⚪ | 广播标记 | - |
| autoretrynum | int | ⚪ | 重试次数 | - |
| flagrelayagentoption | bool | ⚪ | Relay代理选项标记 | - |
| connectrate | int | ⚪ | 上线速率 | - |
| disconnectrate | int | ⚪ | 下线速率 | - |
| PoolName | str | ⚪ | 地址池名称 | - |
| Active | bool | ⚪ | 是否激活仿真功能 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| FlagGateway | bool | ⚪ | 是否配置网关地址 | - |
| Ipv4Gateway | str | ⚪ | IPv4网关地址 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.SetSession(
    Count=1000,
    LocalMac="00:01:00:01:00:01",
    PoolName="pool1"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 2. Enable

**方法功能**: 使能IGMPoDHCP仿真功能

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.Enable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-29

---

### 3. Disable

**方法功能**: 关闭IGMPoDHCP仿真功能

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.Disable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-29

---

### 4. DhcpSetSession

**方法功能**: 配置DHCP部分参数

**入口参数**: 参考DHCP类SetSession方法的参数

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | 模拟的主机数量 | - |
| PoolName | str | ✅ | 地址池名称 | - |
| LocalMac | str | ✅ | 本地MAC地址 | - |
| LocalMacModifier | str | ⚪ | MAC地址变化步长 | - |
| TesterIpAddr | str | ⚪ | 测试仪IPv4地址 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| Encapsulation | str | ⚪ | 封装类型: EthernetII, SNAP, NAP | - |
| Active | bool | ⚪ | 是否激活 | - |
| vlan1IdRepeatCnt | int | ⚪ | 一层VLAN ID重复次数 | - |
| vlan1IdRecycleCnt | int | ⚪ | 一层VLAN ID循环次数 | - |
| vlan2IdRepeatCnt | int | ⚪ | 二层VLAN ID重复次数 | - |
| vlan2IdRecycleCnt | int | ⚪ | 二层VLAN ID循环次数 | - |
| FlagGateway | bool | ⚪ | 是否配置网关地址 | - |
| Ipv4Gateway | str | ⚪ | IPv4网关地址 | - |
| FlagBroadcast | int | ⚪ | 广播标识: 1=广播, 0=单播 | - |
| AutoRetryNum | int | ⚪ | 最大尝试建立连接次数 | - |
| FlagRelayAgentOption | bool | ⚪ | 是否使用DHCP Relay Agent | - |
| EnableRouterOption | bool | ⚪ | 是否使能Router Option | - |
| CircuitId | str | ⚪ | Circuit ID字符串 | - |
| RemoteId | str | ⚪ | Remote ID字符串 | - |
| DiscoveryOptionType | list | ⚪ | Discovery Option类型列表 | - |
| DiscoveryOptionValue | list | ⚪ | Discovery Option值列表 | - |
| StringIsHex | bool | ⚪ | Option是否为16进制 | False |
| RequestOptionType | str | ⚪ | Request Option类型 | - |
| RequestOptionValue | str | ⚪ | Request Option值 | - |
| ConnectRate | int | ⚪ | 连接速率 | - |
| DisConnectRate | int | ⚪ | 断开连接速率 | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.DhcpSetSession(
    Count=1000,
    PoolName="pool1",
    AutoRetryNum=3
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 5. DhcpBind

**方法功能**: DHCP客户端绑定(获取IP地址)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.DhcpBind()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 6. DhcpRelease

**方法功能**: 释放DHCP地址

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| m_deviceblockid | int | ⚪ | Device ID | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.DhcpRelease()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 7. DhcpRenew

**方法功能**: 续租DHCP地址

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.DhcpRenew()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 8. DhcpAbort

**方法功能**: 中止所有活动Session的DHCP host,迫使其状态进入idle

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.DhcpAbort()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 9. IgmpSetSession

**方法功能**: 配置IGMP部分参数

**入口参数**: 参考IGMP类SetSession方法的参数

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| SrcMac | str | ✅ | 源MAC地址 | - |
| SrcMacStep | str | ⚪ | MAC地址变化步长 | - |
| Ipv4Addr | str | ✅ | Host起始IPv4地址 | - |
| Ipv4AddrGateway | str | ⚪ | 网关IPv4地址 | - |
| Ipv4AddrPrefixLen | int | ⚪ | IPv4地址前缀长度(1-32) | 24 |
| Count | int | ⚪ | Host IP/MAC地址个数 | 1 |
| Increase | int | ⚪ | IP地址增幅 | 1 |
| ProtocolType | str | ⚪ | IGMP版本: igmpv1/igmpv2/igmpv3 | igmpv2 |
| SendGroupRate | str | ⚪ | 发送组播协议报文速率(fps) | 线速 |
| Active | bool | ⚪ | IGMP Host会话是否激活 | True |
| V1RouterPresentTimeout | int | ⚪ | 收到Query与发送Report的时间间隔(毫秒) | 400 |
| ForceRobustJoin | bool | ⚪ | 第一个IGMPv1/v2 host加入时是否连续发送2个 | False |
| ForceLeave | bool | ⚪ | IGMPv2 Host离开时是否发送Leave报文 | False |
| UnsolicitedReportInterval | int | ⚪ | 发送Unsolicited Report的时间间隔(秒) | 10 |
| InsertCheckSumErrors | bool | ⚪ | 是否插入Checksum错误 | False |
| InsertLengthErrors | bool | ⚪ | 是否插入Length错误 | False |
| Ipv4DontFragment | bool | ⚪ | 报文大于MTU时是否分片 | False |
| VlanType1 | str | ⚪ | 一层VLAN类型 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.IgmpSetSession(
    Count=1000,
    ProtocolType="IGMPv2"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 10. IgmpCreateGroupPool

**方法功能**: 创建IGMP组播组

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolName | str | ✅ | IGMP Group名称(唯一) | - |
| StartIP | str | ✅ | 组播组起始IP地址 | - |
| PrefixLen | int | ⚪ | IP地址前缀长度(5-32) | - |
| GroupCnt | int | ⚪ | 组播组个数 | - |
| GroupIncrement | int | ⚪ | 组播组IP地址增幅 | - |
| FilterMode | str | ⚪ | IGMPv3源过滤模式: Include/Exclude | - |
| SrcStartIP | str | ⚪ | 起始源IP地址(IGMPv3) | - |
| SrcCnt | int | ⚪ | 源地址个数(IGMPv3) | - |
| SrcIncrement | int | ⚪ | 源IP地址增幅(IGMPv3) | - |
| SrcPrefixLen | int | ⚪ | 源IP地址前缀长度(1-32) | - |
| DeviceGroupMapping | str | ⚪ | 设备组映射 | many-to-many |
| FilteredSourcesType | str | ⚪ | 过滤源类型 | none |
| SpecificSourceAsList | bool | ⚪ | 是否使用特定源列表 | False |
| SpecificSourceList | list | ⚪ | 特定源列表 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.IgmpCreateGroupPool(
    GroupPoolName="group1",
    StartIP="225.0.0.2"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 11. IgmpDeleteGroupPool

**方法功能**: 删除IGMP组播组

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | list | ⚪ | IGMP Group名称列表,不指定则删除所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.IgmpDeleteGroupPool(GroupPoolList=["group1", "group2"])
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 12. IgmpSendReport

**方法功能**: 发送IGMP Join(组播加入)报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |
| GroupPoolList | list | ⚪ | IGMP Group名称列表,不指定默认所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.IgmpSendReport(GroupPoolList=["Group1", "Group2"])
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 13. IgmpSendLeave

**方法功能**: 发送IGMP Leave(组播离开)报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | list | ⚪ | IGMP Group名称列表,不指定默认所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.IgmpSendLeave(GroupPoolList=["Group1", "Group2"])
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 14. IgmpRetrieveRouterStats

**方法功能**: 获取IGMP统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RxFrameCount | str | ⚪ | 接收的IGMP报文数 | - |
| RxIgmpLengthErrorCount | str | ⚪ | 接收的IGMP长度错误报文数(暂不支持) | - |
| RxUnknownTypeCount | str | ⚪ | 接收的未知类型报文数(暂不支持) | - |
| TxFrameCount | str | ⚪ | 发送的IGMP报文数 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
stats = igmpodhcp1.IgmpRetrieveRouterStats()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-27

---

### 15. SendArpRequest

**方法功能**: 从测试仪表端口发送ARP请求,请求SutIp的MAC地址,并保存映射列表

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmpodhcp1.SendArpRequest()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-28

---

## 使用说明

### IGMPoverDHCP工作原理

IGMPoverDHCP是DHCP和IGMP的组合功能,模拟真实网络环境中的主机行为:

1. **DHCP阶段**: 主机通过DHCP获取IP地址
2. **IGMP阶段**: 获得IP地址后,主机加入组播组

### 基本使用流程

1. **创建IGMPoDHCP Router**: 通过Port.CreateRouter()创建
2. **配置DHCP参数**: 使用DhcpSetSession()配置DHCP
3. **配置IGMP参数**: 使用IgmpSetSession()配置IGMP
4. **创建组播组**: 使用IgmpCreateGroupPool()创建组
5. **使能Router**: 使用Enable()使能
6. **DHCP绑定**: 使用DhcpBind()获取IP地址
7. **发送ARP**: 使用SendArpRequest()解析网关MAC
8. **加入组播**: 使用IgmpSendReport()加入组播组

### 典型应用场景

```python
# 1. 配置IGMPoDHCP Router
igmpodhcp1.SetSession(
    Count=1000,
    LocalMac="00:01:00:01:00:01",
    PoolName="pool1"
)

# 2. 配置DHCP部分
igmpodhcp1.DhcpSetSession(
    Count=1000,
    PoolName="pool1",
    AutoRetryNum=3
)

# 3. 配置IGMP部分
igmpodhcp1.IgmpSetSession(
    Count=1000,
    ProtocolType="IGMPv2"
)

# 4. 创建组播组
igmpodhcp1.IgmpCreateGroupPool(
    GroupPoolName="group1",
    StartIP="225.0.0.2",
    GroupCnt=10
)

# 5. 使能并启动
igmpodhcp1.Enable()
igmpodhcp1.DhcpBind()
igmpodhcp1.SendArpRequest()

# 6. 加入组播组
igmpodhcp1.IgmpSendReport(GroupPoolList=["group1"])
```

### 方法分组

IGMPoverDHCP的方法按功能分为三组:

1. **组合控制方法**: SetSession, Enable, Disable
2. **DHCP方法**: DhcpSetSession, DhcpBind, DhcpRelease, DhcpRenew, DhcpAbort
3. **IGMP方法**: IgmpSetSession, IgmpCreateGroupPool, IgmpDeleteGroupPool, IgmpSendReport, IgmpSendLeave, IgmpRetrieveRouterStats
4. **辅助方法**: SendArpRequest

---

## 注意事项

1. **配置顺序**: 建议先配置DHCP(DhcpSetSession),再配置IGMP(IgmpSetSession)
2. **DHCP必须**: 使用前必须先通过DhcpBind()获取IP地址
3. **ARP请求**: SendArpRequest()用于解析网关MAC地址,建议在加入组播前调用
4. **组播组IP**: 必须使用D类地址(224.0.0.0-239.255.255.255)
5. **IGMP版本**: ProtocolType支持igmpv1/igmpv2/igmpv3,不区分大小写
6. **VLAN支持**: DHCP和IGMP部分都支持单层和双层VLAN
7. **PoolName**: DHCP的PoolName可用于流量配置的地址池引用
8. **Count参数**: SetSession、DhcpSetSession、IgmpSetSession的Count应保持一致
9. **ApplyFlag**: 大多数DHCP方法支持ApplyFlag参数
10. **GroupPoolList**: 可为单个Group名称字符串或Group名称列表

---

## 与单独DHCP/IGMP的区别

| 特性 | DHCP | IGMP | IGMPoverDHCP |
|-----|------|------|--------------|
| IP获取 | DHCP配置 | 手动配置 | DHCP自动获取 |
| ARP | 自动发送 | 需手动调用 | 自动发送 |
| 集成度 | 独立 | 独立 | 集成 |
| 方法前缀 | 无 | Igmp | Dhcp/Igmp |
| 配置复杂度 | 低 | 低 | 中 |
| 真实性 | 中 | 中 | 高 |

---

**文档版本**: 1.0
**最后更新**: 2022-07-29
**维护人员**: zhouyuanhui(24755)
