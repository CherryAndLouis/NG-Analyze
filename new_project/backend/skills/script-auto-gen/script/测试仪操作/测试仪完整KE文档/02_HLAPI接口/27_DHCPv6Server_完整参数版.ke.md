---
tags: [test-automation, testmaster, hlapi, dhcpv6, dhcp]
keywords: [DHCPv6, dhcpv6server, TestMaster, HLAPI, PD, Prefix Delegation]
priority: high
module: testmaster.hlapi.dhcpv6.dhcpv6server
category: HLAPI接口
source: 测试仪源文档
---

# DHCPv6Server (dhcpv6server) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.dhcpv6.dhcpv6server`
**基类**: `STMAutoNode`
**描述**: DHCPv6服务器类,用于模拟DHCPv6 Server行为,为DHCPv6客户端分配IPv6地址、前缀(PD)等网络配置参数

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | SetSession | 配置DHCPv6 Server属性 |
| 2 | Enable | 使能DHCPv6 Server |
| 3 | Disable | 去使能DHCPv6 Server |
| 4 | Abort | 中止DHCPv6 Server |
| 5 | ReconfigureRenew | 强制客户端重新续租(Forcerenew) |
| 6 | ReconfigureRebind | 重新配置重绑定 |
| 7 | ServerView | 查看服务器会话信息 |
| 8 | ClearStats | 清除DHCPv6统计信息 |
| 9 | RetrieveRouterStats | 获取DHCPv6统计信息 |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置DHCPv6 Server属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | 模拟的主机数量 | - |
| LocalMac | str | ⚪ | 客户端MAC地址 | - |
| LocalMacModifier | str | ⚪ | 当主机数大于1时MAC地址变化方式 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| EmulationMode | str | ⚪ | 仿真模式: dhcpv6/dhcpv6_pd | dhcpv6 |
| active | bool | ⚪ | 是否使能DHCPv6 Server | - |
| prefertime | int | ⚪ | 首选生命周期(秒) | - |
| validtime | int | ⚪ | 有效生命周期(秒) | - |
| renetime | float | ⚪ | 续租时间(T1) | - |
| rebindtime | float | ⚪ | 重绑定时间(T2) | - |
| prefixpoollen | int | ⚪ | 前缀池前缀长度 | - |
| prefixperserver | int | ⚪ | 每个服务器的前缀池数量 | - |
| prefixpoolstart | str | ⚪ | 前缀池起始地址 | - |
| prefixpoolstep | str | ⚪ | 前缀池步长 | - |
| prepoolstepserver | str | ⚪ | 每个服务器的前缀池步长 | - |
| addrpoollen | int | ⚪ | 地址池前缀长度 | - |
| addrpoolperserver | int | ⚪ | 每个服务器的地址池数量 | - |
| addrpoolstartaddress | str | ⚪ | 地址池起始地址 | - |
| addrpoolstepserver | str | ⚪ | 每个服务器的地址池步长 | - |
| addrpoolhoststep | str | ⚪ | 地址池主机步长 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
dhcpv6host1.SetSession(
    EmulationMode="Ipv6",
    Count=1,
    LocalMac="00:10:94:00:00:02"
)

# 完整配置
dhcpv6server.SetSession(
    Count=100,
    LocalMac="00:10:94:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    EmulationMode="dhcpv6",
    active=True,
    prefertime=604800,
    validtime=2592000
)

# 前缀委派(PD)模式配置
dhcpv6server.SetSession(
    Count=50,
    EmulationMode="dhcpv6_pd",
    prefixpoollen=64,
    prefixperserver=1,
    prefixpoolstart="2001:db8::",
    prefixpoolstep="::1:0:0",
    prepoolstepserver="::1:0:0"
)

# 地址池配置
dhcpv6server.SetSession(
    Count=100,
    EmulationMode="dhcpv6",
    addrpoollen=64,
    addrpoolperserver=100,
    addrpoolstartaddress="2001:db8:1::1",
    addrpoolstepserver="::1:0:0",
    addrpoolhoststep="::1"
)

