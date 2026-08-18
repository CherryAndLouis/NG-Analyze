---
tags: [test-automation, testmaster, hlapi, pppoev6-iana-pd]
keywords: [PPPOEv6 IANA NDRA PD, pppoe_iana_ndra_pd_client, DHCPv6, Prefix Delegation, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.pppoev6_IANA_NDRA_PD_Client.pppoe_iana_ndra_pd_client
category: HLAPI接口
source: 测试仪源文档
---

# PPPOEv6_IANA_NDRA_PD_Client (pppoe_iana_ndra_pd_client) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.pppoev6_IANA_NDRA_PD_Client.pppoe_iana_ndra_pd_client`
**基类**: `STMAutoNode`
**描述**: PPPoE IPv6 IANA/NDRA/PD客户端类,用于模拟PPPoE+DHCPv6(IPv6地址分配+前缀代理)客户端行为,支持IANA(非临时地址分配)、NDRA(邻居发现路由器通告)和PD(前缀代理)功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | Config | 配置PPPoE IANA/NDRA/PD Client参数 |
| 2 | ConnectPpp | PPP用户拨号上线 |
| 3 | DisconnectPpp | PPP用户下线 |
| 4 | RetryPpp | PPP用户重试上线 |
| 5 | GetPppStats | 获取PPP拨号统计信息 |
| 6 | ConnectDhcpv6 | DHCPv6用户拨号上线 |
| 7 | DisconnectDhcpv6 | DHCPv6用户下线 |
| 8 | DisconnectDhcpv6Iana | DHCPv6用户下线_IANA |
| 9 | DisconnectDhcpv6Iapd | DHCPv6用户下线_IAPD |
| 10 | RetryDhcpv6 | DHCPv6用户重试上线 |
| 11 | GetDhcpv6Stats | 获取DHCPv6拨号统计信息 |
| 12 | Abort | PPPOX操作执行(强制中断) |
| 13 | ConnectIpv4 | IPv4栈上线 |
| 14 | ConnectIpv6 | IPv6栈上线 |
| 15 | RetryIpv4 | IPv4栈重试上线 |
| 16 | RetryIpv6 | IPv6栈重试上线 |
| 17 | DisconnectIpv4 | IPv4栈下线 |

---

## 方法详细说明

### 1. Config

**方法功能**: 配置PPPoE IANA/NDRA/PD Client参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| deviceCount | int | ✅ | Client Block中包含的Client数量 | - |
| pppAuthMode | str | ⚪ | PPP认证模式: NONE/AUTO/CHAP_MD5/PAP | - |
| pppAuthUser | str | ⚪ | PPP认证用户名。格式user@x表示递增(user1,user2...userx,x=deviceCount) | - |
| pppAuthPass | str | ⚪ | PPP认证密码。格式pass@x表示递增(pass1,pass2...passx,x=deviceCount) | - |
| pppConnectRate | int | ⚪ | PPP上线拨号速率(用户数/秒) | - |
| pppDisconnectRate | int | ⚪ | PPP下线速率(用户数/秒) | - |
| PPPoERetransmitTimer | int | ⚪ | PPPoE最大传输时间间隔(PADI,PADR),单位:秒 | - |
| PPPoEMaxRetransmitCount | int | ⚪ | PPPoE最大重传次数 | - |
| dhcpv6EmulationMode | str | ⚪ | DHCPv6仿真模式: DHCPV6/DHCPPD/DHCPV6ANDPD | - |
| dhcpv6ConnectRate | int | ⚪ | DHCPv6上线拨号速率(用户数/秒) | - |
| dhcpv6DisconnectRate | int | ⚪ | DHCPv6下线速率(用户数/秒) | - |
| vlanLayerCnt | int | ⚪ | VLAN层数: 0/1/2 | - |
| vlan1IdStart | int | ⚪ | 一层VLAN ID起始值(vlanLayerCnt=1或2时) | - |
| vlan1IdStep | int | ⚪ | 一层VLAN ID递增步长 | - |
| vlan2IdStart | int | ⚪ | 二层VLAN ID起始值(vlanLayerCnt=2时) | - |
| vlan2IdStep | int | ⚪ | 二层VLAN ID递增步长 | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |
| PDclientsPerHomeGateway | int | ⚪ | 每个家庭网关的PD客户端数量 | 1 |
| PDclientsMacAddress | str | ⚪ | PD客户端MAC地址 | "00:10:01:00:00:01" |
| PDclientsMacStep | str | ⚪ | PD客户端MAC地址步长 | "00:00:00:00:00:01" |
| PDclientsMacMask | str | ⚪ | PD客户端MAC地址掩码 | "00:00:00:FF:FF:FF" |
| PDclientsRequestLength | int | ⚪ | PD客户端请求前缀长度 | 0 |
| PDclientsRequestStart | str | ⚪ | PD客户端请求前缀起始值 | "::" |
| PDclientsRequestStep | str | ⚪ | PD客户端请求前缀步长 | "::" |
| PDDuidType | str | ⚪ | PD DUID类型: LLT/LL/Custom/EN | "LLT" |
| PDDuidStartingMac | str | ⚪ | PD DUID起始MAC地址 | "00:10:00:00:00:01" |
| PDDuidStartingMacStep | str | ⚪ | PD DUID MAC地址步长 | "00:00:00:00:00:01" |
| PDDuidEnterprise | int | ⚪ | PD DUID企业编号 | 3456 |
| PDDuidCustom | int | ⚪ | PD DUID自定义值 | 1 |
| PDDuidStart | str | ⚪ | PD DUID起始值 | "1" |
| PDDuidStep | str | ⚪ | PD DUID步长 | "1" |
| EnableRelayAgent | bool | ⚪ | 使能中继代理 | False |
| Includepadi | bool | ⚪ | 包含PADI | False |
| Includepadr | bool | ⚪ | 包含PADR | False |
| RelayAgentType | enum | ⚪ | 中继代理类型: RFC 2516/DSL Forum | DSL Forum |
| CircuitId | str | ⚪ | 电路ID | 'circuit @s' |
| RemoteSessionId | str | ⚪ | 远程会话ID | 'remote @m-@p-@b' |
| RelayAgentMac | str | ⚪ | 中继代理MAC地址(目前不支持) | - |
| RelayAgentMacStep | str | ⚪ | 中继代理MAC步长(目前不支持) | - |
| MaxPayloadTag | int | ⚪ | 最大负载标签 | 1500 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置(PPPoE + DHCPv6 IANA)
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    pppConnectRate=100,
    dhcpv6EmulationMode="DHCPV6",
    dhcpv6ConnectRate=50
)

