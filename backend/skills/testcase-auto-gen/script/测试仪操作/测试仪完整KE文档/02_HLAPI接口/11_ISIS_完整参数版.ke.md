---
tags: [test-automation, testmaster, hlapi, isis]
keywords: [ISIS, isis_session, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.isis.isis_session
category: HLAPI接口
source: 测试仪源文档
---

# ISIS (isis_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.isis.isis_session`
**基类**: `STMAutoNode`
**描述**: ISIS路由器类,用于模拟ISIS路由协议行为,支持IPv4/IPv6双栈、路由块管理、拓扑网格、BFD快速检测等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | IsisSetSession | 配置ISIS Router属性 |
| 2 | IsisCreateRouteBlock | 添加地址池路由到ISIS Router |
| 3 | IsisDeleteRouteBlock | 删除ISIS Router的路由 |
| 4 | IsisSetRouteBlock | 修改ISIS Router的路由 |
| 5 | IsisGetRouteBlock | 获取指定ISIS Router的路由配置 |
| 6 | IsisCreateCapabilities | 创建能力集 |
| 7 | IsisDeleteCapabilities | 删除能力集 |
| 8 | IsisDeleteSubtlvs | 删除子TLV |
| 9 | IsisCreateSubtlvs | 创建子TLV |
| 10 | IsisEnable | 使能ISIS Router |
| 11 | IsisDisable | 去使能ISIS Router |
| 12 | IsisCreateTopGrid | 创建ISIS拓扑网格 |
| 13 | IsisDeleteTopGrid | 删除ISIS拓扑网格 |
| 14 | IsisAdvertiseRouteBlock | 通告ISIS地址池路由 |
| 15 | IsisWithdrawRouteBlock | 撤销正在通告的ISIS地址池路由 |
| 16 | CreateBfdSession | 在指定DeviceBlock上添加BFD协议配置 |
| 17 | BfdDeleteRouteBlock | 删除指定DeviceBlock的BFD协议配置 |
| 18 | BfdGetRouteBlock | 获取指定DeviceBlock的BFD协议配置 |
| 19 | BfdSetRouteBlock | 修改指定DeviceBlock的BFD协议配置 |
| 20 | BfdCreateIndependentSession | 创建独立BFD会话 |
| 21 | BfdGetIndependentSession | 获取独立BFD会话配置 |
| 22 | BfdEditIndependentSession | 修改独立BFD会话配置 |
| 23 | BfdDeleteIndependentSession | 删除独立BFD会话 |
| 24 | Bfd_Start | 启动deviceblock的BFD协议 |
| 25 | Bfd_Stop | 停止deviceblock的BFD协议 |

---

## 方法详细说明

### 1. IsisSetSession

**方法功能**: 配置ISIS Router的属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Ipv4Addr | str | ✅ | ISIS Router的IPv4地址 | - |
| Ipv4PrefixLen | int | ⚪ | IPv4地址前缀长度(0-32) | 24 |
| GateWay | str | ⚪ | 网关地址 | - |
| NetworkType | str | ⚪ | 网络类型:broadcast/p2p | broadcast |
| AreaId | str | ⚪ | 区域ID | - |
| RoutingLevel | str | ⚪ | 路由器层次(L1/L2/L1L2) | - |
| AddressFamily | str | ⚪ | 地址族:IPv4/IPv6/Both | - |
| Ipv6Addr | str | ⚪ | ISIS Router的IPv6地址 | - |
| Ipv6PrefixLen | int | ⚪ | IPv6地址前缀长度(0-128) | - |
| Ipv6GatewayAddr | str | ⚪ | 网关IPv6地址 | - |
| SystemId | str | ⚪ | 系统ID(MAC格式:00:00:00:00:00:01) | - |
| FlagWideMetric | bool | ⚪ | 是否支持宽度量 | True |
| MetricMode | str | ⚪ | LSP度量模式:NARROW/WIDE/NARROW_AND_WIDE | NARROW_AND_WIDE |
| Metric | int | ⚪ | 接口cost值(1-63,与FlagWideMetric相关) | 1 |
| LocalMac | str | ⚪ | 本地MAC地址,模拟Router数>1时递增 | - |
| AuthenticationType | str | ⚪ | 认证类型:MD5/Simple/None | None |
| Password | str | ⚪ | MD5认证密码 | testmaster |
| Md5KeyId | int | ⚪ | MD5的ID(1-255) | 1 |
| VlanType1 | str | ⚪ | 一层VLAN类型:0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型:0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| l2routerpriority | str | ⚪ | 二层路由优先级 | - |
| MultiTopologyID | list | ⚪ | 多拓扑ID,支持:[],[0],[2],[0,0],[0,2],[2,0],[2,2] | - |
| OverloadFlags | bool | ⚪ | 多拓扑标志位0(过载位) | - |
| AttachedFlags | bool | ⚪ | 多拓扑标志位1(附加位) | - |
| RouterId | str | ⚪ | 路由器ID(IPv4格式) | - |
| localmac | str | ⚪ | 设备MAC地址 | - |
| count | int | ⚪ | 设备数量 | - |
| ipv6routerid | str | ⚪ | IPv6路由器ID | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0009",
    AreaId="0001",
    RoutingLevel="L2"
)

