---
tags: [test-automation, testmaster, hlapi, bgpv6]
keywords: [BGPv6, bgpv6_session, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.bgpv6.bgpv6_session
category: HLAPI接口
source: 测试仪源文档
---

# BGPv6 (bgpv6_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.bgpv6.bgpv6_session`
**基类**: `STMAutoNode`
**描述**: BGPv6协议Router类,用于配置和管理BGPv6协议仿真,包括IPv6路由发布、撤销、SR-TE Policy、BFD联动等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | BgpV6SetSession | 配置BGPv6 Router属性 |
| 2 | BgpV6CreateRouteBlock | 添加地址池路由到BGPv6 Router |
| 3 | BgpV6CreateSRTEPolicyRoutes | 创建SR-TE Policy路由 |
| 4 | BgpV6AdvertiseRouteBlock | 通告BGPv6 Router路由 |
| 5 | BgpV6WithdrawRouteBlock | 撤销正在通告的路由 |
| 6 | BgpV6DeleteRouteBlock | 删除BGPv6 Router地址池路由 |
| 7 | BgpV6Enable | 启用BGPv6 Router仿真 |
| 8 | BgpV6Disable | 禁用BGPv6 Router仿真 |
| 9 | BgpV6SetRouteBlock | 配置BGPv6 Router地址池路由属性 |
| 10 | CreateBfdSession | 在DeviceBlock上添加BFD协议配置 |
| 11 | BfdDeleteRouteBlock | 删除BFD协议配置 |
| 12 | BfdGetRouteBlock | 获取BFD协议配置 |
| 13 | BfdSetRouteBlock | 修改BFD协议配置 |
| 14 | BfdCreateIndependentSession | 添加BFD Independent Sessions |
| 15 | BfdGetIndependentSession | 获取BFD Independent Sessions配置 |
| 16 | BfdEditIndependentSession | 修改BFD Independent Sessions |
| 17 | BfdDeleteIndependentSession | 删除BFD Independent Sessions |
| 18 | Bfd_Start | 启动BFD协议 |
| 19 | Bfd_Stop | 停止BFD协议 |

---

## 方法详细说明

### 1. BgpV6SetSession

**方法功能**: 配置BGPv6 Router的属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| TesterAs | int | ✅ | Tester的AS号 | - |
| SutIp | str | ✅ | 被测设备的IPv6地址 | - |
| SutAs | int | ✅ | 被测设备的AS号 | - |
| Active | bool | ✅ | 是否激活该会话 | - |
| TesterIp | str | ✅ | 测试仪IPv6地址(调用ConfigDeviceBlockNode配置) | - |
| PrefixLen | str | ✅ | 测试仪IPv6地址前缀(调用ConfigDeviceBlockNode配置) | - |
| GateWay | str | ✅ | 测试仪IPv6网关地址(调用ConfigDeviceBlockNode配置) | - |
| LocalMac | str | ✅ | 本地MAC地址(调用ConfigDeviceBlockNode配置) | - |
| Count | int | ✅ | DeviceBlock上挂载的BGP Router数量 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长,数量同Count | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长,数量同Count | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| SutIpStep | str | ⚪ | 网关地址步长 | "::1" |
| TesterIpStep | str | ⚪ | IPv6地址步长 | "::1" |
| RouterIdStep | str | ⚪ | Router ID步长 | "::1" |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV6SetSession(
    SutAs=1,
    TesterAs=10,
    SutIp="2003:be5b::1",
    TesterIp="2003:be5b::2",
    PrefixLen="64",
    GateWay="2003:be5b::1",
    LocalMac="00:00:00:00:00:01",
    Count=1
)
```

**作者**: jiangxue 19310
**日期**: 2022-06-24

---

### 2. BgpV6CreateRouteBlock

**方法功能**: 添加地址池路由到BGPv6 Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | BGP地址池的名称标识,要求唯一 | - |
| AddressFamily | str | ⚪ | Routes类型 | "ipv6" |
| FirstRoute | str | ✅ | RouteDevice起始地址,形如: 2000:1:: | "2009::1" |
| Increment | int | ✅ | RouteBlock地址步长 | 1 |
| PrefixLen | str | ✅ | RouteDevice前缀长度 | "28" |
| RouteNum | int | ✅ | RouteDevice条目数量 | 1 |
| NextHop | str | ✅ | 到公布目的地址的路径下一跳 | "2009::10" |
| NEXTHOPIncrement | int | ✅ | 下一跳步长 | - |
| ASPATH | list | ✅ | 公认必选属性AS_PATH,取值格式: {1 2 3} | - |
| AS_PATH_SEG_TYPE | int | ✅ | AS_PATH对应的segment类型: SET, SEQUENCE, CONFED_SEQ, CONFED_SET | - |
| subAFI | str | ✅ | SubAFI类型: ["unicast", "vpn"] | - |
| CommunityValue | list | ⚪ | Community值,格式: ["1:1", "LOCAL_AS"] | - |
| CommunityIncrement | list | ⚪ | Community增量,格式: ["1:1"] | - |
| CommunityPerBlockCount | int | ⚪ | 每个Block的Community数量 | 1 |
| LargeCommunity | list | ⚪ | Large Community,格式: ["1:1"] | - |
| LargeCommunityIncrement | list | ⚪ | Large Community增量,格式: ["1:1"] | - |
| LargeCommunityPerBlockCount | int | ⚪ | Large Community数量 | 1 |
| ExtendedCommunity | list | ⚪ | Extended Community,格式: ["0x00:RT:1:1", "0X01:SoO:1.1.1.1:1"] | - |
| ExtendedCommunityCount | int | ⚪ | Extended Community数量 | 1 |
| ExtendedCommunityStep | list | ⚪ | Extended Community步长 | - |
| ExtendedCommunityPerBlockCount | int | ⚪ | Extended Community数量 | 1 |

**支持的AddressFamily**: ipv4, ipv6, flowspec_ipv4, flowspec_ipv6, evpn_mac_ipType2, evpn_mac_ipType3, evpn_mac_ipType5, sr_te_policy
**注意**: flowspec_ipv4 bgpv6暂不支持创建

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# IPv6路由示例
BGPRouter1.BgpV6CreateRouteBlock(
    BlockName="block1",
    AddressFamily="ipv6",
    FirstRoute="2001::0",
    PrefixLen="64",
    RouteNum=100,
    NextHop="2003:be5b::1",
    ASPATH=[1, [10]]
)
```

**作者**: jiangxue 19310
**日期**: 2022-06-24

---

### 3. BgpV6CreateSRTEPolicyRoutes

**方法功能**: 创建SR-TE Policy路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | SR-TE Policy名称标识,自动化必需参数 | - |
| count | int | ⚪ | Binding SID数量,对应页面binding_sid_count | 1 |
| origin | str | ⚪ | Origin属性,小写: 'igp', 'egp', 'incomplete' | - |
| aspath | list | ⚪ | AS Path Segment Type,格式: [1, [100]] | - |
| localpreference | int | ⚪ | Local Preference | - |
| nexthop | str | ⚪ | IPv6下一跳,格式为IPv6地址 | - |
| communityvalue | list | ⚪ | Community值,格式: ["1:1", "LOCAL_AS"] | - |
| extendedcommunity | list | ⚪ | Extended Community,格式: ["0x00:RT:1:1"] | - |
| distinguisher | int | ⚪ | Distinguisher | - |
| policycolor | int | ⚪ | Policy Color | - |
| ipv6endpoint | str | ⚪ | IPv6 Endpoint,格式IPv6地址 | - |
| endpointcount | int | ⚪ | Endpoint数量 | - |
| ipv6endointincrement | str | ⚪ | IPv6 Endpoint增量,格式IPv6地址 | - |
| endpointincrementmode | int | ⚪ | Endpoint增量模式: 1=repeat before increment, 2=round robin | - |
| tlv | list | ⚪ | BGP SR-TE Policy Sub-TLV: ['color', 'preference', 'binding_sid', 'policy_name'] | - |
| as_path_seg_type | list | ⚪ | Segment Type | - |
| routetarget | str | ⚪ | Route Target,格式IPv4地址 | - |
| routetargetenable | bool | ⚪ | 是否启用Route Target | - |
| preference | int | ⚪ | Preference | - |
| policycolorstep | int | ⚪ | Policy Color步长 | - |
| ipv6bindingsid | str | ⚪ | IPv6 Binding SID,格式IPv6地址 | - |
| ipv6bingdingsidstep | str | ⚪ | IPv6 Binding SID步长,格式IPv6地址 | - |
| policyname | str | ⚪ | Policy Name | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
bgpv6router.BgpV6CreateSRTEPolicyRoutes(BlockName="srtepolicy")
```

**作者**: wanglin wys43730
**日期**: 2026-01-13

---

### 4. BgpV6AdvertiseRouteBlock

**方法功能**: 通告BGPv6 Router路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str or list | ⚪ | BGP地址池的名称标识,不指定则通告所有FlagAdvertise为True的地址池 | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 通告指定地址池
BGPRouter1.BgpV6AdvertiseRouteBlock(BlockName="block1")

# 通告所有地址池
BGPRouter1.BgpV6AdvertiseRouteBlock()
```

**作者**: jiangxue 19310
**日期**: 2022-06-24

---

### 5. BgpV6WithdrawRouteBlock

**方法功能**: 撤销正在通告的地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | BGP地址池的名称标识,不指定则撤销所有正在通告的地址池 | "" |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 撤销指定地址池
BGPRouter1.BgpV6WithdrawRouteBlock(BlockName="block1")

# 撤销所有地址池
BGPRouter1.BgpV6WithdrawRouteBlock()
```

**作者**: jiangxue 19310
**日期**: 2022-06-24

---

### 6. BgpV6DeleteRouteBlock

**方法功能**: 删除BGPv6 Router的地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | BGP地址池的名称标识,不指定则删除所有地址池 | "" |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 删除指定地址池
BGPRouter1.BgpV6DeleteRouteBlock(BlockName="block1")

# 删除所有地址池
BGPRouter1.BgpV6DeleteRouteBlock()
```

**作者**: jiangxue 19310
**日期**: 2022-06-24

---

### 7. BgpV6Enable

**方法功能**: 启用BGPv6 Router仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | 地址池名称 | "" |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV6Enable()
```

**作者**: jiangxue 19310
**日期**: 2022-06-24

---

### 8. BgpV6Disable

**方法功能**: 停止BGPv6 Router仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | 地址池名称 | "" |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV6Disable()
```

**作者**: jiangxue 19310
**日期**: 2022-06-24

---

### 9. BgpV6SetRouteBlock

**方法功能**: 配置BGPv6 Router地址池路由属性

**入口参数**: 与BgpV6CreateRouteBlock相同,支持所有AddressFamily类型的参数

**支持的AddressFamily**: ipv4, ipv6, flowspec_ipv4, flowspec_ipv6, evpn_mac_ipType2, evpn_mac_ipType3, evpn_mac_ipType5, sr_te_policy

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV6SetRouteBlock(
    BlockName="block1",
    AddressFamily="ipv6",
    FirstRoute="2001::0",
    PrefixLen="64",
    RouteNum=100,
    NEXTHOP="2003:be5b::1",
    ASPATH=[1, [10]]
)
```

**作者**: liuzhihui 12041, wanglin ys43730
**日期**: 2025-01-14, 2025-08-20

---

### 10. CreateBfdSession

**方法功能**: 在指定DeviceBlock上添加BFD协议配置

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 方式1: 直接调用
BGPV6Router.CreateBfdSession()

# 方式2: 通过CreateRouter创建时启用
port.CreateRouter(Ospf_Bfd_enable=True)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 11. BfdDeleteRouteBlock

**方法功能**: 删除指定DeviceBlock的BFD协议配置

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPV6Router.BfdDeleteRouteBlock()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 12. BfdGetRouteBlock

**方法功能**: 获取指定DeviceBlock的BFD协议配置

**入口参数**: 无

**出口参数**: 成功返回rp_info_data,失败返回False

**Python示例**:
```python
bfd_config = BGPV6Router.BfdGetRouteBlock()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 13. BfdSetRouteBlock

**方法功能**: 修改指定DeviceBlock的BFD协议配置

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| enable_sbfd | bool | ⚪ | 是否启用SBFD | False |
| timeintervalunits | str | ⚪ | 时间间隔单位: milliseconds, microseconds | "0" |
| transmit_interval | int | ⚪ | 发送间隔(毫秒) | 50 |
| receive_interval | int | ⚪ | 接收间隔(毫秒) | 50 |
| echo_receive_interval | int | ⚪ | Echo接收间隔(毫秒) | 0 |
| detect_multiplier | int | ⚪ | 检测倍数 | 3 |
| routerrole | str | ⚪ | 路由器角色: Passive, Active | "Active" |
| scalemode | str | ⚪ | 缩放模式: Normal, No_Results, With_Rx_Results | "Normal" |
| authentication | str | ⚪ | 认证类型: none, md5, simple | "none" |
| password | str | ⚪ | 密码 | "TestMaster" |
| md5key | int | ⚪ | MD5密钥ID | 1 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPV6Router.BfdSetRouteBlock(
    routerrole='active',
    txinterval=100
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 14. BfdCreateIndependentSession

**方法功能**: 在BFD协议中添加Independent Sessions

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Active | bool | ⚪ | 是否启用会话 | True |
| Number_of_sessions | int | ⚪ | 要创建的会话数 | 1 |
| Dst_addr | str | ⚪ | 目标IP地址 | "192.0.1.0" |
| Increment | str | ⚪ | 目标地址增量 | "0.0.0.1" |
| Enable_my_discriminator | bool | ⚪ | 是否指定会话标识符 | True |
| My_discriminator | int | ⚪ | 标识符起始值 | 1 |
| My_discriminator_increment | int | ⚪ | 标识符增量 | 1 |
| Session_type | str | ⚪ | 会话类型: [ipv4] | "ipv4" |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPV6Router.BfdCreateIndependentSession(
    Number_of_sessions=10,
    Dst_addr='192.168.1.100'
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 15. BfdGetIndependentSession

**方法功能**: 获取BFD Independent Sessions配置

**入口参数**: 无

**出口参数**: 成功返回rp_info_data,失败返回False

**Python示例**:
```python
sessions = BGPV6Router.BfdGetIndependentSession()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 16. BfdEditIndependentSession

**方法功能**: 修改BFD Independent Sessions

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Session_Id | str | ✅ | IndependentSession的ID,如: 386B5 | - |
| Active | bool | ⚪ | 是否启用会话 | - |
| Number_of_sessions | int | ⚪ | 会话数 | - |
| Dst_addr | str | ⚪ | 目标IP地址 | - |
| Increment | str | ⚪ | 目标地址增量 | - |
| Enable_my_discriminator | bool | ⚪ | 是否指定标识符 | - |
| My_discriminator | int | ⚪ | 标识符起始值 | - |
| My_discriminator_increment | int | ⚪ | 标识符增量 | - |
| Session_type | str | ⚪ | 会话类型: [ipv4] | - |

**出口参数**: 成功返回True,失败/Session_Id不存在返回False

**Python示例**:
```python
BGPV6Router.BfdEditIndependentSession(
    Session_Id='123456',
    Dst_addr='192.168.1.100'
)
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 17. BfdDeleteIndependentSession

**方法功能**: 删除BFD Independent Sessions

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Session_Id | str | ⚪ | IndependentSession的ID,不指定则删除全部 | - |

**出口参数**: 成功返回True,失败/Session_Id不存在返回False

**Python示例**:
```python
# 删除指定Session
BGPV6Router.BfdDeleteIndependentSession(Session_Id='123456')

# 删除全部Session
BGPV6Router.BfdDeleteIndependentSession()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-17

---

### 18. Bfd_Start

**方法功能**: 启动DeviceBlock的BFD协议

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPV6Router.Bfd_Start()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

### 19. Bfd_Stop

**方法功能**: 停止DeviceBlock的BFD协议

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPV6Router.Bfd_Stop()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

## 使用说明

### 基本流程

1. **创建BGPv6 Router**: 通过Port.CreateRouter()创建BGPv6 Router对象
2. **配置BGPv6会话**: 使用BgpV6SetSession配置基本参数
3. **创建路由块**: 使用BgpV6CreateRouteBlock添加IPv6路由
4. **发布路由**: 使用BgpV6AdvertiseRouteBlock发布路由
5. **启用Router**: 使用BgpV6Enable启用BGPv6仿真

### SR-TE Policy配置

BGPv6支持SR-TE Policy路由配置:
```python
# 创建SR-TE Policy路由
bgpv6router.BgpV6CreateSRTEPolicyRoutes(
    BlockName="srtepolicy",
    policycolor=100,
    ipv6endpoint="2001::1",
    ipv6bindingsid="2002::1"
)
```

### BFD联动流程

1. **创建BFD会话**: CreateBfdSession()
2. **配置BFD参数**: BfdSetRouteBlock()
3. **创建Independent Sessions**: BfdCreateIndependentSession()
4. **启动BFD**: Bfd_Start()

### AddressFamily支持

- **ipv6**: 标准IPv6路由(默认)
- **ipv4**: IPv4路由(通过BGPv6发布)
- **flowspec_ipv6**: IPv6 Flow Specification
- **flowspec_ipv4**: IPv4 Flow Specification(暂不支持)
- **evpn_mac_ipType2**: EVPN MAC/IP Advertisement Route
- **evpn_mac_ipType3**: EVPN Inclusive Multicast Ethernet Tag Route
- **evpn_mac_ipType5**: EVPN IP Prefix Route
- **sr_te_policy**: Segment Routing Traffic Engineering Policy

### VLAN支持

BGPv6支持单层和双层VLAN封装:
- **单层VLAN**: 配置VlanType1, VlanId1
- **双层VLAN**: 配置VlanType1/VlanId1(外层) + VlanType2/VlanId2(内层)

---

## 注意事项

1. **参数大小写**: 所有参数忽略大小写
2. **IPv6地址格式**: 必须使用完整的IPv6地址格式,如 "2003:be5b::1"
3. **AddressFamily**: 建议明确指定AddressFamily参数,默认为"ipv6"
4. **flowspec_ipv4**: BGPv6暂不支持创建flowspec_ipv4类型的路由
5. **AS_PATH格式**: AS_PATH必须使用列表格式,如: [1, [10]]
6. **VLAN配置**: 支持单层和双层VLAN封装,VLAN类型为枚举值
7. **BFD Session**: 可以在CreateRouter时通过Ospf_Bfd_enable=True启用,也可以后续调用CreateBfdSession()
8. **SR-TE Policy**: 需要使用专门的BgpV6CreateSRTEPolicyRoutes方法创建

---

## 与BGPv4的主要区别

| 特性 | BGPv4 | BGPv6 |
|-----|-------|-------|
| IP地址族 | IPv4 | IPv6 |
| 地址格式 | 点分十进制 | 冒号分隔十六进制 |
| 默认AddressFamily | ipv4 | ipv6 |
| Router ID | IPv4地址 | IPv6地址 |
| SR-TE支持 | 支持 | 支持 |
| VLAN封装 | 支持 | 支持 |
| BFD联动 | 支持 | 支持 |

---

**文档版本**: 1.0
**最后更新**: 2025-08-20
**维护人员**: jiangxue(19310), liuzhihui(12041), wanglin(ys43730), xiehaijun(xys48878)