# PPPoE + DHCPv6 PD(前缀代理)
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=100,
    dhcpv6EmulationMode="DHCPPD",
    dhcpv6ConnectRate=50,
    PDclientsPerHomeGateway=1,
    PDclientsRequestLength=64
)

# PPPoE + DHCPv6 IANA + PD
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=100,
    dhcpv6EmulationMode="DHCPV6ANDPD",
    dhcpv6ConnectRate=50
)

# 用户名密码递增模式
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="PAP",
    pppAuthUser="user@100",  # 生成: user1, user2, ..., user100
    pppAuthPass="pass@100",  # 生成: pass1, pass2, ..., pass100
    pppConnectRate=100
)

# 带VLAN配置
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    pppConnectRate=100,
    vlanLayerCnt=1,
    vlan1IdStart=100,
    vlan1IdStep=1
)

# 双层VLAN(QinQ)
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    pppConnectRate=100,
    vlanLayerCnt=2,
    vlan1IdStart=100,
    vlan1IdStep=0,
    vlan2IdStart=200,
    vlan2IdStep=0
)

# 自定义PD参数
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    dhcpv6EmulationMode="DHCPPD",
    PDclientsPerHomeGateway=2,  # 每个家庭网关2个PD客户端
    PDclientsMacAddress="00:10:01:00:00:01",
    PDclientsMacStep="00:00:00:00:00:01",
    PDclientsRequestLength=56,  # 请求/56前缀
    PDDuidType="LLT",
    PDDuidStartingMac="00:10:00:00:00:01"
)