# IPv6配置
IsisRtr1.IsisSetSession(
    Ipv6Addr="2001:db8::1",
    Ipv6PrefixLen=64,
    SystemId="0000.0000.0001",
    AreaId="0001",
    RoutingLevel="L1",
    AddressFamily="IPv6"
)

# 双栈配置
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    Ipv6Addr="2001:db8::1",
    Ipv6PrefixLen=64,
    SystemId="0000.0000.0001",
    AreaId="0001",
    RoutingLevel="L1L2",
    AddressFamily="Both"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-12

---

### 2. IsisCreateRouteBlock

**方法功能**: 添加地址池路由到ISIS Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | ISIS地址池的名称标识(要求唯一) | - |
| RoutePoolType | str | ✅ | 路由池类型:IPv4/IPv6 | - |
| FirstAddress | str | ✅ | 起始地址 | - |
| PrefixLen | int | ✅ | 起始地址掩码 | - |
| Increment | int | ⚪ | 地址增长步长 | - |
| NumAddress | int | ✅ | 建立地址池的数目 | - |
| SystemId | str | ⚪ | 系统ID或IP地址 | - |
| MetricType | str | ⚪ | 度量类型:internal/external | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# IPv4路由块
IsisRouter1.IsisCreateRouteBlock(
    BlockName="p1",
    FirstAddress="133.0.0.1",
    PrefixLen=32,
    NumAddress=5000
)

