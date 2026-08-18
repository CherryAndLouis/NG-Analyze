---
tags: [test-automation, testmaster, hlapi, ospfv3]
keywords: [OSPFv3, ospfv3_session, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.ospfv3.ospfv3_session
category: HLAPI接口
source: 测试仪源文档
---

# OSPFv3 (ospfv3_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.ospfv3.ospfv3_session`
**基类**: `STMAutoNode`
**描述**: OSPFv3路由器类,用于模拟OSPFv3路由协议行为(OSPF for IPv6),支持IPv6、BFD快速检测、拓扑网格等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | Ospfv3SetSession | 配置OSPFv3 Router属性 |
| 2 | Ospfv3Enable | 启动OSPFv3 Router |
| 3 | Ospfv3Disable | 停止OSPFv3 Router |
| 4 | Ospfv3CreateTopRouter | 创建OSPF Router拓扑 |
| 5 | Ospfv3CreateTopRouterLink | 创建OSPF Router拓扑链路 |
| 6 | Ospfv3CreateTopExternalPrefixRouteBlock | 创建OSPFv3外部路由块 |
| 7 | Ospfv3DeleteTopExternalPrefixRouteBlock | 删除OSPFv3外部路由块 |
| 8 | Ospfv3CreateTopInterAreaPrefixRouteBlock | 创建OSPFv3区域间路由块 |
| 9 | Ospfv3CreateTopIntraAreaPrefixRouteBlock | 创建OSPFv3区域内路由块 |
| 10 | Ospfv3CreateTopGrid | 创建OSPFv3 Grid拓扑 |
| 11 | Ospfv3CreateAsExtLsa | 创建AS External LSA |
| 12 | Ospfv3CreateNssaLsa | 创建NSSA LSA |
| 13 | CreateBfdSession | 添加BFD协议配置 |
| 14 | BfdDeleteRouteBlock | 删除BFD协议配置 |
| 15 | BfdGetRouteBlock | 获取BFD协议配置 |
| 16 | BfdSetRouteBlock | 修改BFD协议配置 |
| 17 | BfdCreateIndependentSession | 创建独立BFD会话 |
| 18 | BfdGetIndependentSession | 获取独立BFD会话配置 |
| 19 | BfdEditIndependentSession | 修改独立BFD会话配置 |
| 20 | BfdDeleteIndependentSession | 删除独立BFD会话 |
| 21 | Bfd_Start | 启动deviceblock的BFD协议 |
| 22 | Bfd_Stop | 停止deviceblock的BFD协议 |

---

## 方法详细说明

### 1. Ospfv3SetSession

**方法功能**: 配置OSPFv3 Router的相关属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RouterID | str | ⚪ | Tester自身的Router ID | - |
| networktype | str | ✅ | 连接模式:BroadCast/native/p2p | - |
| ipaddr | str | ✅ | 仿真的OSPFv3 Router接口IPv6地址 | - |
| localmac | str | ⚪ | 本地MAC地址,Router>1时递增 | - |
| sutipaddress | str | ⚪ | 仿真的OSPFv3 Router接口地址网关 | - |
| InstanceID | str | ⚪ | 实例ID | - |
| VlanType1 | str | ⚪ | 一层VLAN类型:0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型:0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| options | hex | ⚪ | 16进制数 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
ospfv3Router2.Ospfv3SetSession(
    ipaddr="1001::1",
    SutIpAddress="1001::2",
    networktype="broadcast"
)

# 指定RouterID
ospfv3Router2.Ospfv3SetSession(
    ipaddr="2001:db8::1",
    SutIpAddress="2001:db8::2",
    networktype="p2p",
    RouterID="1.1.1.1",
    InstanceID="0"
)

# VLAN配置
ospfv3Router2.Ospfv3SetSession(
    ipaddr="2001:db8::1",
    networktype="broadcast",
    VlanType1="0x8100",
    VlanId1=100
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-06

---

### 2. Ospfv3Enable

**方法功能**: 启动OSPFv3 Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router1.Ospfv3Enable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-06

---

### 3. Ospfv3Disable

**方法功能**: 停止OSPFv3 Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router1.Ospfv3Disable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-06

---

### 4. Ospfv3CreateTopRouter

**方法功能**: 创建OSPF Router拓扑

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RouterName | str | ✅ | 仿真路由器的名称 | - |
| RouterTypeValue | str | ⚪ | 仿真路由器的类型:ABR(B)或ASBR(E) | - |
| RouterLsaName | str | ⚪ | 仿真路由器LSA的名字 | - |
| RouterID | str | ⚪ | 仿真路由器的标识(如:1.5.1.1) | - |
| flagadvertise | int | ⚪ | 是否通告 | 1 |
| Options | hex | ⚪ | LSA的options | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router2.Ospfv3CreateTopRouter(
    RouterTypeValue="EBIT",
    RouterLsaName="RouterLsa11",
    RouterName="ospfv3Rtr2"
)

# ABR路由器
ospfv3Router2.Ospfv3CreateTopRouter(
    RouterName="abr1",
    RouterTypeValue="B",
    RouterID="1.1.1.1"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-06

---

### 5. Ospfv3CreateTopRouterLink

**方法功能**: 创建OSPF Router拓扑链路

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RouterName | str | ✅ | 仿真路由器的名称 | - |
| linkName | str | ✅ | 链路名字 | - |
| NeighborRouterID | str | ✅ | 邻居RouterID | - |
| LinkName | str | ⚪ | 链路名字 | - |
| LinkType | str | ⚪ | 链路类型 | - |
| LinkInterfaceId | str | ⚪ | 接口IPv6地址 | - |
| NeighborInterfaceID | str | ⚪ | 邻居接口IPv6地址 | - |
| NeighborRouterID | str | ⚪ | 邻居的RouterID | - |
| LinkMetric | int | ⚪ | 链路metric值 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router2.Ospfv3CreateTopRouterLink(
    RouterName="sanem",
    LinkName="link1",
    NeighborInterfaceID="0.0.0.3"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-06

---

### 6. Ospfv3CreateTopExternalPrefixRouteBlock

**方法功能**: 创建OSPFv3外部路由块

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 路由块名称 | - |
| StartingAddress | str | ✅ | IPv6地址 | - |
| prefix | str | ⚪ | 前缀长度 | - |
| number | int | ⚪ | 数目 | - |
| advertisingrouterid | str | ⚪ | Router ID | - |
| metrictype | str | ⚪ | link metric类型 | - |
| Metric | str | ⚪ | link metric值 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router2.Ospfv3CreateTopExternalPrefixRouteBlock(
    BlockName="block2",
    StartingAddress="2001:2::1",
    prefix=64,
    number=100,
    AdvertisingRouterId="11.0.0.2",
    metric=2,
    metrictype=True
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-06

---

### 7. Ospfv3DeleteTopExternalPrefixRouteBlock

**方法功能**: 删除指定的OSPF Router ExternalPool

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| blockname | str | ✅ | 路由块名称 | - |

**出口参数**: 无

**Python示例**:
```python
ospfv3Router1.Ospfv3DeleteTopExternalPrefixRouteBlock(blockname="Router1")
```

**作者**: xuekunwei 31941
**日期**: 2024-10-22

---

### 8. Ospfv3CreateTopInterAreaPrefixRouteBlock

**方法功能**: 创建OSPFv3区域间路由块(Type 3 Inter-Area Prefix LSA)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 路由块名称 | - |
| StartingAddress | str | ✅ | IPv6地址 | - |
| prefix | str | ⚪ | 前缀长度 | - |
| number | int | ⚪ | 数目 | - |
| advertisingrouterid | str | ⚪ | Router ID | - |
| metrictype | str | ⚪ | link metric类型 | - |
| Metric | str | ⚪ | link metric值 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router2.Ospfv3CreateTopInterAreaPrefixRouteBlock(
    blockname="block2",
    StartingAddress="2001:2::1",
    prefix=64,
    number=100,
    AdvertisingRouterId="11.0.0.2",
    metric=2,
    metrictype=True
)
```

**作者**: wanglin ys43730
**日期**: 2024-02-19

---

### 9. Ospfv3CreateTopIntraAreaPrefixRouteBlock

**方法功能**: 创建intra_area_prefix_lsa(Type 8 Intra-Area Prefix LSA)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| blockname | str | ✅ | 路由块名称 | - |
| lsaname | str | ✅ | LSA名称 | - |
| flagadvertise | int | ⚪ | 是否通告 | - |
| startingaddress | str | ✅ | 起始网络前缀(IPv6) | - |
| prefix | int | ✅ | 地址前缀长度 | - |
| number | int | ✅ | LSA块中的网络前缀数量 | - |
| modifier | int | ⚪ | LSA块中网络前缀的增量 | - |
| flagtrafficdest | int | ⚪ | 流量目标标志 | - |
| active | bool | ⚪ | 是否激活 | - |
| advertisingrouterid | str | ⚪ | 通告Router LSAs的仿真路由器Router ID | - |
| flagpbit | ⚪ | P位标志 | - |
| flagnubit | ⚪ | NU位标志 | - |
| flaglabit | ⚪ | LA位标志 | - |
| metric | int | ⚪ | 通告LSA时的Cost metric | - |
| metrictype | str | ⚪ | Metric类型 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router1.Ospfv3CreateTopIntraAreaPrefixRouteBlock(
    blockname="block1",
    lsaname="lsa1",
    startingaddress="2001:db8::1",
    prefix=64,
    number=100,
    metric=10
)
```

---

### 10. Ospfv3CreateTopGrid

**方法功能**: 创建OSPFv3 Grid拓扑

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| StartingRouterID | str | ⚪ | 起始RouterID(1.1.x.y,x=行数,y=列数) | - |
| GridName | str | ✅ | OSPF Grid名称标识(要求唯一) | - |
| GridRows | int | ✅ | 模拟的OSPF Grid行数 | 1 |
| GridColumns | int | ✅ | 模拟的OSPF Grid列数 | 1 |
| StartingTeInterface | str | ⚪ | TE接口起始地址 | Auto |
| GridLinkType | str | ⚪ | GRIDLINK_PTOP_NUMBERED/PTOP_UNNUMBERED | Numbered |
| FlagTe | bool | ⚪ | 是否使能TE | FALSE |
| FlagAdvertise | bool | ⚪ | 是否通告 | TRUE |
| FlagAutoConnect | bool | ⚪ | 默认Grid(1,1)是否连到sessionRouter | TRUE |
| routeridstep | str | ⚪ | RouterID步长 | - |
| routeType | str | ⚪ | 发布的路由类型:summary/external/stub | Summary |
| routeNum | int | ⚪ | 发布的路由数目 | 0 |
| route_ipv6_start | str | ⚪ | 发布路由的起始IPv6地址 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router2.Ospfv3CreateTopGrid(
    GridName="grid1",
    GridRows=10,
    GridColumns=10
)
```

**作者**: wanglin ys43730
**日期**: 2024-04-18

---

### 11. Ospfv3CreateAsExtLsa

**方法功能**: 创建AS External LSA(Type 5)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| LsaName | str | ✅ | AS External LSA名称 | - |
| options | hex | ⚪ | 1-FF 16进制数字符串 | - |
| Metric | int | ⚪ | Metric值 | 1 |
| StartingAddress | str | ⚪ | 起始IPv6地址 | 2001::1 |
| AdvertisingRouterID | str | ⚪ | 通告路由器ID | 192.0.0.17 |
| Prefix | int | ⚪ | 前缀长度 | 64 |
| Number | int | ⚪ | 地址数量 | 1 |
| IsMetric | bool | ⚪ | 是否使用Metric | True |
| LinkStateId | int | ⚪ | 链路状态ID | - |

**出口参数**: 无

**Python示例**:
```python
ospfv3Router1.Ospfv3CreateAsExtLsa(
    LsaName="lsa1",
    options="1",
    Metric=2,
    StartingAddress="2016::2",
    AdvertisingRouterID="1.1.1.1",
    Prefix=64,
    Number=100,
    IsMetric=True
)
```

**作者**: wanglin 43730
**日期**: 2025-08-15

---

### 12. Ospfv3CreateNssaLsa

**方法功能**: 创建NSSA LSA(Type 7)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| LsaName | str | ✅ | NSSA LSA名称 | - |
| options | hex | ⚪ | 1-FF 16进制数字符串 | - |
| Metric | int | ⚪ | Metric值 | 1 |
| StartIpv6Prefix | str | ⚪ | 起始IPv6前缀 | 2001::1 |
| EndIpv6Prefix | str | ⚪ | 结束IPv6前缀 | - |
| ReferlsType | str | ⚪ | 参考LSA类型 | 0 |
| RouteTag | int | ⚪ | 路由标签(0-4294967295) | - |
| Ipv4ForwardAddress | str | ⚪ | IPv4转发地址 | - |
| Ipv6ForwardAddress | str | ⚪ | IPv6转发地址 | - |
| AdverRouter | str | ⚪ | 通告路由器 | 192.0.0.17 |
| PrefixLen | int | ⚪ | 前缀长度 | 64 |
| NumOfPriFix | int | ⚪ | 前缀数量 | 1 |
| IsMetric | bool | ⚪ | 是否使用Metric | True |
| LinkStateId | int | ⚪ | 链路状态ID | - |

**出口参数**: 无

**Python示例**:
```python
ospfv3Router1.Ospfv3CreateNssaLsa(
    LsaName="lsa1",
    options="1",
    Metric=2,
    StartIpv6Prefix="2016::2",
    AdverRouter="1.1.1.1",
    PrefixLen=64,
    NumOfPriFix=100,
    IsMetric=True
)
```

**作者**: wanglin 43730
**日期**: 2025-08-15

---

### 13. CreateBfdSession

**方法功能**: 在指定DeviceBlock上添加BFD协议配置

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router.CreateBfdSession()
# 或在创建Router时启用
port.CreateRouter(Ospf_Bfd_enable=True)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 14. BfdDeleteRouteBlock

**方法功能**: 删除指定DeviceBlock的BFD协议配置

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router.BfdDeleteRouteBlock()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 15. BfdGetRouteBlock

**方法功能**: 获取指定DeviceBlock的BFD协议配置

**入口参数**: 无

**出口参数**: 成功返回rp_info_data,失败返回False

**Python示例**:
```python
bfd_config = ospfv3Router.BfdGetRouteBlock()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 16. BfdSetRouteBlock

**方法功能**: 修改指定DeviceBlock的BFD协议配置

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| enable_sbfd | bool | ⚪ | 启用SBFD | False |
| timeintervalunits | str | ⚪ | 时间间隔单位:milliseconds/microseconds | 0 |
| transmit_interval | int | ⚪ | 传输BFD控制包的最小间隔(毫秒) | 50 |
| receive_interval | int | ⚪ | 接收BFD控制包的期望最小间隔(毫秒) | 50 |
| echo_receive_interval | int | ⚪ | 接收BFD Echo包的最小间隔(毫秒) | 0 |
| detect_multiplier | int | ⚪ | 检测时间的检测倍数 | 3 |
| routerrole | str | ⚪ | 路由器角色:Passive/Active | Active |
| scalemode | str | ⚪ | 缩放模式:Normal/No_Results/With_Rx_Results | Normal |
| authentication | str | ⚪ | 认证类型:none/md5/simple | none |
| password | str | ⚪ | 会话密码 | TestMaster |
| md5key | int | ⚪ | 密钥ID | 1 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router.BfdSetRouteBlock(routerrole='active', transmit_interval=100)
```

---

### 17. BfdCreateIndependentSession

**方法功能**: 在指定DeviceBlock上的BFD协议中添加独立会话

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Active | bool | ⚪ | 是否启用会话 | True |
| Number_of_sessions | int | ⚪ | 要创建的会话数 | 1 |
| Dst_addr | str | ⚪ | 目标IP地址 | 192.0.1.0 |
| Increment | str | ⚪ | 创建下一个目标地址的变化数 | 0.0.0.1 |
| Enable_my_discriminator | bool | ⚪ | 是否指定多个BFD会话的标识符 | True |
| My_discriminator | int | ⚪ | 标识符开始值 | 1 |
| My_discriminator_increment | int | ⚪ | 标识符变化值 | 1 |
| Session_type | str | ⚪ | 会话类型:ipv4 | ipv4 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router.BfdCreateIndependentSession(
    Number_of_sessions=10,
    Dst_addr='192.168.1.100'
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 18. BfdGetIndependentSession

**方法功能**: 获取指定DeviceBlock的BFD协议配置中的独立会话

**入口参数**: 无

**出口参数**: 成功返回rp_info_data,失败返回False

**Python示例**:
```python
sessions = ospfv3Router.BfdGetIndependentSession()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 19. BfdEditIndependentSession

**方法功能**: 修改指定DeviceBlock的BFD协议配置中的独立会话

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Session_Id | str | ✅ | 指定IndependentSession的ID(示例:386B5) | - |
| Active | bool | ⚪ | 是否启用会话 | - |
| Number_of_sessions | int | ⚪ | 创建的会话数 | - |
| Dst_addr | str | ⚪ | 目标IP地址 | - |
| Increment | str | ⚪ | 创建下一个目标地址的变化数 | - |
| Enable_my_discriminator | bool | ⚪ | 是否指定多个BFD会话的标识符 | - |
| My_discriminator | int | ⚪ | 标识符开始值 | - |
| My_discriminator_increment | int | ⚪ | 标识符变化值 | - |
| Session_type | str | ⚪ | 路由类型:ipv4 | - |

**出口参数**: 成功返回True,失败/Session_Id不存在返回False

**Python示例**:
```python
ospfv3Router.BfdEditIndependentSession(
    Session_Id='123456',
    Dst_addr='192.168.1.100'
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 20. BfdDeleteIndependentSession

**方法功能**: 删除指定DeviceBlock上BFD协议配置中的独立会话

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Session_Id | str | ⚪ | 指定删除IndependentSession的ID(不指定则删除全部) | - |

**出口参数**: 成功返回True,失败/Session_Id不存在返回False

**Python示例**:
```python
ospfv3Router.BfdDeleteIndependentSession(Session_Id='123456')
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 21. Bfd_Start

**方法功能**: 启动deviceblock的BFD协议

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router.Bfd_Start()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

### 22. Bfd_Stop

**方法功能**: 停止deviceblock的BFD协议

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv3Router.Bfd_Stop()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

## 使用说明

### OSPFv3协议概述

OSPFv3是OSPF协议的IPv6版本,定义在RFC 5340中。相比OSPFv2,OSPFv3进行了以下改进:

1. **地址分离**: 地址信息从LSA中分离,使用独立的Link LSA
2. **简化LSA**: 减少了LSA类型,从11种减少到7种
3. **更好的扩展性**: 支持多个实例(Instance ID)
4. **IPsec认证**: 使用IPsec替代OSPFv2的内置认证

### OSPFv3 LSA类型

1. **Type 1**: Router LSA - 路由器LSA
2. **Type 2**: Network LSA - 网络LSA
3. **Type 3**: Inter-Area Prefix LSA - 区域间前缀LSA
4. **Type 4**: Inter-Area Router LSA - 区域间路由器LSA
5. **Type 5**: AS External LSA - AS外部LSA
6. **Type 7**: NSSA LSA - NSSA区域LSA
8. **Type 8**: Link LSA - 链路LSA

### 基本使用流程

1. **创建OSPFv3 Router**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用Ospfv3SetSession配置OSPFv3参数
3. **创建LSA**: 使用Ospfv3CreateAsExtLsa等创建LSA
4. **使能Router**: 使用Ospfv3Enable()使能OSPFv3
5. **停止Router**: 使用Ospfv3Disable()停止OSPFv3

### 网络类型配置

```python
# Broadcast网络
ospfv3Router2.Ospfv3SetSession(
    ipaddr="1001::1",
    SutIpAddress="1001::2",
    networktype="broadcast"
)

# Point-to-Point网络
ospfv3Router2.Ospfv3SetSession(
    ipaddr="2001:db8::1",
    SutIpAddress="2001:db8::2",
    networktype="p2p"
)

# Native模式
ospfv3Router2.Ospfv3SetSession(
    ipaddr="2001:db8::1",
    SutIpAddress="2001:db8::2",
    networktype="native"
)
```

### LSA创建

```python
# 创建AS External LSA (Type 5)
ospfv3Router1.Ospfv3CreateAsExtLsa(
    LsaName="lsa1",
    options="1",
    Metric=2,
    StartingAddress="2016::2",
    AdvertisingRouterID="1.1.1.1",
    Prefix=64,
    Number=100,
    IsMetric=True
)

# 创建NSSA LSA (Type 7)
ospfv3Router1.Ospfv3CreateNssaLsa(
    LsaName="nssa1",
    options="1",
    Metric=2,
    StartIpv6Prefix="2016::2",
    AdverRouter="1.1.1.1",
    PrefixLen=64,
    NumOfPriFix=100,
    IsMetric=True
)
```

### 路由块创建

```python
# 外部路由块
ospfv3Router2.Ospfv3CreateTopExternalPrefixRouteBlock(
    BlockName="block2",
    StartingAddress="2001:2::1",
    prefix=64,
    number=100,
    AdvertisingRouterId="11.0.0.2",
    metric=2,
    metrictype=True
)

# 区域间路由块
ospfv3Router2.Ospfv3CreateTopInterAreaPrefixRouteBlock(
    blockname="block2",
    StartingAddress="2001:2::1",
    prefix=64,
    number=100,
    AdvertisingRouterId="11.0.0.2",
    metric=2,
    metrictype=True
)

# 区域内路由块
ospfv3Router1.Ospfv3CreateTopIntraAreaPrefixRouteBlock(
    blockname="block1",
    lsaname="lsa1",
    startingaddress="2001:db8::1",
    prefix=64,
    number=100,
    metric=10
)
```

### 拓扑网格配置

```python
ospfv3Router2.Ospfv3CreateTopGrid(
    GridName="grid1",
    GridRows=10,
    GridColumns=10,
    StartingRouterID="1.1.1.1",
    FlagTe=True,
    routeType="summary",
    routeNum=100,
    route_ipv6_start="2001:db8::1"
)
```

### VLAN支持

```python
# 单层VLAN
ospfv3Router2.Ospfv3SetSession(
    ipaddr="2001:db8::1",
    networktype="broadcast",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN(QinQ)
ospfv3Router2.Ospfv3SetSession(
    ipaddr="2001:db8::1",
    networktype="broadcast",
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)
```

### BFD快速检测

```python
# 创建BFD会话
ospfv3Router.CreateBfdSession()

# 配置BFD参数
ospfv3Router.BfdSetRouteBlock(
    routerrole='active',
    transmit_interval=100,
    receive_interval=100,
    detect_multiplier=3
)

# 启动BFD
ospfv3Router.Bfd_Start()
```

### 实例配置

```python
ospfv3Router2.Ospfv3SetSession(
    ipaddr="2001:db8::1",
    networktype="broadcast",
    InstanceID="0",
    RouterID="1.1.1.1"
)
```

---

## 注意事项

1. **IPv6地址**: 所有地址参数必须使用IPv6格式
2. **RouterID**: 在整个OSPFv3域内必须唯一
3. **InstanceID**: 用于区分同一链路上的多个OSPFv3实例
4. **networktype**:
   - BroadCast: 用于广播网络(如以太网)
   - p2p: 用于点对点网络
   - native: 原生模式
5. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
6. **BFD配置**: 使用BFD可以实现毫秒级故障检测
7. **LSA类型**: OSPFv3使用Type 3/5/7/8等LSA类型
8. **ApplyFlag**: Ospfv3Enable和Ospfv3Disable支持ApplyFlag参数
9. **MetricType**: Type 1或Type 2外部路由
10. **链路本地地址**: OSPFv3使用链路本地地址(FF80::/10)

---

## OSPFv2与OSPFv3对比

| 特性 | OSPFv2 | OSPFv3 |
|-----|-------|-------|
| 协议 | IPv4 | IPv6 |
| LSA类型 | 11种 | 7种 |
| 认证 | 内置认证(MD5/Simple) | IPsec认证 |
| 地址携带 | 在LSA中 | 分离在Link LSA中 |
| 链路本地地址 | 不支持 | 支持 |
| 实例支持 | 单实例 | 多实例(Instance ID) |
| 扩展性 | 较好 | 更好 |

---

## OSPFv3区域类型

1. **常规区域(Regular Area)**: 可以接收Type 3/4/5 LSA
2. **骨干区域(Backbone Area)**: 必须是Area 0,连接所有其他区域
3. **末梢区域(Stub Area)**: 不接收Type 5 LSA
4. **完全末梢区域(Totally Stub Area)**: 不接收Type 3/5 LSA
5. **NSSA区域(Not-So-Stubby Area)**: 可以接收Type 7 LSA,不接收Type 5 LSA

---

## 常见问题排查

1. **邻居无法建立**:
   - 检查IPv6地址配置
   - 确认InstanceID匹配
   - 验证networktype配置
   - 检查MTU设置

2. **路由无法学习**:
   - 确认LSA已创建并通告
   - 检查FlagAdvertise标志
   - 验证区域类型配置

3. **BFD会话失败**:
   - 检查transmit_interval和receive_interval配置
   - 确认detect_multiplier设置合理
   - 验证目标IPv6地址可达性

4. **多实例配置**:
   - 确保Instance ID唯一
   - 检查每个实例的配置独立

---

**文档版本**: 1.0
**最后更新**: 2025-08-15
**维护人员**: jiangxue(19310), wanglin(ys43730/43730), xiehaijun(xys48878), xuekunwei(31941)
