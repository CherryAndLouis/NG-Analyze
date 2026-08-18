---
tags: [test-automation, testmaster, hlapi, dhcpv6]
keywords: [DHCPv6, dhcpv6client, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.dhcpv6.dhcpv6client
category: HLAPI接口
source: 测试仪源文档
---

# DHCPv6 (dhcpv6client) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.dhcpv6.dhcpv6client`
**基类**: `STMAutoNode`
**描述**: DHCPv6客户端类,用于模拟DHCPv6客户端行为,包括IPv6地址申请、前缀委派(PD)、续租、释放等DHCPv6协议功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | SetSession | 配置DHCPv6 Client参数 |
| 2 | Enable | 使能DHCPv6 Router |
| 3 | Disable | 去使能DHCPv6 Router |
| 4 | Bind | 启动DHCPv6绑定过程 |
| 5 | ReBind | 重新绑定DHCPv6 |
| 6 | Renew | 续租IPv6地址 |
| 7 | Release | 释放IPv6地址 |
| 8 | Abort | 中止所有活动会话 |
| 9 | GetHostResults | 获取DHCPv6统计信息 |
| 10 | RetrieveRouterStats | 根据MAC获取Host状态 |
| 11 | RetrieveHostState | 获取Host状态信息 |
| 12 | InfoRequest | 发送Information-Request |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置DHCPv6 Client参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | 模拟的主机数量 | - |
| PoolName | str | ✅ | 地址池名称 | - |
| LocalMac | str | ✅ | 客户端MAC地址 | - |
| LocalMacModifier | str | ⚪ | MAC地址变化步长(主机数>1时) | - |
| VlanType1 | str | ⚪ | 一层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| FlagGateway | bool | ⚪ | 是否配置网关地址 | - |
| Ipv6Gateway | str | ⚪ | IPv6网关地址 | - |
| EmulationMode | str | ⚪ | 协议封装类型: IPv6\|PD\|IPv6PD | - |
| PreLifitime | int | ⚪ | 优先生存时间 | - |
| ValidLifetime | int | ⚪ | 有效生存时间 | - |
| DUIDType | str | ⚪ | DUID类型: LLT\|EN\|LL\|Custom | - |
| DUIDEnterpriseNum | int | ⚪ | DUID企业唯一标识符 | - |
| DUIDStartValue | str | ⚪ | DUID起始值 | - |
| DUIDstepValue | str | ⚪ | DUID步长 | - |
| DUIDCustomValue | int | ⚪ | DUID自定义值 | - |
| ConnectRate | int | ⚪ | 连接速率 | - |
| DisConnectRate | int | ⚪ | 断开连接速率 | - |
| MaxOutstandingSessions | int | ⚪ | 最大未完成会话数 | - |
| RenewRate | int | ⚪ | Renew速率 | - |
| SequenceType | str | ⚪ | 序列类型 | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |
| CustomOptionsNum | int | ⚪ | 自定义Option个数 | - |
| OptionValue | list | ⚪ | 自定义Option值列表,多次调用会覆盖 | - |
| OptionPayload | list | ⚪ | 自定义Option Payload列表,元素为字符串 | - |
| StringHex | bool | ⚪ | Option是否为16进制 | False |
| RapidCommitOperationMode | str | ⚪ | Rapid Commit模式: 'enable', 'server', 默认'disable' | 'disable' |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
dhcpv6host1.SetSession(
    EmulationMode="Ipv6",
    Count=1,
    LocalMac="00:10:94:00:00:02"
)

# 配置自定义Options
dhcpv6host1.SetSession(
    EmulationMode="Ipv6",
    Count=1,
    LocalMac="00:10:94:00:00:02",
    CustomOptionsNum=2,
    OptionValue=[18, 32],
    OptionPayload=['1', '3 4']
)

# PD模式配置
dhcpv6host1.SetSession(
    EmulationMode="PD",
    Count=10,
    LocalMac="00:10:94:00:00:02",
    LocalMacModifier="00:00:00:00:00:01"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-04

---

### 2. Enable

**方法功能**: 使能DHCPv6 Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.Enable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 3. Disable

**方法功能**: 去使能DHCPv6 Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.Disable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 4. Bind

**方法功能**: 启动DHCPv6绑定过程(Solicit → Advertise → Request → Reply)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.Bind()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 5. ReBind

**方法功能**: 重新绑定DHCPv6(发送Rebind报文到所有DHCPv6服务器)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.ReBind()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 6. Renew

**方法功能**: 续租IPv6地址(单播发送Renew报文到原服务器)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.Renew()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 7. Release

**方法功能**: 释放IPv6地址(发送Release报文)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.Release()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 8. Abort

**方法功能**: 停止所有活动Session的DHCPv6 host,迫使其状态进入idle

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.Abort()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 9. GetHostResults

**方法功能**: 获取DHCPv6统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| State | str | ⚪ | 绑定状态 | - |
| ElapsedTime | str | ⚪ | 运行时间 | - |
| CurrentlyAttempting | str | ⚪ | 当前尝试的数量 | - |
| CurrentlyIdle | str | ⚪ | 当前idle状态的数量 | - |
| CurrentlyBound | str | ⚪ | 当前绑定数量 | - |
| TotalAttempted | str | ⚪ | 总共尝试的次数 | - |
| TotalBound | str | ⚪ | 总共绑定的次数 | - |
| TotalFailed | str | ⚪ | 总共失败的次数 | - |
| TotalRetried | str | ⚪ | 总共Retry的次数 | - |
| TotalRenewed | str | ⚪ | 总共Renew的次数 | - |
| BindRate | str | ⚪ | 上线速率 | - |
| AttemptRate | str | ⚪ | Attempt速率 | - |
| DiscoverTxCount | str | ⚪ | Discover发送报文数量 | - |
| OfferRxCount | str | ⚪ | Offer接收报文数量 | - |
| RequestTxCount | str | ⚪ | Request发送报文数量 | - |
| RebindTxCount | str | ⚪ | Rebind发送报文数量 | - |
| RenewTxCount | str | ⚪ | Renew发送报文数量 | - |
| ACKRxCount | str | ⚪ | ACK(Reply)接收报文数量 | - |
| ReleaseTxCount | str | ⚪ | Release发送报文数量 | - |
| NAKRxCount | str | ⚪ | NAK接收报文数量 | - |
| ForceRenewRxCount | str | ⚪ | ForceRenew接收报文数量 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
rateN, cntN = dhcpv6host1.GetHostResults('BindRate', 'CurrentlyBound')
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 10. RetrieveRouterStats

**方法功能**: 根据MAC地址获取Host状态信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| MACAddr | str | ⚪ | MAC地址,支持三种表示方式 | "" |
| FileName | str | ⚪ | Session状态文件名(TM不支持) | - |
| DHCPv6State | str | ⚪ | Host状态 | - |
| Session | int | ⚪ | Session Index | - |
| DHCPv6ErrorStatus | str | ⚪ | DHCPv6错误状态 | - |
| DHCP_PDState | str | ⚪ | PD状态 | - |
| DHCP_PDErrorStatus | str | ⚪ | PD错误状态 | - |
| VLAN | str | ⚪ | VLAN | - |
| IPv6Addr | str | ⚪ | 分配的IPv6地址 | - |
| PDIpv6Addr | str | ⚪ | PD分配的IPv6地址 | - |
| PDFrefixLength | int | ⚪ | PD的前缀长度 | - |
| LeaseReceived | int | ⚪ | 收到的Lease报文数量 | - |
| LeaseLeft | str | ⚪ | Lease剩余时间 | - |
| SilicitResponseTime | str | ⚪ | Solicit响应时间 | - |
| RequestResponseTime | str | ⚪ | Request响应时间 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = dhcpv6host1.RetrieveRouterStats(
    MACAddr="01:01:01:01:01:01",
    DHCPv6State="DHCPv6State"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-20

---

### 11. RetrieveHostState

**方法功能**: 获取Host状态信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| MACAddr | str | ⚪ | MAC地址,支持三种表示方式 | "" |
| FileName | str | ⚪ | Session状态文件名(暂不支持) | - |
| State | str | ⚪ | Host状态 | - |
| IPAddr | str | ⚪ | 分配的IPv6地址 | - |
| LeaseTimer | int | ⚪ | Session Index | - |
| LeaseLeft | int | ⚪ | Lease剩余时间(暂不支持) | - |
| SolicitResponseTime | str | ⚪ | Solicit响应时间 | - |
| RequestResponseTime | str | ⚪ | Request响应时间 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.RetrieveHostState(
    MACAddr='01-11-22',
    State='State',
    IPAddr='IPAddr'
)
```

**作者**: liuxia 18695
**日期**: 2023-11-29

---

### 12. InfoRequest

**方法功能**: 发送Information-Request报文(用于获取网络配置参数而不申请地址)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcpv6host1.InfoRequest()
```

**作者**: wanglin 43730
**日期**: 2024-06-29

---

## 使用说明

### DHCPv6状态机

DHCPv6客户端有以下主要状态:

1. **Solicit**: 客户端发送Solicit报文寻找服务器
2. **Request**: 客户端发送Request报文请求地址
3. **Bound**: 已获得IPv6地址/前缀
4. **Renew**: 续租阶段(单播到原服务器)
5. **Rebind**: 重新绑定阶段(组播到所有服务器)

### 基本使用流程

1. **创建DHCPv6 Host**: 通过Port.CreateHost()创建DHCPv6 Host对象
2. **配置参数**: 使用SetSession配置DHCPv6参数
3. **启动DHCPv6**: 使用Bind()启动绑定过程
4. **获取地址**: DHCPv6服务器分配IPv6地址/前缀
5. **续租**: 使用Renew()续租IPv6地址
6. **释放**: 使用Release()释放IPv6地址

### 仿真模式(EmulationMode)

DHCPv6支持三种仿真模式:

1. **IPv6**: 仅申请IPv6地址(IA_NA)
2. **PD**: 仅申请前缀委派(IA_PD)
3. **IPv6PD**: 同时申请IPv6地址和前缀委派

```python
# IPv6地址模式
dhcpv6host1.SetSession(EmulationMode="IPv6", Count=10)

# 前缀委派模式
dhcpv6host1.SetSession(EmulationMode="PD", Count=5)

# 混合模式
dhcpv6host1.SetSession(EmulationMode="IPv6PD", Count=10)
```

### DUID类型配置

DHCPv6唯一标识符(DUID)配置:

```python
# DUID-LLT (Link-layer Address Plus Time)
dhcpv6host1.SetSession(DUIDType="LLT")

# DUID-EN (Enterprise Number)
dhcpv6host1.SetSession(
    DUIDType="EN",
    DUIDEnterpriseNum=9,
    DUIDStartValue="00:01:02:03:04:05"
)

# DUID-LL (Link-layer Address)
dhcpv6host1.SetSession(DUIDType="LL")

# 自定义DUID
dhcpv6host1.SetSession(
    DUIDType="Custom",
    DUIDCustomValue=12345
)
```

### Rapid Commit快速提交

启用Rapid Commit可加快地址分配过程(2报文完成):

```python
dhcpv6host1.SetSession(
    RapidCommitOperationMode="enable"
)
```

### 自定义Options配置

配置自定义DHCPv6 Options:

```python
dhcpv6host1.SetSession(
    CustomOptionsNum=2,
    OptionValue=[18, 32],  # Option编号
    OptionPayload=['1', '3 4'],  # Option值
    StringHex=False  # 字符串格式(非16进制)
)
```

**注意**: 多次调用SetSession配置Option会覆盖,不会递增

### 连接速率控制

控制DHCPv6客户端的连接和断开速率:

```python
dhcpv6host1.SetSession(
    Count=100,
    ConnectRate=50,  # 每秒建立50个连接
    DisConnectRate=10,  # 每秒断开10个连接
    RenewRate=100  # 每秒续租100个
)
```

---

## 注意事项

1. **MAC地址格式**: 支持三种MAC地址表示方式
   - "00:11:22:33:44:55"
   - "00-11-22-33-44-55"
   - "0011.2233.4455"

2. **EmulationMode**: 必须明确指定仿真模式
   - IPv6: 申请非临时地址
   - PD: 申请前缀委派
   - IPv6PD: 同时申请地址和前缀

3. **VLAN封装**: VLAN类型必须是标准枚举值
   - 0x8100: 802.1Q
   - 0x9100: 802.1ad
   - 0x88A8
   - 0x9200

4. **DUID类型**: DUID用于唯一标识DHCPv6客户端
   - LLT: 包含MAC地址和时间
   - EN: 企业编号
   - LL: 仅MAC地址
   - Custom: 自定义值

5. **Renew vs ReBind**:
   - Renew: 单播Renew到原服务器(T1到期,一般为首选租期50%)
   - ReBind: 组播Rebind到所有服务器(T2到期,一般为有效租期87.5%)

6. **Release vs Abort**:
   - Release: 正常释放地址,发送DHCPv6 Release
   - Abort: 强制中止,不发送Release

7. **InfoRequest**: 仅用于获取网络配置参数,不申请地址/前缀

8. **Option配置**: 多次调用SetSession配置Option会覆盖之前的配置

9. **前缀委派(PD)**: 用于运营商网络,向客户分配IPv6前缀

10. **ApplyFlag**: 大多数方法支持ApplyFlag=False用于只配置不立即下发

---

## DHCPv6与DHCPv4主要区别

| 特性 | DHCPv4 | DHCPv6 |
|-----|-------|-------|
| 协议 | UDP BootP | UDP端口546/547 |
| 地址分配 | 广播/单播 | 组播/单播 |
| 标识符 | MAC地址 | DUID |
| 报文类型 | 8种 | 13种 |
| 地址租约 | 租期 | Preferred/Valid Lifetime |
| 前缀委派 | 不支持 | 支持(PD模式) |
| 快速提交 | 不支持 | 支持(Rapid Commit) |
| 配置获取 | 与地址一起 | 可单独获取(Info-Request) |

---

**文档版本**: 1.0
**最后更新**: 2024-06-29
**维护人员**: zhouyuanhui(24755), liuxia(18695), wanglin(43730)