# IPv6路由块
IsisRouter1.IsisCreateRouteBlock(
    BlockName="ipv6_routes",
    RoutePoolType="IPv6",
    FirstAddress="2001:db8::1",
    PrefixLen=128,
    NumAddress=1000
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-13

---

### 3. IsisDeleteRouteBlock

**方法功能**: 删除ISIS Router的路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
IsisRouter.IsisDeleteRouteBlock(BlockName="myblock")
```

**作者**: jiangxue 19310
**日期**: 2022-07-13

---

### 4. IsisSetRouteBlock

**方法功能**: 修改ISIS Router的路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |
| RouteType | str | ⚪ | 路由类型:internal/external | - |
| RouteNumber | int | ⚪ | 路由数 | - |
| StartIp | str | ⚪ | 开始IP | - |
| PrefixLength | int | ⚪ | 掩码长度 | - |
| Increment | int | ⚪ | 生成路由时的增量数字(防止聚合建议≥2) | - |
| MetricType | str | ⚪ | metric类型(MetricMode≠Wide时):internal/external | - |
| NarrowMetric | int | ⚪ | narrow metric(MetricMode≠Wide时,IPv6不支持) | - |
| WideMetric | int | ⚪ | wide metric(MetricMode≠Narrow时) | - |
| UpDownBit | int | ⚪ | 是否勾选up/down位:1勾选/0去勾选 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
IsisRouter.IsisSetRouteBlock(
    BlockName='SP2_IsisRouter2Block',
    RouteType="external",
    StartIp="192.11.11.11"
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-04-18

---

### 5. IsisGetRouteBlock

**方法功能**: 获取指定ISIS Router的路由配置

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |

**出口参数**: 成功返回rp_info_data,失败返回False

**Python示例**:
```python
route_config = ISISRouter.IsisGetRouteBlock(BlockName="myblock")
```

**作者**: xiehaijun xys48878
**日期**: 2025-04-18

---

### 6. IsisCreateCapabilities

**方法功能**: 创建能力集

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |
| CapbilityName | str | ✅ | 能力唯一标识 | - |
| router_id | str | ⚪ | 路由器ID(IPv4/IPv6地址) | 2000::a |
| tlv_options | int | ⚪ | TLV选项值 | 3 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
IsisRouter.IsisCreateCapabilities(
    BlockName="myblock",
    CapbilityName="capbility1",
    router_id="2000::1",
    tlv_options=3
)
```

---

### 7. IsisDeleteCapabilities

**方法功能**: 删除能力集

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |

**出口参数**: 成功返回True,失败返回False

---

### 8. IsisDeleteSubtlvs

**方法功能**: 删除子TLV

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |

**出口参数**: 成功返回True,失败返回False

---

### 9. IsisCreateSubtlvs

**方法功能**: 创建子TLV

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |

**出口参数**: 成功返回True,失败返回False

---

### 10. IsisEnable

**方法功能**: 使能ISIS Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
IsisRouter.IsisEnable()
```

---

### 11. IsisDisable

**方法功能**: 去使能ISIS Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
IsisRouter.IsisDisable()
```

---

### 12. IsisCreateTopGrid

**方法功能**: 创建ISIS拓扑网格

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GridName | str | ✅ | ISIS Grid名称标识 | - |
| GridRows | int | ✅ | 网格行数 | - |
| GridCols | int | ✅ | 网格列数 | - |
| StartingSystemId | str | ✅ | 起始系统ID | - |
| RoutingLevel | str | ✅ | 路由层次(L1/L2) | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
IsisRtr1.IsisCreateTopGrid(
    GridName="grid1",
    GridRows=2,
    GridCols=2,
    StartingSystemId="1000.0000.0001",
    RoutingLevel="L2"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-13

---

### 13. IsisDeleteTopGrid

**方法功能**: 删除ISIS拓扑网格

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GridName | str | ✅ | ISIS Grid名称标识 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
RipRouter.IsisDeleteTopGrid(Gridname="grid1")
```

**作者**: jiangxue 19310
**日期**: 2022-07-13

---

### 14. IsisAdvertiseRouteBlock

**方法功能**: 通告ISIS地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | ISIS地址池名称标识(不指定则通告所有FlagAdvertise为True的地址池) | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
RipRouter.IsisAdvertiseRouteBlock(BlockName="block1")
```

**作者**: jiangxue 19310
**日期**: 2022-07-13

---

### 15. IsisWithdrawRouteBlock

**方法功能**: 撤销正在通告的ISIS地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | ISIS地址池名称标识(不指定则撤销所有正在通告的地址池) | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
RipRouter.IsisWithdrawRouteBlock(BlockName="block1")
```

**作者**: jiangxue 19310
**日期**: 2022-07-13

---

### 16. CreateBfdSession

**方法功能**: 在指定DeviceBlock上添加BFD协议配置

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ISISRouter.CreateBfdSession()
# 或在创建Router时启用
port.CreateRouter(Ospf_Bfd_enable=True)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 17. BfdDeleteRouteBlock

**方法功能**: 删除指定DeviceBlock的BFD协议配置

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ISISRouter.BfdDeleteRouteBlock()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 18. BfdGetRouteBlock

**方法功能**: 获取指定DeviceBlock的BFD协议配置

**入口参数**: 无

**出口参数**: 成功返回rp_info_data,失败返回False

**Python示例**:
```python
bfd_config = ISISRouter.BfdGetRouteBlock()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 19. BfdSetRouteBlock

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
ISISRouter.BfdSetRouteBlock(routerrole='active', transmit_interval=100)
```

---

### 20. BfdCreateIndependentSession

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
ISISRouter.BfdCreateIndependentSession(
    Number_of_sessions=10,
    Dst_addr='192.168.1.100'
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 21. BfdGetIndependentSession

**方法功能**: 获取指定DeviceBlock的BFD协议配置中的独立会话

**入口参数**: 无

**出口参数**: 成功返回rp_info_data,失败返回False

**Python示例**:
```python
sessions = ISISRouter.BfdGetIndependentSession()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 22. BfdEditIndependentSession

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
ISISRouter.BfdEditIndependentSession(
    Session_Id='123456',
    Dst_addr='192.168.1.100'
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 23. BfdDeleteIndependentSession

**方法功能**: 删除指定DeviceBlock上BFD协议配置中的独立会话

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Session_Id | str | ⚪ | 指定删除IndependentSession的ID(不指定则删除全部) | - |

**出口参数**: 成功返回True,失败/Session_Id不存在返回False

**Python示例**:
```python
ISISRouter.BfdDeleteIndependentSession(Session_Id='123456')
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 24. Bfd_Start

**方法功能**: 启动deviceblock的BFD协议

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ISISRouter.Bfd_Start()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

### 25. Bfd_Stop

**方法功能**: 停止deviceblock的BFD协议

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ISISRouter.Bfd_Stop()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

## 使用说明

### ISIS协议概述

ISIS(Intermediate System to Intermediate System)是ISO定义的链路状态路由协议,广泛应用于运营商网络和企业核心网络。

### ISIS层次结构

ISIS支持两层路由层次:

1. **Level 1 (L1)**: 区域内路由,类似OSPF区域内
2. **Level 2 (L2)**: 区域间路由,类似OSPF区域间
3. **Level 1-2 (L1L2)**: 同时参与L1和L2路由,类似OSPF ABR

### 基本使用流程

1. **创建ISIS Router**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用IsisSetSession配置ISIS参数
3. **创建路由块**: 使用IsisCreateRouteBlock创建路由
4. **使能Router**: 使用IsisEnable()使能ISIS
5. **通告路由**: 使用IsisAdvertiseRouteBlock()通告路由
6. **撤销路由**: 使用IsisWithdrawRouteBlock()撤销路由

### 地址族配置

```python
# IPv4 only
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    RoutingLevel="L2",
    AddressFamily="IPv4"
)

# IPv6 only
IsisRtr1.IsisSetSession(
    Ipv6Addr="2001:db8::1",
    Ipv6PrefixLen=64,
    SystemId="0000.0000.0001",
    AreaId="0001",
    RoutingLevel="L1",
    AddressFamily="IPv6"
)

# Dual stack
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    Ipv6Addr="2001:db8::1",
    Ipv6PrefixLen=64,
    SystemId="0000.0000.0001",
    AreaId="0001",
    RoutingLevel="L1L2",
    AddressFamily="Both"
)
```

### 路由块管理

```python
# 创建路由块
IsisRouter1.IsisCreateRouteBlock(
    BlockName="ipv4_routes",
    FirstAddress="133.0.0.1",
    PrefixLen=32,
    NumAddress=5000,
    MetricType="internal"
)

# 修改路由块
IsisRouter.IsisSetRouteBlock(
    BlockName="ipv4_routes",
    RouteType="external",
    WideMetric=100
)

# 通告路由
IsisRouter.IsisAdvertiseRouteBlock(BlockName="ipv4_routes")

# 撤销路由
IsisRouter.IsisWithdrawRouteBlock(BlockName="ipv4_routes")

# 删除路由块
IsisRouter.IsisDeleteRouteBlock(BlockName="ipv4_routes")
```

### VLAN支持

```python
# 单层VLAN
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN(QinQ)
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)
```

### BFD快速检测

```python
# 创建BFD会话
ISISRouter.CreateBfdSession()

