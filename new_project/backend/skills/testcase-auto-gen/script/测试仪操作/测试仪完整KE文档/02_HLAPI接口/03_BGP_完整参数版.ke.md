---
tags: [test-automation, testmaster, hlapi, bgp]
keywords: [BGP, bgpv4_session, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.bgp.bgpv4_session
category: HLAPI接口
source: 测试仪源文档
---

# BGP (bgpv4_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.bgp.bgpv4_session`
**基类**: `STMAutoNode`
**描述**: BGPv4协议Router类,用于配置和管理BGPv4协议仿真,包括路由发布、撤销、BFD联动等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | BgpV4SetSession | 配置BGPv4 Router属性 |
| 2 | BgpV4CreateRouteBlock | 添加地址池路由到BGP Router |
| 3 | BgpV4CreateFlowSpecSubitemType | 添加flowspec_ipv4 SubitemType |
| 4 | BgpV4AdvertiseRouteBlock | 发布BGP Router路由 |
| 5 | BgpV4WithdrawRouteBlock | 撤销已发布的路由 |
| 6 | BgpV4DeleteRouteBlock | 删除BGP Router地址池路由 |
| 7 | BgpV4Enable | 启用BGP Router仿真 |
| 8 | BgpV4Disable | 禁用BGP Router仿真 |
| 9 | BgpV4SetRouteBlock | 配置BGP Router地址池路由属性 |
| 10 | CreateBfdSession | 在DeviceBlock上添加BFD协议配置 |
| 11 | BfdDeleteRouteBlock | 删除指定DeviceBlock的BFD协议配置 |
| 12 | BfdGetRouteBlock | 获取指定DeviceBlock的BFD协议配置 |
| 13 | BfdSetRouteBlock | 修改指定DeviceBlock的BFD协议配置 |
| 14 | BfdCreateIndependentSession | 添加BFD Independent Sessions |
| 15 | BfdGetIndependentSession | 获取BFD Independent Sessions配置 |
| 16 | BfdEditIndependentSession | 修改BFD Independent Sessions |
| 17 | BfdDeleteIndependentSession | 删除BFD Independent Sessions |
| 18 | Bfd_Start | 启动DeviceBlock的BFD协议 |
| 19 | Bfd_Stop | 停止DeviceBlock的BFD协议 |

---

## 方法详细说明

### 1. BgpV4SetSession

**方法功能**: 配置BGPv4 Router属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| AS_NUMBER | int | ✅ | 本地AS号,范围: 1-65535 | - |
| AS_TYPE | str | ✅ | AS类型,可选值: 4Byte, 2Byte | "4Byte" |
| DUT_IP | str | ✅ | DUT的IP地址 | - |
| IP_ADDR | str | ✅ | 本地IP地址 | - |
| PREFIX_LEN | int | ✅ | IP地址前缀长度 | - |
| HOLD_TIME | int | ⚪ | Hold时间(秒) | 180 |
| KEEP_ALIVE | int | ⚪ | KeepAlive时间(秒) | 60 |
| UPDATE_INTERVAL | int | ⚪ | Update间隔时间(毫秒) | 1000 |
| UPDATE_INTERVAL_JITTER | int | ⚪ | Update间隔抖动时间(毫秒) | 500 |
| MD5_ENABLE | bool | ⚪ | 是否启用MD5认证 | False |
| MD5_KEY | str | ⚪ | MD5认证密钥 | - |
| BgpIdentifier | str | ⚪ | BGP标识符(IP地址) | - |
| DOWN | bool | ⚪ | 是否将BGP Router设置为Down状态 | False |
| RouteRefreshEnable | bool | ⚪ | 是否启用Route Refresh | True |
| GracefulRestartEnable | bool | ⚪ | 是否启用优雅重启 | False |
| GracefulRestartTime | int | ⚪ | 优雅重启时间(秒) | 90 |
| RestartTime | int | ⚪ | 重启时间(秒) | 90 |
| LONG_LIVED_GRACEFUL_RESTART | bool | ⚪ | 是否启用长生命周期优雅重启 | False |
| LLGR_REST_TIME | int | ⚪ | LLGR重启时间 | 16777215 |
| AllowLocalAS | bool | ⚪ | 是否允许本地AS | False |
| LocalAS | int | ⚪ | 本地AS号 | 0 |
| LocalASPrepend | bool | ⚪ | 是否前置本地AS | False |
| ReplaceLocalAS | bool | ⚪ | 是否替换本地AS | False |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV4SetSession(
    AS_NUMBER=65000,
    AS_TYPE="4Byte",
    DUT_IP="192.168.1.1",
    IP_ADDR="192.168.1.2",
    PREFIX_LEN=24,
    HOLD_TIME=180,
    KEEP_ALIVE=60,
    MD5_ENABLE=True,
    MD5_KEY="testkey"
)
```

**作者**: liuzhihui 12041, wanglin ys43730
**日期**: 2025-01-14, 2025-08-20

---

### 2. BgpV4CreateRouteBlock

**方法功能**: 添加地址池路由到BGP Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | BGP地址池的名称标识,要求唯一 | - |
| AddressFamily | str | ⚪ | Routes类型,可选值: ipv4, ipv6, flowspec_ipv4, flowspec_ipv6, evpn_mac_ipType2, evpn_mac_ipType3, evpn_mac_ipType5, sr_te_policy | "ipv4" |

#### IPv4 Routes & IPv6 Routes 参数

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| usenexthop | bool | ⚪ | 是否使用指定下一跳 | - |
| nexthop | str | ⚪ | 到公布目的地址的路径下一跳 | - |
| Active | bool | ⚪ | 是否active | - |
| AS_PATH/aspath | list | ⚪ | AS_PATH属性,格式: [type, [value1, value2, ...]], type: 1=AS_Set, 2=AS_Sequence, 3=Confed_Sequence, 4=Confed_Set | - |
| ASSET | int | ⚪ | Path_type值 | 1 |
| MED | int | ⚪ | 影响流入AS的业务,越小越优先 | - |
| Origin | int/str | ⚪ | ORIGIN属性: 0/IGP, 1/EGP, 2/INCOMPLETE | - |
| FirstRoute | str | ✅ | RouteBlock的起始地址,形如: 1.0.0.0 | - |
| PrefixLen | int | ✅ | RouteBlock的前缀长度 | - |
| RouteNum | int | ✅ | RouteBlock的条目数量 | - |
| RouteStep | int | ⚪ | RouteBlock的步长 | - |
| nexthopincrement | str | ⚪ | 下一跳增量 | - |
| local_pref | int | ⚪ | 本地优先级,仅用在本地AS内,值越大越优先 | - |
| CommunityValue | list | ⚪ | Community值列表,格式: ["1:1", "LOCAL_AS", "NO_ADVERTISE", "NO_EXPORT"] | - |
| CommunityIncrement | list | ⚪ | Community增量,格式: ["1:1"] | - |
| CommunityPerBlockCount | int | ⚪ | 每个Block的Community数量 | 1 |
| as_path_incr | str | ⚪ | AS_PATH增量 | - |
| as_path_router | int | ⚪ | AS_PATH Router | - |
| as_path_count | int | ⚪ | AS_PATH计数 | - |
| subAFI | str | ⚪ | SubAFI类型: ["unicast", "vpn"] | - |
| VpnVrfRouteDistinguisher | str | ⚪ | VPN VRF RD,subAFI="vpn"时有效 | "100:1" |
| VpnVrfRouteTarget | str | ⚪ | VPN VRF RT,subAFI="vpn"时有效 | "100:1" |
| VpnVrfRouteDistinguisherStep | str | ⚪ | VPN VRF RD步长,subAFI="vpn"时有效 | "0:1" |
| VpnVrfRouteTargetStep | str | ⚪ | VPN VRF RT步长,subAFI="vpn"时有效 | "0:1" |
| VpnVrfCount | int | ⚪ | VPN VRF数量,subAFI="vpn"时有效 | 1 |
| VpnVrfSiteofOrigin | str | ⚪ | VPN VRF Site of Origin,subAFI="vpn"时有效 | "1:1" |
| routename | str | ⚪ | 路由名称 | - |

#### IPv4 Flow Specs 与 IPv6 Flow Specs 通用参数

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| flowsubafi | str | ⚪ | FlowSpec SubAFI: ["flowspec", "flowspecVpn"] | - |
| floworigin | str | ⚪ | FlowSpec Origin: ["igp", "egp", "incomplete"] | - |
| flowpath | list | ⚪ | FlowSpec路径,如: [1] | - |
| flowpathincrement | list | ⚪ | FlowSpec路径增量,如: [1] | - |
| flowpathcount | int | ⚪ | FlowSpec路径计数,范围: 0-65535 | - |
| flowasset | int | ⚪ | FlowSpec AS类型,范围: 0-3 | - |
| flowmed | int | ⚪ | FlowSpec MED,范围: 0-4294967295 | - |
| flowmedincrement | int | ⚪ | FlowSpec MED增量,范围: 0-4294967295 | - |
| flowlocalpref | int | ⚪ | FlowSpec Local Pref,范围: 0-4294967295 | - |
| flowlocalprefincrement | int | ⚪ | FlowSpec Local Pref增量,范围: 0-4294967295 | - |
| flowvrfroutedistinguisher | str | ⚪ | FlowSpec VRF RD,如: "100:1" | - |
| flowvrfroutedistinguisherstep | list | ⚪ | FlowSpec VRF RD步长,如: ["100:1"] | - |
| flowvrfroutetarget | str | ⚪ | FlowSpec VRF RT,如: "0:1" | - |
| flowvrfroutetargetstep | list | ⚪ | FlowSpec VRF RT步长,如: ["0:1"] | - |
| flowvrfcount | int | ⚪ | FlowSpec VRF计数,范围: 0-4294967295 | - |
| flowvrfsiteoforigin | str | ⚪ | FlowSpec VRF Site of Origin | - |
| flowextendedcommunity | list | ⚪ | FlowSpec扩展Community | - |
| clusterid | list | ⚪ | Cluster ID列表 | - |

#### IPv4 Flow Specs 特有参数

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| TrafficRateEnable | bool | ⚪ | 是否启用流量速率 | - |
| TrafficRateAsNumber | int | ⚪ | 流量速率数值,范围: 0-65535 | - |
| TrafficRate | int | ⚪ | 流量速率,范围: 0-4294967295 | - |
| TrafficActionEnable | bool | ⚪ | 是否启用流量动作 | - |
| TrafficActionSample | bool | ⚪ | 流量动作Sample | - |
| TrafficActionTermimate | bool | ⚪ | 流量动作Terminate | - |
| RedirectEnable | bool | ⚪ | 是否启用重定向 | - |
| RedirectTraget | str | ⚪ | 重定向目标 | - |
| TrafficMarkingEnable | bool | ⚪ | 是否启用流量标记 | - |
| TrafficMarkingDSCP | str | ⚪ | 流量标记DSCP | - |
| RedirectToIpNextHopEnable | bool | ⚪ | 是否启用重定向到IP下一跳 | - |
| RedirectToIpNextHop | str | ⚪ | 重定向到IP下一跳,IPv4地址,如: 192.0.1.0 | - |
| RedirectToIpNextHopCopy | bool | ⚪ | 是否复制重定向到IP下一跳 | - |
| RedirectToIpNextHopAdvertise | str | ⚪ | 重定向到IP下一跳发布方式 | - |
| ComponentTypes | list | ⚪ | 组件类型列表: ['0','1','3'...'11'],对应12种类型 | - |
| DstPrefixType | str | ⚪ | 目的前缀类型: increment或list | - |
| DstPrefixValue | str/list | ⚪ | 目的前缀值,increment时为IPv4地址,list时为IPv4地址数组 | - |
| DstPrefixLen | int | ⚪ | 目的前缀长度 | - |
| DstPrefixCount | int | ⚪ | 目的前缀数量 | - |
| DstPrefixStep | int | ⚪ | 目的前缀步长 | - |
| SrcPrefixType | str | ⚪ | 源前缀类型: increment或list | - |
| SrcPrefixValue | str/list | ⚪ | 源前缀值,increment时为IPv4地址,list时为IPv4地址数组 | - |
| SrcPrefixLen | int | ⚪ | 源前缀长度 | - |
| SrcPrefixCount | int | ⚪ | 源前缀数量 | - |
| SrcPrefixStep | int | ⚪ | 源前缀步长 | - |

#### IPv6 Flow Specs 特有参数

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Ipv6FlowspecComponent | list | ⚪ | IPv6 FlowSpec组件: ['0','1'],对应2种类型 | - |
| Ipv6FlowspecActions | list | ⚪ | IPv6 FlowSpec动作: ['0','1'] | - |
| RedirectIpv6RouteTarget | str | ⚪ | 重定向IPv6 Route Target,如: "2001::1:1" | - |
| Ipv6FlowSpecsNextHop | str | ⚪ | IPv6 FlowSpec下一跳,如: "2000::1" | - |
| Ipv6FlowSpecsCopy | bool | ⚪ | 是否复制IPv6 FlowSpec | - |
| Ipv6FlowSpecsAdver | str | ⚪ | IPv6 FlowSpec发布方式: ["ext_communit", "NLRI"] | - |
| Ipv6FlowSpecsdstprefix | str | ⚪ | IPv6 FlowSpec目的前缀,如: "2000::1" | - |
| Ipv6FlowSpecsdstprefixlen | int | ⚪ | IPv6 FlowSpec目的前缀长度,范围: 0-128 | - |
| Ipv6FlowSpecsdstprefixoffset | int | ⚪ | IPv6 FlowSpec目的前缀偏移,范围: 0-128 | - |
| Ipv6FlowSpecsdstprefixcount | int | ⚪ | IPv6 FlowSpec目的前缀数量,范围: 0-65535 | - |
| Ipv6FlowSpecsdstprefixincrement | int | ⚪ | IPv6 FlowSpec目的前缀增量,范围: 0-4294967295 | - |
| Ipv6FlowSpecssrcprefix | str | ⚪ | IPv6 FlowSpec源前缀,如: "2000::1" | - |
| Ipv6FlowSpecssrcprefixlen | int | ⚪ | IPv6 FlowSpec源前缀长度,范围: 0-128 | - |
| Ipv6FlowSpecssrcprefixoffset | int | ⚪ | IPv6 FlowSpec源前缀偏移,范围: 0-128 | - |
| Ipv6FlowSpecssrcprefixcount | int | ⚪ | IPv6 FlowSpec源前缀数量,范围: 0-65535 | - |
| Ipv6FlowSpecssrcprefixincrement | int | ⚪ | IPv6 FlowSpec源前缀增量,范围: 0-4294967295 | - |

#### EVPN Type 2 (MAC/IP Advertisement Route) 参数

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| EvpnActive | bool | ⚪ | EVPN是否激活 | True |
| atomic | bool | ⚪ | 是否原子聚合 | False |
| routename | str | ⚪ | 路由名称 | "" |
| aggregatoras | str | ⚪ | 聚合AS | "" |
| aggregatorip | str | ⚪ | 聚合IP | "" |
| community | str | ⚪ | Community | "" |
| EvpnOrigin | int | ⚪ | EVPN Origin: 0=IGP, 1=EGP, 2=INCOMPLETE | - |
| originatorid | str | ⚪ | Originator ID | "" |
| EvpnAsPath | str | ⚪ | EVPN AS Path | "" |
| EvpnNextHop | str | ⚪ | EVPN下一跳,IPv4地址 | "" |
| ipv6nexthop | str | ⚪ | IPv6下一跳 | "" |
| ipv6linklocalnexthop | str | ⚪ | IPv6链路本地下一跳 | "" |
| vrfroutetarget | str | ⚪ | VRF Route Target | "100:1" |
| vrfroutedistinguisher | str | ⚪ | VRF Route Distinguisher | "10.1.1.1:1" |
| vrfroutedistinguisherstep | str | ⚪ | VRF RD步长 | "0:1" |
| vrfroutetargetstep | str | ⚪ | VRF RT步长 | "0:1" |
| ethernetsegmenttype | str | ⚪ | 以太网段类型 | "0" |
| ethernetsegmentidentifier | str | ⚪ | 以太网段标识符 | "00:00:00:00:00:00:00:00:00" |
| ethernettagid | int | ⚪ | 以太网标签ID | - |
| numberofroutes | int | ⚪ | 路由数量 | - |
| startmacaddress | str | ⚪ | 起始MAC地址 | "00:00:00:00:00:01" |
| networkcount | int | ⚪ | 网络数量 | - |
| macincrementstep | str | ⚪ | MAC增量步长 | "00:00:00:00:00:01" |
| endmacaddress | str | ⚪ | 结束MAC地址 | "" |
| routelabelassignment | str | ⚪ | 路由标签分配 | "" |
| associatedip | str | ⚪ | 关联IP | "none" |
| evicount | int | ⚪ | EVI数量 | - |
| vpnparameterdistributiontype | str | ⚪ | VPN参数分布类型 | "" |
| dataplaneencapsulation | str | ⚪ | 数据平面封装 | "0" |
| encapsulationlabel | int | ⚪ | 封装标签 | 0 |
| encapsulationlabelstep | int | ⚪ | 封装标签步长 | 0 |
| startipv4address | str | ⚪ | 起始IPv4地址 | "" |
| startipv6address | str | ⚪ | 起始IPv6地址 | "" |
| ipv4incrementstep | str | ⚪ | IPv4增量步长 | "" |
| ipv6incrementstep | str | ⚪ | IPv6增量步长 | "" |
| endipv4address | str | ⚪ | 结束IPv4地址 | "" |
| endipv6address | str | ⚪ | 结束IPv6地址 | "" |
| macmobility | bool | ⚪ | MAC移动性 | True |
| stickystatic | str | ⚪ | 静态粘滞 | "false" |
| mplslabel2 | str | ⚪ | MPLS标签2 | "false" |
| encapsulationlabel2 | str | ⚪ | 封装标签2 | "" |
| encapsulatio_label2step | str | ⚪ | 封装标签2步长 | "" |
| includeroutermac | bool | ⚪ | 是否包含路由器MAC | False |
| routermacaddress | str | ⚪ | 路由器MAC地址 | "" |
| includedefaultgateway | bool | ⚪ | 是否包含默认网关 | False |
| custommplslabel | bool | ⚪ | 是否自定义MPLS标签 | False |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# IPv4路由示例
aspath = [1, [100, 200]]
BGPRouter1.BgpV4CreateRouteBlock(
    BlockName="block1",
    AddressFamily="ipv4",
    FirstRoute="211.1.1.0",
    PrefixLen=32,
    RouteNum=100,
    nexthop="10.1.1.1",
    aspath=aspath
)

# EVPN Type2示例
BGPRouter1.BgpV4CreateRouteBlock(
    BlockName="evpn_block1",
    AddressFamily="evpn_mac_ipType2",
    startmacaddress="00:00:00:00:00:01",
    numberofroutes=100,
    ethernettagid=100
)
```

**作者**: liuzhihui 12041, wanglin ys43730
**日期**: 2025-01-14, 2025-08-20

---

### 3. BgpV4CreateFlowSpecSubitemType

**方法功能**: 添加flowspec_ipv4 SubitemType

**入口参数**: 参考BgpV4CreateRouteBlock中IPv4 Flow Specs相关参数

**出口参数**: 成功返回True,失败返回False

---

### 4. BgpV4AdvertiseRouteBlock

**方法功能**: 发布BGP Router路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 要发布的地址池名称 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV4AdvertiseRouteBlock(BlockName="block1")
```

**作者**: liuzhihui 12041
**日期**: 2025-01-14

---

### 5. BgpV4WithdrawRouteBlock

**方法功能**: 撤销已发布的路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 要撤销的地址池名称 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV4WithdrawRouteBlock(BlockName="block1")
```

**作者**: liuzhihui 12041
**日期**: 2025-01-14

---

### 6. BgpV4DeleteRouteBlock

**方法功能**: 删除BGP Router地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 要删除的地址池名称 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV4DeleteRouteBlock(BlockName="block1")
```

**作者**: liuzhihui 12041
**日期**: 2025-01-14

---

### 7. BgpV4Enable

**方法功能**: 启用BGP Router仿真

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV4Enable()
```

**作者**: liuzhihui 12041
**日期**: 2025-01-14

---

### 8. BgpV4Disable

**方法功能**: 禁用BGP Router仿真

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
BGPRouter1.BgpV4Disable()
```

**作者**: liuzhihui 12041
**日期**: 2025-01-14

---

### 9. BgpV4SetRouteBlock

**方法功能**: 配置BGP Router地址池路由属性

**入口参数**: 与BgpV4CreateRouteBlock相同,支持所有AddressFamily类型的参数

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
aspath = [1, [100, 200]]
BGPRouter1.BgpV4SetRouteBlock(
    BlockName="block1",
    AddressFamily="ipv4",
    FirstRoute="211.1.1.0",
    PrefixLen=32,
    RouteNum=100,
    nexthop="10.1.1.1",
    aspath=aspath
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
BGPV4Router.CreateBfdSession()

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
BGPV4Router.BfdDeleteRouteBlock()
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
bfd_config = BGPV4Router.BfdGetRouteBlock()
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
BGPV4Router.BfdSetRouteBlock(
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
BGPV4Router.BfdCreateIndependentSession(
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
sessions = BGPV4Router.BfdGetIndependentSession()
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
BGPV4Router.BfdEditIndependentSession(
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
BGPV4Router.BfdDeleteIndependentSession(Session_Id='123456')

# 删除全部Session
BGPV4Router.BfdDeleteIndependentSession()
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
BGPV4Router.Bfd_Start()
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
BGPV4Router.Bfd_Stop()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-14

---

## 使用说明

### 基本流程

1. **创建BGP Router**: 通过Port.CreateRouter()创建BGP Router对象
2. **配置BGP会话**: 使用BgpV4SetSession配置基本参数
3. **创建路由块**: 使用BgpV4CreateRouteBlock添加路由
4. **发布路由**: 使用BgpV4AdvertiseRouteBlock发布路由
5. **启用Router**: 使用BgpV4Enable启用BGP仿真

### BFD联动流程

1. **创建BFD会话**: CreateBfdSession()
2. **配置BFD参数**: BfdSetRouteBlock()
3. **创建Independent Sessions**: BfdCreateIndependentSession()
4. **启动BFD**: Bfd_Start()

### AddressFamily支持

- **ipv4**: 标准IPv4路由
- **ipv6**: 标准IPv6路由
- **flowspec_ipv4**: IPv4 Flow Specification
- **flowspec_ipv6**: IPv6 Flow Specification
- **evpn_mac_ipType2**: EVPN MAC/IP Advertisement Route
- **evpn_mac_ipType3**: EVPN Inclusive Multicast Ethernet Tag Route
- **evpn_mac_ipType5**: EVPN IP Prefix Route
- **sr_te_policy**: Segment Routing Traffic Engineering Policy

---

## 注意事项

1. **参数大小写**: 所有参数忽略大小写
2. **AddressFamily**: 建议明确指定AddressFamily参数
3. **AS_PATH格式**: AS_PATH必须使用列表格式 [type, [value1, value2, ...]]
4. **VPN参数**: 使用subAFI="vpn"时,必须配置VpnVrfRouteDistinguisher和VpnVrfRouteTarget
5. **BFD Session**: 可以在CreateRouter时通过Ospf_Bfd_enable=True启用,也可以后续调用CreateBfdSession()
6. **Session_Id**: Independent Session的ID格式类似"386B5",是系统生成的唯一标识符

---

**文档版本**: 1.0
**最后更新**: 2025-08-20
**维护人员**: liuzhihui(12041), wanglin(ys43730), xiehaijun(xys48878)
