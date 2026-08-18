---
tags: [test-automation, testmaster, hlapi, ospf]
keywords: [OSPF, ospf_session, OSPFv2, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.ospf.ospf_session
category: HLAPI接口
source: 测试仪源文档
---

# OSPF (ospf_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.ospf.ospf_session`
**基类**: `STMAutoNode`
**描述**: OSPFv2路由器类,用于模拟OSPFv2路由协议行为,支持ABR、ASBR、路由块管理、拓扑网格、BFD快速检测等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | Ospfv2SetSession | 配置OSPFv2 Router属性 |
| 2 | Ospfv2Enable | 启动OSPF Router |
| 3 | Ospfv2Disable | 停止OSPF Router |
| 4 | Ospfv2CreateTopGrid | 创建OSPF Grid拓扑 |
| 5 | Ospfv2WithdrawRouters | 撤销OSPF拓扑路由器 |
| 6 | Ospfv2CreateTopRouter | 创建OSPF Router拓扑 |
| 7 | Ospfv2CreateTopRouterLink | 创建OSPF Router拓扑链路 |
| 8 | Ospfv2CreateTopExternalRouteBlock | 创建OSPF外部路由块 |
| 9 | Ospfv2CreateRouterLsa | 创建OSPF Router LSA |
| 10 | Ospfv2CreateRouterLsaLink | 创建Router LSA链路 |
| 11 | Ospfv2CreateSummaryLsa | 创建OSPF Summary LSA |
| 12 | Ospfv2CreateAsExtLsa | 创建OSPF AS External LSA |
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

### 1. Ospfv2SetSession

**方法功能**: 配置OSPFv2 Router的相关属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Abr | bool | ⚪ | 是否是区域边界路由器 | - |
| Asbr | bool | ⚪ | 是否是AS边界路由器 | - |
| Area | str | ⚪ | 仿真的OSPF Router所在区域号 | 0.0.0.0 |
| NetworkType | str | ⚪ | 连接模式:BroadCast/native/p2p | - |
| IpAddr | str | ✅ | 仿真的OSPF Router接口地址 | - |
| LocalMac | str | ⚪ | 本地MAC地址,Router>1时递增 | - |
| sutipaddress | str | ⚪ | 仿真的OSPF Router接口地址网关 | - |
| PrefixLen | int | ✅ | 仿真的OSPF Router接口地址掩码 | - |
| AuthenticationType | str | ⚪ | 认证类型:MD5/Simple/None | None |
| Password | str | ⚪ | MD5认证密码 | testmaster |
| Md5KeyId | int | ⚪ | MD5的ID(1-255) | 1 |
| Options | hex | ⚪ | OSPFv2的options字段(16进制数字符串) | - |
| VlanType1 | str | ⚪ | 一层VLAN类型:0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型:0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| DeadInterval | int | ⚪ | OSPF Dead Interval(秒) | 40 |
| HelloInterval | int | ⚪ | OSPF Hello报文时间间隔(秒) | 10 |
| InterfaceCost | int | ⚪ | 接口cost值 | 1 |
| PduOptionValue | str | ⚪ | OSPF Router能力:TBIT/EBIT/MCBIT/NPBIT/EABIT/DCBIT/OBIT | EBIT |
| RetransmitInterval | int | ⚪ | OSPF Retransmit Interval(秒) | 5 |
| RouterID | str | ⚪ | Tester自身的Router ID | - |
| RouterPriority | int | ⚪ | 仿真路由器的优先级 | 0 |
| TransitDelay | int | ⚪ | LSA Transit Delay(秒) | 100 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    SutIpAddress="10.1.1.2",
    Abr=True,
    NetworkType="native"
)

# ABR配置
ospfv2Router1.Ospfv2SetSession(
    IpAddr="192.168.1.1",
    PrefixLen=24,
    Area="0.0.0.1",
    Abr=True,
    RouterID="1.1.1.1",
    NetworkType="BroadCast"
)