# 配置BFD参数
ISISRouter.BfdSetRouteBlock(
    routerrole='active',
    transmit_interval=100,
    receive_interval=100,
    detect_multiplier=3
)

# 创建独立BFD会话
ISISRouter.BfdCreateIndependentSession(
    Number_of_sessions=10,
    Dst_addr='192.168.1.100'
)

# 启动BFD
ISISRouter.Bfd_Start()

# 停止BFD
ISISRouter.Bfd_Stop()
```

### 拓扑网格配置

```python
# 创建网格拓扑
IsisRtr1.IsisCreateTopGrid(
    GridName="grid1",
    GridRows=2,
    GridCols=2,
    StartingSystemId="1000.0000.0001",
    RoutingLevel="L2"
)

# 删除网格拓扑
IsisRtr1.IsisDeleteTopGrid(GridName="grid1")
```

### 认证配置

```python
# MD5认证
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    AuthenticationType="MD5",
    Password="testmaster",
    Md5KeyId=1
)

# Simple认证
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    AuthenticationType="Simple",
    Password="mypassword"
)
```

### 度量模式配置

```python
# Narrow metric
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    MetricMode="NARROW",
    Metric=10
)

# Wide metric
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    MetricMode="WIDE",
    FlagWideMetric=True,
    Metric=1000000
)