# 使能中继代理
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    EnableRelayAgent=True,
    Includepadi=True,
    Includepadr=True,
    RelayAgentType="DSL Forum",
    CircuitId='circuit @s',
    RemoteSessionId='remote @m-@p-@b',
    MaxPayloadTag=1492
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 2. ConnectPpp

**方法功能**: PPP用户拨号上线

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.ConnectPpp()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 3. DisconnectPpp

**方法功能**: PPP用户下线

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.DisconnectPpp()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 4. RetryPpp

**方法功能**: PPP用户重试上线

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.RetryPpp()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 5. GetPppStats

**方法功能**: 获取PPP拨号统计信息

**入口参数**: 无

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
stats = pppoeClient1.GetPppStats()
print(f"PPP统计信息: {stats}")
```

**作者**: jiangxue 19310
**日期**: 2022-07-20

---

### 6. ConnectDhcpv6

**方法功能**: DHCPv6用户拨号上线

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.ConnectDhcpv6()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 7. DisconnectDhcpv6

**方法功能**: DHCPv6用户下线(IANA和IAPD同时下线)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.DisconnectDhcpv6()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 8. DisconnectDhcpv6Iana

**方法功能**: DHCPv6用户下线_IANA(TEM-2643: PPPOE IANA+IAPD用户,IANA和IAPD可以单独上线和下线,目前只做下线)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 只下线IANA(非临时地址分配),保留IAPD(前缀代理)
pppoeClient1.DisconnectDhcpv6Iana()
```

**作者**: xuekunwei
**日期**: 2024-10-16

---

### 9. DisconnectDhcpv6Iapd

**方法功能**: DHCPv6用户下线_IAPD(TEM-2643: PPPOE IANA+IAPD用户,IANA和IAPD可以单独上线和下线,目前只做下线)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 只下线IAPD(前缀代理),保留IANA(非临时地址分配)
pppoeClient1.DisconnectDhcpv6Iapd()
```

**作者**: xuekunwei
**日期**: 2024-10-16

---

### 10. RetryDhcpv6

**方法功能**: DHCPv6用户重试上线

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.RetryDhcpv6()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 11. GetDhcpv6Stats

**方法功能**: 获取DHCPv6拨号统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| TotalAttemptCount | str | ⚪ | 总共尝试的次数 | - |
| CurrentIdleCount | str | ⚪ | 当前空闲数量 | - |
| CurrentBoundCount | str | ⚪ | 当前绑定数量 | - |
| TotalRetriedCount | str | ⚪ | 总共重试数量 | - |
| BindRate | str | ⚪ | 绑定速率 | - |
| State | str | ⚪ | 绑定状态 | - |
| ElapsedTime | str | ⚪ | 运行时间 | - |
| CurrentlyAttempting | str | ⚪ | 当前尝试的数量 | - |
| TotalBound | str | ⚪ | 总共绑定的次数 | - |
| TotalFailed | str | ⚪ | 总共失败的次数 | - |
| TotalRenewed | str | ⚪ | 总共Renew的次数 | - |
| AttemptRate | str | ⚪ | Attempt速率 | - |
| DiscoverTxCount | str | ⚪ | Discover发送报文数量 | - |
| OfferRxCount | str | ⚪ | Offer接收报文数量 | - |
| RequestTxCount | str | ⚪ | Request发送报文数量 | - |
| RebindTxCount | str | ⚪ | Rebind发送报文数量 | - |
| RenewTxCount | str | ⚪ | Renew发送报文数量 | - |
| ACKRxCount | str | ⚪ | ACK接收报文数量 | - |
| ReleaseTxCount | str | ⚪ | Release发送报文数量 | - |
| NAKRxCount | str | ⚪ | NAK接收报文数量 | - |
| ForceRenewRxCount | str | ⚪ | ForceRenew接收报文数量 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
# 获取基本统计
stats = pppoeClient1.GetDhcpv6Stats(
    BindRate="BindRate",
    CurrentBoundCount="CurrentBoundCount",
    TotalFailed="TotalFailed"
)
print(f"绑定速率: {stats['BindRate']}")
print(f"当前绑定数: {stats['CurrentBoundCount']}")
print(f"失败次数: {stats['TotalFailed']}")

# 获取报文统计
stats = pppoeClient1.GetDhcpv6Stats(
    DiscoverTxCount="DiscoverTxCount",
    OfferRxCount="OfferRxCount",
    RequestTxCount="RequestTxCount",
    ACKRxCount="ACKRxCount"
)
```