# 带VLAN配置
dhcpv6server.SetSession(
    Count=50,
    LocalMac="00:10:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN配置
dhcpv6server.SetSession(
    Count=50,
    LocalMac="00:10:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)

# 完整生命周期配置
dhcpv6server.SetSession(
    Count=100,
    EmulationMode="dhcpv6",
    prefertime=604800,      # 7天
    validtime=2592000,      # 30天
    renetime=1209600,       # T1: 14天
    rebindtime=2160000      # T2: 25天
)
```

**作者**: wanglin 43730
**日期**: 2025-08-01

---

### 2. Enable

**方法功能**: 使能DHCPv6 Server

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 使能DHCPv6 Server
dhcpv6server.Enable()

# 仅配置不下发
dhcpv6server.Enable(ApplyFlag=False)
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

### 3. Disable

**方法功能**: 去使能DHCPv6 Server

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 去使能DHCPv6 Server
dhcpv6server.Disable()
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

### 4. Abort

**方法功能**: 中止DHCPv6 Server(action_abort_server)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 中止DHCPv6 Server
dhcpv6server.Abort()
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

### 5. ReconfigureRenew

**方法功能**: 强制客户端重新续租(action_reconfigure_renew),通过发送FORCERENEW报文强制所有DHCPv6客户端重新申请地址

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 强制所有客户端重新续租
dhcpv6server.ReconfigureRenew()
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

### 6. ReconfigureRebind

**方法功能**: 重新配置重绑定(action_reconfigure_rebind),重新DHCPv6 Server的仿真

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 重新配置重绑定
dhcpv6server.ReconfigureRebind()
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

### 7. ServerView

**方法功能**: 查看服务器会话信息(view_server_session_info)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 查看服务器会话信息
dhcpv6server.ServerView()
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

### 8. ClearStats

**方法功能**: 清除DHCPv6统计信息,为下次统计做准备

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 清除统计信息
dhcpv6server.ClearStats()
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

### 9. RetrieveRouterStats

**方法功能**: 获取DHCPv6 Server统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ClientDUID | str | ⚪ | 客户端DUID | - |
| ClientType | str | ⚪ | 客户端类型 | - |
| PrefixLength | str | ⚪ | 前缀长度 | - |
| ClientIPv6Addr | str | ⚪ | 客户端IPv6地址 | - |
| Lease | str | ⚪ | 租期 | - |
| LeaseLeft | str | ⚪ | 剩余租期 | - |

**出口参数**: 成功返回统计值,失败返回False

**Python示例**:
```python
# 获取客户端DUID
duid = dhcpv6server.RetrieveRouterStats(ClientDUID="ClientDUID")

# 获取客户端IPv6地址
ipv6_addr = dhcpv6server.RetrieveRouterStats(ClientIPv6Addr="ClientIPv6Addr")

# 获取租期信息
lease = dhcpv6server.RetrieveRouterStats(Lease="Lease")
lease_left = dhcpv6server.RetrieveRouterStats(LeaseLeft="LeaseLeft")

# 获取前缀长度
prefix_len = dhcpv6server.RetrieveRouterStats(PrefixLength="PrefixLength")

# 获取多个统计
stats = dhcpv6server.RetrieveRouterStats(
    ClientDUID="ClientDUID",
    ClientIPv6Addr="ClientIPv6Addr",
    LeaseLeft="LeaseLeft"
)
```

**作者**: wanglin 43730
**日期**: 2025-08-08

---

## 使用说明

### DHCPv6协议概述

DHCPv6(Dynamic Host Configuration Protocol for IPv6)用于为IPv6主机自动分配IPv6地址和前缀。

#### DHCPv6模式对比

| 模式 | 描述 | 分配内容 | 典型应用 |
|-----|------|---------|---------|
| dhcpv6 | 地址分配模式 | IPv6地址(IA_NA) | 主机地址配置 |
| dhcpv6_pd | 前缀委派模式 | IPv6前缀(IA_PD) | 路由器前缀分配 |

#### DHCPv6报文类型

| 报文类型 | 方向 | 功能 |
|---------|------|------|
| Solicit | Client → Server | 客户端请求服务器 |
| Advertise | Server → Client | 服务器响应请求 |
| Request | Client → Server | 客户端请求配置 |
| Reply | Server → Client | 服务器回复配置 |
| Confirm | Client → Server | 客户端确认地址 |
| Decline | Client → Server | 客户端拒绝地址 |
| Release | Client → Server | 客户端释放地址 |
| Rebind | Client → Server | 客户端重新绑定 |
| Information-request | Client → Server | 请求其他配置 |
| Forcerenew | Server → Client | 服务器强制续租 |
| Reconfigure | Server → Client | 服务器重新配置 |

### 基本使用流程

1. **创建DHCPv6 Server**: 通过Port.CreateDhcpv6Server()创建
2. **配置参数**: 使用SetSession配置DHCPv6 Server
3. **使能Server**: 使用Enable()使能DHCPv6 Server
4. **统计信息**: 使用RetrieveRouterStats获取统计信息
5. **清除统计**: 使用ClearStats()清除统计
6. **去使能**: 使用Disable()去使能

### 典型应用场景

```python
# 场景1: 基本DHCPv6 Server配置
# 1. 配置DHCPv6 Server
dhcpv6server.SetSession(
    Count=100,
    LocalMac="00:10:94:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    EmulationMode="dhcpv6",
    active=True
)

# 2. 使能DHCPv6 Server
dhcpv6server.Enable()

# 场景2: 前缀委派(PD)配置
# 1. 配置DHCPv6 Server(PD模式)
dhcpv6server.SetSession(
    Count=50,
    EmulationMode="dhcpv6_pd",
    prefixpoollen=64,
    prefixperserver=1,
    prefixpoolstart="2001:db8::",
    prefixpoolstep="::1:0:0",
    prepoolstepserver="::1:0:0",
    prefertime=604800,
    validtime=2592000
)

# 2. 使能DHCPv6 Server
dhcpv6server.Enable()

# 场景3: 地址池配置
# 1. 配置地址池
dhcpv6server.SetSession(
    Count=100,
    EmulationMode="dhcpv6",
    addrpoollen=64,
    addrpoolperserver=100,
    addrpoolstartaddress="2001:db8:1::1",
    addrpoolstepserver="::1:0:0",
    addrpoolhoststep="::1"
)

# 2. 使能DHCPv6 Server
dhcpv6server.Enable()

# 场景4: 带VLAN的DHCPv6 Server
# 1. 配置DHCPv6 Server(带单层VLAN)
dhcpv6server.SetSession(
    Count=50,
    LocalMac="00:10:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 2. 使能DHCPv6 Server
dhcpv6server.Enable()

# 场景5: 强制续租
# 1. 发送强制续租报文
dhcpv6server.ReconfigureRenew()

# 场景6: 统计信息获取
# 1. 清除统计
dhcpv6server.ClearStats()

# 2. 等待一段时间
time.sleep(60)

# 3. 获取统计信息
ipv6_addr = dhcpv6server.RetrieveRouterStats(ClientIPv6Addr="ClientIPv6Addr")
lease_left = dhcpv6server.RetrieveRouterStats(LeaseLeft="LeaseLeft")

print(f"Client IPv6 Address: {ipv6_addr}")
print(f"Lease Left: {lease_left}")

# 场景7: 服务器会话信息
# 1. 查看服务器会话信息
dhcpv6server.ServerView()

# 场景8: 重新配置重绑定
# 1. 重新配置重绑定
dhcpv6server.ReconfigureRebind()
```

### 地址池配置

DHCPv6 Server使用地址池为客户端分配IPv6地址:

```python
# 基本/64地址池
dhcpv6server.SetSession(
    Count=100,
    EmulationMode="dhcpv6",
    addrpoollen=64,
    addrpoolperserver=100,
    addrpoolstartaddress="2001:db8:1::1",
    addrpoolstepserver="::1:0:0",
    addrpoolhoststep="::1"
)
# 生成: 2001:db8:1::1, 2001:db8:1::2, ..., 2001:db8:1::100

# 大地址池
dhcpv6server.SetSession(
    Count=1000,
    EmulationMode="dhcpv6",
    addrpoollen=64,
    addrpoolperserver=1000,
    addrpoolstartaddress="2001:db8:1::1",
    addrpoolhoststep="::1"
)
# 生成: 2001:db8:1::1 到 2001:db8:1::1000
```

### 前缀委派(PD)配置

DHCPv6 PD用于为路由器分配IPv6前缀:

```python
# 基本/64前缀委派
dhcpv6server.SetSession(
    Count=50,
    EmulationMode="dhcpv6_pd",
    prefixpoollen=64,
    prefixperserver=1,
    prefixpoolstart="2001:db8::",
    prefixpoolstep="::1:0:0",
    prepoolstepserver="::1:0:0"
)
# 生成: 2001:db8::/64, 2001:db8:1:0::/64, ..., 2001:db8:32:0::/64

# /56前缀委派
dhcpv6server.SetSession(
    Count=100,
    EmulationMode="dhcpv6_pd",
    prefixpoollen=56,
    prefixpoolstart="2001:db8::",
    prefixpoolstep="::1:0:0:0"
)
# 生成: 2001:db8::/56, 2001:db8:1::/56, ..., 2001:db8:64::/56
```

### 生命周期配置

DHCPv6租期相关参数:

```python
# 基本生命周期配置
dhcpv6server.SetSession(
    Count=100,
    EmulationMode="dhcpv6",
    prefertime=604800,      # 首选生命周期: 7天
    validtime=2592000       # 有效生命周期: 30天
)

# 完整生命周期配置
dhcpv6server.SetSession(
    Count=100,
    EmulationMode="dhcpv6",
    prefertime=604800,      # 首选生命周期: 7天
    validtime=2592000,      # 有效生命周期: 30天
    renetime=1209600,       # T1(续租时间): 14天
    rebindtime=2160000      # T2(重绑定时间): 25天
)
```

### VLAN支持

DHCPv6 Server支持单层和双层VLAN:

```python
# 单层VLAN
dhcpv6server.SetSession(
    Count=50,
    LocalMac="00:10:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN(QinQ)
dhcpv6server.SetSession(
    Count=50,
    LocalMac="00:10:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)
```

### DHCPv6交互流程

```
客户端                              DHCPv6 Server
  |                                    |
  |------- Solicit ------------------>  |
  |                                    |
  |<------ Advertise ------------------  |
  |                                    |
  |------- Request ------------------->  |
  |                                    |
  |<------ Reply ---------------------  |
  |                                    |
```

### 租期续租流程

```
客户端                              DHCPv6 Server
  |                                    |
  | T1时刻 (renetime)                   |
  |------- Renew ---------------------->  |
  |<------ Reply ---------------------  |
  |                                    |
  | T2时刻 (rebindtime)                 |
  |------- Rebind --------------------->  | (广播)
  |<------ Reply ---------------------  |
  |                                    |
  | 有效生命周期到期                     |
  |------- Release -------------------->  |
  |                                    |
```

### Forcerenew流程

```
DHCPv6 Server                        客户端
  |                                    |
  |------- Forcerenew ---------------->  |
  |                                    |
  |<------ Renew ----------------------  |
  |                                    |
  |------- Reply -------------------->  |
  |                                    |
```

---

## 注意事项

1. **Count**: 必须指定DHCPv6 Server设备个数
2. **EmulationMode**: 必须明确指定模式(dhcpv6/dhcpv6_pd)
3. **地址池配置**: dhcpv6模式需要配置addrpoollen和addrpoolstartaddress
4. **前缀池配置**: dhcpv6_pd模式需要配置prefixpoollen和prefixpoolstart
5. **prefertime**: 首选生命周期应小于validtime
6. **validtime**: 有效生命周期应大于prefertime
7. **renetime**: T1通常设置为validtime的0.5倍
8. **rebindtime**: T2通常设置为validtime的0.8倍
9. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
10. **VlanIdModifier**: VLAN ID递增步长数量应与Count一致
11. **ApplyFlag**: Enable/Disable/Abort等支持ApplyFlag参数
12. **地址步长**: addrpoolhoststep必须正确配置
13. **前缀步长**: prefixpoolstep和prepoolstepserver必须正确配置
14. **ClearStats**: 获取统计前建议先清除旧统计

---

## DHCPv6 vs DHCPv4

| 特性 | DHCPv6 | DHCPv4 |
|-----|--------|-------|
| 协议 | UDP端口546/547 | UDP端口67/68 |
| 地址格式 | IPv6 | IPv4 |
| 广播 | 不使用广播 | 使用广播 |
| 前缀委派 | 支持PD | 不支持 |
| 配置模式 | 有状态/无状态 | 仅无状态 |
| 报文格式 | 不同 | 不同 |

---

## DHCPv6时间参数

| 参数 | 含义 | 典型值 |
|------|------|--------|
| prefertime | 首选生命周期 | 604800秒(7天) |
| validtime | 有效生命周期 | 2592000秒(30天) |
| renetime (T1) | 续租时间 | 1209600秒(14天) |
| rebindtime (T2) | 重绑定时间 | 2160000秒(25天) |

---

## DHCPv6状态机

| 状态 | 描述 |
|------|------|
| INIT | 初始化状态 |
| SOLICIT | 发送Solicit请求 |
| REQUEST | 发送Request请求 |
| CONFIRM | 确认地址有效性 |
| BOUND | 已获得地址 |
| RENEW | 续租中(T1) |
| REBIND | 重绑定中(T2) |
| RELEASE | 释放地址 |

---

## 常见问题排查

1. **客户端无法获取IPv6地址**:
   - 检查EmulationMode配置
   - 验证地址池配置
   - 确认网络连通性

2. **前缀委派失败**:
   - 确认EmulationMode为dhcpv6_pd
   - 验证prefixpoollen配置
   - 检查prefixpoolstart地址

3. **VLAN配置错误**:
   - 检查VLAN类型是否正确
   - 验证VLAN ID在有效范围内(1-4094)
   - 确认VLAN配置与网络匹配

4. **租期过短**:
   - 检查prefertime和validtime配置
   - 验证renetime和rebindtime设置

5. **统计信息异常**:
   - 使用ClearStats清除旧统计
   - 等待足够时间再获取统计
   - 验证DHCPv6交互是否正常

---

## DHCPv6地址分配示例

```
地址池配置:
  addrpoolstartaddress: "2001:db8:1::1"
  addrpoolperserver: 10
  addrpoolhoststep: "::1"

生成地址:
  2001:db8:1::1
  2001:db8:1::2
  2001:db8:1::3
  ...
  2001:db8:1::10
```

## DHCPv6前缀委派示例

```
前缀池配置:
  prefixpoolstart: "2001:db8::"
  prefixperserver: 5
  prefixpoolstep: "::1:0:0"

生成前缀:
  2001:db8::/64
  2001:db8:1:0::/64
  2001:db8:2:0::/64
  2001:db8:3:0::/64
  2001:db8:4:0::/64
```

---

**文档版本**: 1.0
**最后更新**: 2025-08-08
**维护人员**: wanglin(43730)