# Narrow and Wide
IsisRtr1.IsisSetSession(
    Ipv4Addr="10.1.1.1",
    Ipv4PrefixLen=24,
    SystemId="0000.0000.0001",
    AreaId="0001",
    MetricMode="NARROW_AND_WIDE"
)
```

---

## 注意事项

1. **SystemId**: 必须使用MAC地址格式(xx:xx:xx:xx:xx:xx),在整个ISIS域内必须唯一
2. **AreaId**: 区域ID格式,通常为4位十六进制数字(如0001)
3. **AddressFamily**: 支持IPv4/IPv6/Both,配置双栈时需要同时配置IPv4和IPv6地址
4. **MetricMode**:
   - Narrow: 度量值范围1-63
   - Wide: 度量值范围1-16777215
   - IPv6只支持Wide metric
5. **RoutingLevel**: L1/L2/L1L2,选择L1L2时路由器同时参与两层路由
6. **NetworkType**: broadcast用于LAN,p2p用于点对点链路
7. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
8. **BFD配置**: 使用BFD可以实现毫秒级故障检测
9. **BlockName**: 在同一ISIS Router内必须唯一
10. **ApplyFlag**: IsisEnable和IsisDisable支持ApplyFlag参数
11. **UpDownBit**: 设置为1表示路由是从更高层次分发下来的
12. **MultiTopologyID**: 用于多拓扑ISIS路由,支持IPv4和IPv6独立拓扑

---

## ISIS与OSPF对比

| 特性 | ISIS | OSPF |
|-----|------|------|
| 标准化组织 | ISO | IETF |
| 网络层协议 | 独立(IP/CLNP) | 仅IP |
| 层次结构 | L1/L2两层 | Area两层 |
| 路由器标识 | SystemId(6字节) | RouterID(4字节) |
| 度量类型 | Narrow/Wide | 仅一种 |
| 报文封装 | 直接封装在数据链路层 | 封装在IP协议中 |
| 扩展性 | 更好 | 较好 |
| 适用场景 | 运营商网络 | 企业网络 |

---

## ISIS度量值说明

### Narrow Metric
- 范围: 1-63
- 用于MetricMode=NARROW或NARROW_AND_WIDE
- 适用于小型网络

### Wide Metric
- 范围: 1-16777215
- 用于MetricMode=WIDE或NARROW_AND_WIDE
- 适用于大型网络,支持更精细的流量工程

### MetricType
- **internal**: 内部度量,可用于计算最短路径总开销
- **external**: 外部度量,不参与最短路径计算

---

## 常见问题排查

1. **邻居无法建立**:
   - 检查SystemId是否唯一
   - 确认AreaId配置正确
   - 验证RoutingLevel匹配
   - 检查NetworkType配置

2. **路由无法学习**:
   - 确认IsisAdvertiseRouteBlock已调用
   - 检查FlagAdvertise标志
   - 验证MetricType配置
   - 查看UpDownBit设置

3. **BFD会话失败**:
   - 检查transmit_interval和receive_interval配置
   - 确认detect_multiplier设置合理
   - 验证目标IP地址可达性

4. **VLAN配置错误**:
   - 确认VlanType使用标准枚举值
   - 检查VlanId在有效范围内(1-4094)
   - 验证VlanIdModifier设置

---

**文档版本**: 1.0
**最后更新**: 2025-04-18
**维护人员**: jiangxue(19310), xiehaijun(xys48878)