**作者**: jiangxue 19310, modified by wanglin ys43730
**日期**: 2022-07-20, 2024-11-18

---

### 12. Abort

**方法功能**: PPPOX操作执行(强制中断)

**入口参数**: 无

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = pppoeClient1.Abort()
```

**作者**: wanglin ys43730
**日期**: 2024-11-13

---

### 13. ConnectIpv4

**方法功能**: IPv4栈上线

**入口参数**: 无

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = pppoeClient1.ConnectIpv4()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-06

---

### 14. ConnectIpv6

**方法功能**: IPv6栈上线

**入口参数**: 无

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = pppoeClient1.ConnectIpv6()
```

**作者**: wanglin ys43730
**日期**: 2024-11-13

---

### 15. RetryIpv4

**方法功能**: IPv4栈重试上线

**入口参数**: 无

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = pppoeClient1.RetryIpv4()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-06

---

### 16. RetryIpv6

**方法功能**: IPv6栈重试上线

**入口参数**: 无

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = pppoeClient1.RetryIpv6()
```

**作者**: wanglin ys43730
**日期**: 2024-11-13

---

### 17. DisconnectIpv4

**方法功能**: IPv4栈下线

**入口参数**: 无

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = pppoeClient1.DisconnectIpv4()
```

**作者**: xiehaijun xys48878
**日期**: 2025-03-06

---

## 使用说明

### PPPoE IANA/NDRA/PD概述

PPPoE IANA/NDRA/PD客户端支持以下IPv6地址分配方式:

1. **IANA (Identity Association for Non-temporary Addresses)**: 非临时IPv6地址分配
2. **NDRA (Neighbor Discovery Router Advertisement)**: 通过路由器通告获取IPv6地址
3. **PD (Prefix Delegation)**: 前缀代理,用于家庭网关向下级网络分配前缀

### DHCPv6仿真模式

支持三种DHCPv6仿真模式:

| 模式 | 说明 | 适用场景 |
|-----|------|---------|
| DHCPV6 | 只使用IANA分配IPv6地址 | 普通IPv6客户端 |
| DHCPPD | 只使用PD分配前缀 | 家庭网关 |
| DHCPV6ANDPD | 同时使用IANA和PD | 家庭网关+IPv6客户端 |

### 基本使用流程

1. **创建PPPoE Client**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用Config配置PPPoE和DHCPv6参数
3. **PPP上线**: 使用ConnectPpp进行PPP拨号
4. **DHCPv6上线**: 使用ConnectDhcpv6进行DHCPv6地址分配
5. **获取统计**: 使用GetPppStats/GetDhcpv6Stats获取统计信息
6. **下线**: 使用DisconnectPpp/DisconnectDhcpv6下线

### 典型应用场景