# ASBR配置
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    Asbr=True,
    RouterID="2.2.2.2",
    NetworkType="p2p"
)
```

**作者**: jiangxue 19310
**日期**: 2022-06-27

---

### 2. Ospfv2Enable

**方法功能**: 启动OSPF Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router1.Ospfv2Enable()
```

**作者**: jiangxue 19310
**日期**: 2022-06-28

---

### 3. Ospfv2Disable

**方法功能**: 停止OSPF Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router1.Ospfv2Disable()
```

**作者**: jiangxue 19310
**日期**: 2022-06-28

---

### 4. Ospfv2CreateTopGrid

**方法功能**: 创建OSPF Grid拓扑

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
| routeridstep | str | ⚪ | RouterID步长 | 0.0.0.1 |
| routeType | str | ⚪ | 发布的路由类型:summary/external/stub | Summary |
| routeNum | int | ⚪ | 发布的路由数目 | 0 |
| route_ipv4_start | str | ⚪ | 发布路由的起始IP地址 | 1.0.0.0 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router2.Ospfv2CreateTopGrid(
    GridName="grid1",
    GridRows=10,
    GridColumns=10
)
```

**作者**: liuxia 18695
**日期**: 2023-12-28

---

### 5. Ospfv2WithdrawRouters

**方法功能**: 撤销OSPF拓扑路由器

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| routernamelist | list | ✅ | 路由器名称列表 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router1.Ospfv2WithdrawRouters(
    routernamelist=['router1', 'router2', 'router3']
)
```

**作者**: xuekunwei 31941
**日期**: 2024-10-22

---

### 6. Ospfv2CreateTopRouter

**方法功能**: 创建OSPF Router拓扑

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RouterName | str | ✅ | 仿真路由器的名字 | - |
| RouterTypeValue | str | ⚪ | 路由器类型 | Normal |
| RouterLsaName | str | ⚪ | RouterLsa名字 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router2.Ospfv2CreateTopRouter(
    RouterType="EBIT",
    RouterLsaName="RouterLsa11",
    RouterName="ospfv2Rtr2"
)
```

**作者**: liuxia 18695
**日期**: 2023-12-28

---

### 7. Ospfv2CreateTopRouterLink

**方法功能**: 创建OSPF Router拓扑链路

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RouterName | str | ✅ | 仿真路由器的名称 | - |
| linkName | str | ✅ | 链路名字 | - |
| NeighborRouterID | str | ✅ | 邻居RouterID | - |
| LinkName | str | ⚪ | 链路名字 | - |
| LinkType | str | ⚪ | 链路类型 | - |
| LinkConnectedName | str | ⚪ | 已创建的TopRouter/Network/RouteBlock名称 | - |
| LinkMetric | int | ⚪ | 链路metric值 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router2.Ospfv2CreateTopRouterLink(
    RouterName="sanem",
    LinkName="link1",
    LinkConnectedName="0.0.0.3"
)
```

**作者**: liuxia 18695
**日期**: 2023-12-28

---

### 8. Ospfv2CreateTopExternalRouteBlock

**方法功能**: 创建OSPF外部路由块

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 路由块名称 | - |
| StartingAddress | str | ✅ | IPv4地址 | - |
| prefix | str | ⚪ | 掩码 | - |
| number | int | ⚪ | 数目 | - |
| advertisingrouterid | str | ⚪ | Router ID | - |
| metrictype | str | ⚪ | link metric类型 | - |
| Metric | str | ⚪ | link metric值 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router2.Ospfv2CreateTopExternalPrefixRouteBlock(
    blockname="block2",
    StartingAddress="21.2.2.1",
    prefix=64,
    number=100,
    AdvertisingRouterId="11.0.0.2",
    metric=2,
    metrictype=True
)
```

**作者**: liuxia 18695
**日期**: 2023-12-28

---

### 9. Ospfv2CreateRouterLsa