```python
# 场景1: PPPoE + DHCPv6 IANA(普通IPv6客户端)
# 1. 配置
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=100,
    dhcpv6EmulationMode="DHCPV6",
    dhcpv6ConnectRate=50
)

# 2. PPP上线
pppoeClient1.ConnectPpp()
time.sleep(15)

# 3. DHCPv6上线(IANA)
pppoeClient1.ConnectDhcpv6()
time.sleep(10)

# 4. 获取统计
dhcpv6_stats = pppoeClient1.GetDhcpv6Stats(
    CurrentBoundCount="CurrentBoundCount",
    BindRate="BindRate"
)
print(f"DHCPv6绑定数: {dhcpv6_stats['CurrentBoundCount']}")

# 5. 下线
pppoeClient1.DisconnectDhcpv6()
pppoeClient1.DisconnectPpp()

# 场景2: PPPoE + DHCPv6 PD(家庭网关)
# 1. 配置
pppoeClient1.Config(
    deviceCount=10,
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=10,
    dhcpv6EmulationMode="DHCPPD",
    dhcpv6ConnectRate=5,
    PDclientsPerHomeGateway=2,  # 每个家庭网关2个PD客户端
    PDclientsRequestLength=56  # 请求/56前缀
)

# 2. PPP上线
pppoeClient1.ConnectPpp()
time.sleep(15)

# 3. DHCPv6上线(PD)
pppoeClient1.ConnectDhcpv6()
time.sleep(10)

# 4. 获取统计
dhcpv6_stats = pppoeClient1.GetDhcpv6Stats(
    CurrentBoundCount="CurrentBoundCount",
    TotalBound="TotalBound"
)
print(f"PD绑定数: {dhcpv6_stats['CurrentBoundCount']}")

# 场景3: PPPoE + DHCPv6 IANA + PD(家庭网关+IPv6客户端)
# 1. 配置
pppoeClient1.Config(
    deviceCount=10,
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=10,
    dhcpv6EmulationMode="DHCPV6ANDPD",  # 同时使用IANA和PD
    dhcpv6ConnectRate=5,
    PDclientsPerHomeGateway=1,
    PDclientsRequestLength=64
)

# 2. PPP上线
pppoeClient1.ConnectPpp()
time.sleep(15)

# 3. DHCPv6上线(IANA + PD)
pppoeClient1.ConnectDhcpv6()
time.sleep(10)

# 4. IANA和IAPD单独下线测试
# 只下线IANA,保留IAPD
pppoeClient1.DisconnectDhcpv6Iana()
time.sleep(5)

# 只下线IAPD,保留IANA
pppoeClient1.DisconnectDhcpv6Iapd()
time.sleep(5)

# 场景4: 用户名密码递增模式
# 1. 配置
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="PAP",
    pppAuthUser="user@100",  # 生成user1, user2, ..., user100
    pppAuthPass="pass@100",  # 生成pass1, pass2, ..., pass100
    pppConnectRate=100
)

# 2. PPP上线
pppoeClient1.ConnectPpp()
# 生成的用户名: user1, user2, user3, ..., user100
# 生成的密码: pass1, pass2, pass3, ..., pass100
```

### 用户名密码递增模式

支持使用@x格式实现递增:

```python
# 用户名递增
pppoeClient1.Config(
    deviceCount=10,
    pppAuthUser="user@10"
)
# 生成: user1, user2, user3, ..., user10

# 密码递增
pppoeClient1.Config(
    deviceCount=10,
    pppAuthPass="pass@10"
)
# 生成: pass1, pass2, pass3, ..., pass10

# 同时递增
pppoeClient1.Config(
    deviceCount=100,
    pppAuthUser="test@100",
    pppAuthPass="pwd@100"
)
# 用户名: test1, test2, ..., test100
# 密码: pwd1, pwd2, ..., pwd100
```

### VLAN支持

PPPoE IANA/NDRA/PD支持单层和双层VLAN:

```python
# 无VLAN
pppoeClient1.Config(
    deviceCount=10,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    vlanLayerCnt=0
)

# 单层VLAN
pppoeClient1.Config(
    deviceCount=10,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    vlanLayerCnt=1,
    vlan1IdStart=100,
    vlan1IdStep=1
)

# 双层VLAN(QinQ)
pppoeClient1.Config(
    deviceCount=10,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    vlanLayerCnt=2,
    vlan1IdStart=100,  # 外层VLAN
    vlan1IdStep=0,
    vlan2IdStart=200,  # 内层VLAN
    vlan2IdStep=0
)
```

### 前缀代理(PD)配置

PD相关参数配置:

```python
# 基本PD配置
pppoeClient1.Config(
    deviceCount=10,
    dhcpv6EmulationMode="DHCPPD",
    PDclientsPerHomeGateway=1,  # 每个家庭网关1个PD客户端
    PDclientsRequestLength=64  # 请求/64前缀
)

# 多PD客户端
pppoeClient1.Config(
    deviceCount=10,
    dhcpv6EmulationMode="DHCPPD",
    PDclientsPerHomeGateway=2,  # 每个家庭网关2个PD客户端
    PDclientsMacAddress="00:10:01:00:00:01",
    PDclientsMacStep="00:00:00:00:00:01",
    PDclientsRequestLength=56  # 请求/56前缀
)

# 自定义DUID
pppoeClient1.Config(
    deviceCount=10,
    dhcpv6EmulationMode="DHCPPD",
    PDDuidType="LLT",  # Link-Layer Address plus Time
    PDDuidStartingMac="00:10:00:00:00:01",
    PDDuidStartingMacStep="00:00:00:00:00:01",
    PDDuidEnterprise=3456
)

# 不同DUID类型
# DUID类型: LLT (Link-Layer Address plus Time)
pppoeClient1.Config(
    PDDuidType="LLT",
    PDDuidStartingMac="00:10:00:00:00:01"
)

# DUID类型: LL (Link-Layer Address)
pppoeClient1.Config(
    PDDuidType="LL",
    PDDuidStartingMac="00:10:00:00:00:01"
)

# DUID类型: EN (Enterprise Number)
pppoeClient1.Config(
    PDDuidType="EN",
    PDDuidEnterprise=3456
)

# DUID类型: Custom (自定义)
pppoeClient1.Config(
    PDDuidType="Custom",
    PDDuidCustom=1,
    PDDuidStart="1",
    PDDuidStep="1"
)
```

### 中继代理配置

配置PPPoE中继代理:

```python
pppoeClient1.Config(
    deviceCount=100,
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="123",
    EnableRelayAgent=True,
    Includepadi=True,  # 在PADI中包含中继代理信息
    Includepadr=True,  # 在PADR中包含中继代理信息
    RelayAgentType="DSL Forum",
    CircuitId='circuit @s',  # 电路ID格式
    RemoteSessionId='remote @m-@p-@b',  # 远程会话ID格式
    MaxPayloadTag=1492  # 最大负载
)
```

---

## 注意事项

1. **deviceCount**: 必选参数,决定创建的Client数量
2. **dhcpv6EmulationMode**: 必须明确指定DHCPv6仿真模式(DHCPV6/DHCPPD/DHCPV6ANDPD)
3. **pppAuthMode**: PPP认证模式(NONE/AUTO/CHAP_MD5/PAP)
4. **用户名密码递增**: 使用@x格式,x等于deviceCount
5. **VLAN配置**: vlanLayerCnt必须与vlan1IdStart/vlan2IdStart配合使用
6. **PDclientsPerHomeGateway**: 控制每个家庭网关的PD客户端数量
7. **PDDuidType**: DUID类型影响DHCPv6服务器识别客户端
8. **ApplyFlag**: ConnectPpp和ConnectDhcpv6支持ApplyFlag参数
9. **IANA/IAPD独立控制**: 支持DisconnectDhcpv6Iana/DisconnectDhcpv6Iapd单独下线
10. **连接速率**: pppConnectRate和dhcpv6ConnectRate控制上线速率
11. **中继代理**: 目前只支持DSL Forum类型
12. **MaxPayloadTag**: 默认1500,PPPoE通常设置为1492

---

## DHCPv6地址分配方式对比

| 方式 | 说明 | 获取地址 | 适用场景 |
|-----|------|---------|---------|
| IANA | 非临时地址分配 | DHCPv6服务器 | 普通IPv6客户端 |
| NDRA | 路由器通告 | Router Advertisement | 简单IPv6网络 |
| PD | 前缀代理 | DHCPv6服务器分配前缀 | 家庭网关 |

---

## DHCPv6报文类型