**方法功能**: 创建OSPF Router LSA

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Lsaname | str | ✅ | LSA标识 | - |
| RouterType | str | ⚪ | 通告LSA的仿真路由器类型 | - |
| Options | hex | ⚪ | 1-FF 16进制数字符串 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router1.Ospfv2CreateRouterLsa(Lsaname='lsa1')
```

**作者**: liuxia 18695
**日期**: 2023-09-01

---

### 10. Ospfv2CreateRouterLsaLink

**方法功能**: 创建Router LSA的link

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Lsaname | str | ✅ | LSA标识 | - |
| LinkId | str | ✅ | Router LSA中的Link的LinkId字段 | - |
| LinkType | str | ✅ | 链路类型[1,2,3,4] | - |
| LinkData | str | ✅ | Router LSA中的Link的LinkData字段 | - |
| Metric | str | ⚪ | link metric值 | - |
| CountPerDevice | int | ⚪ | link lsa数量 | - |
| LinkIdStep | str | ⚪ | link id的步长 | - |

**链路类型说明**:
- 1: point-to-point
- 2: transit network
- 3: stub network
- 4: virtual link

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router1.Ospfv2CreateRouterLsaLink(
    Lsaname='lsa1',
    LinkId="99.1.1.1",
    LinkData="255.255.255.255",
    LinkType='stub'
)
```

**作者**: liuxia 18695
**日期**: 2023-08-25

---

### 11. Ospfv2CreateSummaryLsa

**方法功能**: 创建OSPF Network Summary LSA

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| LsaName | str | ✅ | LSA名称标识 | - |
| FirstAddress | str | ✅ | 通告LSA的起始地址 | - |
| Prefixlength | int | ✅ | 掩码长度 | - |
| NumAddress | int | ✅ | 通告的地址数目 | - |
| Metric | str | ⚪ | Metric值 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ospfv2Router1.Ospfv2CreateSummaryLsa(
    LsaName="test",
    FirstAddress=211.1.1.0,
    prefixlength=24,
    NumAddress=100
)
```

**作者**: jiangxue 19310
**日期**: 2022-06-27

---

### 12. Ospfv2CreateAsExtLsa

**方法功能**: 创建OSPF AS External LSA

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| LsaName | str | ⚪ | LSA标识 | lsa1 |
| LsaType | str | ⚪ | LSA类型:"5"或"7" | 5 |
| FirstAddress | str | ⚪ | 通告LSA的起始地址 | 10.1.1.1 |
| PrefixLength | int | ⚪ | 掩码长度 | 24 |
| NumAddress | int | ⚪ | 通告的地址数目 | 1 |
| ExternalTag | int | ⚪ | 路由的tag值 | 1 |
| FlagAdvertise | bool | ⚪ | 是否通告此LSA | True |
| ForwardingAddress | str | ⚪ | 转发地址 | 0.0.0.0 |
| Options | hex | ⚪ | 1-FF 16进制数字符串 | - |
| MetricType | str/int | ⚪ | type1/type2或1/2 | - |

**LSA类型说明**:
- "5": AS External LSA (Type 5)
- "7": NSSA LSA (Type 7)

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# Type 5 LSA
ospfv2Router1.Ospfv2CreateAsExtLsa(
    LsaName="lsa1",
    LsaType="5",
    FirstAddress="10.1.1.1",
    PrefixLength=24
)

# Type 7 NSSA LSA
ospfv2Router1.Ospfv2CreateAsExtLsa(
    LsaName="nssa1",
    LsaType="7",
    FirstAddress="20.1.1.1",
    PrefixLength=24,
    MetricType="type2"
)
```

**作者**: jiangxue 19310
**日期**: 2022-06-28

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
ospfv2Router.CreateBfdSession()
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
ospfv2Router.BfdDeleteRouteBlock()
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
bfd_config = ospfv2Router.BfdGetRouteBlock()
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
ospfv2Router.BfdSetRouteBlock(routerrole='active', transmit_interval=100)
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
ospfv2Router.BfdCreateIndependentSession(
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
sessions = ospfv2Router.BfdGetIndependentSession()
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
ospfv2Router.BfdEditIndependentSession(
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
ospfv2Router.BfdDeleteIndependentSession(Session_Id='123456')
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
ospfv2Router.Bfd_Start()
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
ospfv2Router.Bfd_Stop()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

## 使用说明

### OSPF协议概述

OSPF(Open Shortest Path First)是IETF定义的链路状态路由协议,广泛应用于企业网络和运营商网络。

### OSPF路由器类型

1. **Internal Router**: 内部路由器,所有接口都在同一区域内
2. **Area Border Router (ABR)**: 区域边界路由器,连接多个区域
3. **Autonomous System Boundary Router (ASBR)**: AS边界路由器,连接其他AS
4. **Backbone Router**: 骨干路由器,至少一个接口在Area 0

### 基本使用流程

1. **创建OSPF Router**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用Ospfv2SetSession配置OSPF参数
3. **创建LSA**: 使用Ospfv2CreateRouterLsa等创建LSA
4. **使能Router**: 使用Ospfv2Enable()使能OSPF
5. **停止Router**: 使用Ospfv2Disable()停止OSPF

### 网络类型配置

```python
# Broadcast网络(如以太网)
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    NetworkType="BroadCast",
    RouterPriority=1
)

# Point-to-Point网络
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    NetworkType="p2p"
)

# Native模式
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    SutIpAddress="10.1.1.2",
    NetworkType="native"
)
```

### 区域配置

```python
# 普通区域(Area 0)
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    Area="0.0.0.0"
)

# 普通区域(Area 1)
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    Area="0.0.0.1"
)

# ABR配置(连接多个区域)
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    Area="0.0.0.1",
    Abr=True,
    RouterID="1.1.1.1"
)
```

### LSA创建

```python
# 创建Router LSA
ospfv2Router1.Ospfv2CreateRouterLsa(Lsaname='lsa1')

# 创建Router LSA链路
ospfv2Router1.Ospfv2CreateRouterLsaLink(
    Lsaname='lsa1',
    LinkId="99.1.1.1",
    LinkData="255.255.255.255",
    LinkType='stub',
    Metric=10
)

# 创建Summary LSA(Type 3)
ospfv2Router1.Ospfv2CreateSummaryLsa(
    LsaName="test",
    FirstAddress="211.1.1.0",
    Prefixlength=24,
    NumAddress=100,
    Metric=100
)

# 创建AS External LSA(Type 5)
ospfv2Router1.Ospfv2CreateAsExtLsa(
    LsaName="ext1",
    LsaType="5",
    FirstAddress="10.1.1.0",
    PrefixLength=24,
    MetricType="type1",
    Metric=20
)

# 创建NSSA LSA(Type 7)
ospfv2Router1.Ospfv2CreateAsExtLsa(
    LsaName="nssa1",
    LsaType="7",
    FirstAddress="20.1.1.0",
    PrefixLength=24,
    MetricType="type2"
)
```

### VLAN支持

```python
# 单层VLAN
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN(QinQ)
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)
```

### BFD快速检测

```python
# 创建BFD会话
ospfv2Router.CreateBfdSession()

# 配置BFD参数
ospfv2Router.BfdSetRouteBlock(
    routerrole='active',
    transmit_interval=100,
    receive_interval=100,
    detect_multiplier=3
)

# 启动BFD
ospfv2Router.Bfd_Start()
```

### 认证配置

```python
# MD5认证
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    AuthenticationType="MD5",
    Password="testmaster",
    Md5KeyId=1
)

# Simple认证
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    AuthenticationType="Simple",
    Password="mypassword"
)
```

### 拓扑网格配置

```python
# 创建网格拓扑
ospfv2Router2.Ospfv2CreateTopGrid(
    GridName="grid1",
    GridRows=10,
    GridColumns=10,
    StartingRouterID="1.1.1.1",
    FlagTe=True,
    routeType="summary",
    routeNum=100,
    route_ipv4_start="100.1.1.1"
)
```

### 接口参数配置

```python
ospfv2Router1.Ospfv2SetSession(
    IpAddr="10.1.1.1",
    PrefixLen=24,
    HelloInterval=10,         # Hello间隔(秒)
    DeadInterval=40,          # Dead间隔(秒)
    RetransmitInterval=5,     # 重传间隔(秒)
    TransitDelay=100,         # LSA传输延迟(秒)
    InterfaceCost=10,         # 接口Cost值
    RouterPriority=1          # Router优先级
)
```

---

## 注意事项

1. **RouterID**: 在整个OSPF域内必须唯一,建议使用手动配置
2. **Area ID**:
   - 骨干区域必须为Area 0(0.0.0.0)
   - ABR必须连接到Area 0
3. **NetworkType**:
   - BroadCast: 用于广播网络(如以太网)
   - p2p: 用于点对点网络
   - native: 原生模式
4. **认证类型**:
   - None: 无认证
   - Simple: 简单密码认证
   - MD5: MD5认证(推荐)
5. **HelloInterval**: 通常为10秒,范围1-65535秒
6. **DeadInterval**: 通常为HelloInterval的4倍
7. **RouterPriority**: 范围0-255,用于DR/BDR选举
8. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
9. **BFD配置**: 使用BFD可以实现毫秒级故障检测
10. **LSA类型**:
    - Type 1: Router LSA
    - Type 2: Network LSA
    - Type 3: Summary LSA
    - Type 4: ASBR Summary LSA
    - Type 5: AS External LSA
    - Type 7: NSSA LSA
11. **MetricType**: Type 1或Type 2外部路由
12. **ApplyFlag**: Ospfv2Enable和Ospfv2Disable支持ApplyFlag参数

---

## OSPF与OSPFv3对比

| 特性 | OSPFv2 | OSPFv3 |
|-----|-------|-------|
| 协议 | IPv4 | IPv6 |
| LSA类型 | 11种 | 7种 |
| 认证 | 内置认证 | IPsec认证 |
| 地址携带 | 在LSA中 | 不在LSA中 |
| 链路本地地址 | 不支持 | 支持 |
| 扩展性 | 较好 | 更好 |

---

## OSPF LSA类型说明

### Type 1: Router LSA
- 由每个路由器生成
- 仅在本区域内泛洪
- 描述路由器接口和链路状态

### Type 2: Network LSA
- 由DR生成
- 仅在本区域内泛洪
- 描述广播网络和NBMA网络

### Type 3: Summary LSA
- 由ABR生成
- 描述区域间路由

### Type 4: ASBR Summary LSA
- 由ABR生成
- 描述到ASBR的路由

### Type 5: AS External LSA
- 由ASBR生成
- 描述AS外部路由
- 在整个AS内泛洪(除Stub/NSSA区域)

### Type 7: NSSA LSA
- 由NSSA区域的ASBR生成
- 仅在NSSA区域内泛洪
- ABR将其转换为Type 5 LSA

---

## 常见问题排查

1. **邻居无法建立**:
   - 检查HelloInterval和DeadInterval配置
   - 确认Area ID匹配
   - 验证认证配置
   - 检查NetworkType配置

2. **路由无法学习**:
   - 确认LSA已创建并通告
   - 检查FlagAdvertise标志
   - 验证区域类型(Stub/NSSA)
   - 查看RouterID配置

3. **ABR配置问题**:
   - ABR必须连接到Area 0
   - 确认Abr参数设置为True
   - 验证多个区域的配置

4. **BFD会话失败**:
   - 检查transmit_interval和receive_interval配置
   - 确认detect_multiplier设置合理
   - 验证目标IP地址可达性

---

**文档版本**: 1.0
**最后更新**: 2025-03-17
**维护人员**: jiangxue(19310), liuxia(18695), xiehaijun(xys48878), xuekunwei(31941)