| 报文类型 | 全称 | 方向 | 作用 |
|---------|------|------|------|
| Solicit | - | Client→Server(组播) | 客户端请求地址 |
| Advertise | - | Server→Client | 服务器地址分配建议 |
| Request | - | Client→Server | 客户端请求确认 |
| Confirm | - | Client→Server | 确认地址可用性 |
| Renew | - | Client→Server | 续租地址 |
| Rebind | - | Client→Server(组播) | 重新绑定地址 |
| Reply | - | Server→Client | 服务器响应 |
| Release | - | Client→Server | 释放地址 |
| Decline | - | Client→Server | 拒绝地址(已在用) |
| Reconfigure | - | Server→Client | 服务器要求重新配置 |
| Information-Request | - | Client→Server | 请求配置信息(无地址) |

---

## 常见问题排查

1. **PPP连接失败**:
   - 检查pppAuthMode与服务器配置匹配
   - 验证用户名和密码
   - 确认PPPoERetransmitTimer和PPPoEMaxRetransmitCount设置

2. **DHCPv6分配失败**:
   - 检查dhcpv6EmulationMode是否正确
   - 验证DHCPv6服务器是否支持IANA或PD
   - 确认PPP连接已建立

3. **PD前缀分配失败**:
   - 检查PDclientsRequestLength是否合理
   - 验证DUID配置正确
   - 确认DHCPv6服务器支持PD

4. **用户名密码错误**:
   - 确认递增格式正确(user@x)
   - 验证x值等于deviceCount
   - 检查服务器端配置

5. **VLAN配置错误**:
   - vlanLayerCnt=1时,必须配置vlan1IdStart
   - vlanLayerCnt=2时,必须配置vlan1IdStart和vlan2IdStart
   - 检查VLAN ID是否在有效范围内(1-4094)

6. **IANA/IAPD单独下线失败**:
   - 确认使用的是DHCPV6ANDPD模式
   - 检查对应的IANA或IAPD是否已上线
   - 验证网络连接状态

---

## PPPoE + DHCPv6会话建立流程

```
[Client]                    [PPPoE Server]              [DHCPv6 Server]
   |                            |                            |
   |--- PADI(广播) ------------->|                            |
   |<-- PADO(单播) -------------|                            |
   |--- PADR(单传) ------------>|                            |
   |<-- PADS(单播) -------------|                            |
   |                            |                            |
   |        [LCP Setup]         |                            |
   |--- LCP Config Request ---->|                            |
   |<-- LCP Config Ack ---------|                            |
   |                            |                            |
   |        [Authentication]    |                            |
   |--- CHAP Response -------->|                            |
   |<-- CHAP Success -----------|                            |
   |                            |                            |
   |        [IPv6CP]            |                            |
   |--- IPv6CP Config Request -->|                            |
   |<-- IPv6CP Config Ack -------|                            |
   |                            |                            |
   |        [DHCPv6 - IANA/PD]  |                            |
   |--- Solicit ------------------------------>              |
   |<-- Advertise ------------------------------------------|
   |--- Request ------------------------------------------->|
   |<-- Reply (IANA+PD or IANA or PD) ---------------------|
   |                            |                            |
   |      [Session Established]  |                            |
   |      (IPv6 Address Ready)   |                            |
```

---

## DUID类型详解

DHCPv6唯一标识符(DUID)类型:

| DUID类型 | 说明 | 格式 | 长度 |
|---------|------|------|------|
| LLT | Link-Layer Address plus Time | DUID-Type(2) + Hardware-Type(2) + Time(4) + Link-Layer Address | 16 |
| LL | Link-Layer Address | DUID-Type(3) + Hardware-Type(2) + Link-Layer Address | 10 |
| EN | Enterprise Number | DUID-Type(4) + Enterprise-Number(4) + Identifier(可变) | 可变 |
| Custom | 自定义 | 自定义格式 | 可变 |

---

**文档版本**: 1.0
**最后更新**: 2025-03-06
**维护人员**: jiangxue(19310), xuekunwei, wanglin(ys43730), xiehaijun(xys48878)
