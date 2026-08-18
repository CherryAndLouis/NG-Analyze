---
tags: [test-automation, testmaster, hlapi, dhcp]
keywords: [DHCP, dhcpv4client, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.dhcp.dhcpv4client
category: HLAPI接口
source: 测试仪源文档
---

# DHCP (dhcpv4client) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.dhcp.dhcpv4client`
**基类**: `STMAutoNode`
**描述**: DHCPv4客户端类,用于模拟DHCP客户端行为,包括IP地址申请、续租、释放等DHCP协议功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | SetSession | 配置DHCP Host参数 |
| 2 | Bind | 启动DHCP绑定过程 |
| 3 | Enable | 使能DHCP Router |
| 4 | Disable | 停止DHCP Router |
| 5 | ReBind | 启动DHCP重新绑定 |
| 6 | Reboot | DHCP Host重新启动 |
| 7 | Abort | 中止所有活动会话 |
| 8 | Release | 释放IP地址绑定 |
| 9 | RetrieveHostState | 获取DHCP Host状态 |
| 10 | Renew | 续租IP地址 |
| 11 | RetrieveRouterStats | 获取DHCP统计信息 |
| 12 | RetrieveRouter | 获取DHCP Host配置 |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置DHCP Host参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | 模拟的主机数量 | - |
| PoolName | str | ✅ | 地址池名称,可用于创建流量的目的地址和源地址 | - |
| LocalMac | str | ✅ | 本地MAC地址,当模拟主机数>1时递增 | - |
| LocalMacModifier | str | ⚪ | MAC地址变化步长,如: "00:00:00:00:00:01" | - |
| TesterIpAddr | str | ⚪ | 测试仪IPv4地址 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长,数量同Count | - |
| VlanType2 | str | ⚪ | 二层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长,数量同Count | - |
| Encapsulation | str | ⚪ | 封装类型: EthernetII, SNAP, NAP | - |
| Active | bool | ⚪ | 是否使能仿真功能 | - |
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
| CircuitId | str | ⚪ | Circuit ID字符串(Relay Agent Option 82的sub-option) | - |
| RemoteId | str | ⚪ | Remote ID字符串(Relay Agent Option 82的sub-option) | - |
| DiscoveryOptionType | list | ⚪ | Discovery Option类型列表,枚举: submask, DNS, Gateway, RelayAgent | - |
| DiscoveryOptionValue | list | ⚪ | Discovery Option值列表,与type一一对应 | - |
| StringIsHex | bool | ⚪ | Option字符串是否为16进制 | False |
| RequestOptionType | str | ⚪ | Request Option类型,同DiscoveryOptionType | - |
| RequestOptionValue | str | ⚪ | Request Option值,同DiscoveryOptionValue | - |
| ConnectRate | int | ⚪ | 连接速率 | - |
| DisConnectRate | int | ⚪ | 断开连接速率 | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.SetSession(
    Count=1,
    AutoRetryNum=3,
    PoolName="GServer",
    LocalMacModifier="00:00:00:00:00:01",
    LocalMac="00:10:94:00:00:02",
    FlagGateway=True,
    Ipv4Gateway="10.0.0.1",
    FlagBroadcast=True,
    FlagRelayAgentOption=False,
    DiscoveryOptionType=["submask"],
    DiscoveryOptionValue=['tm']
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-04

---

### 2. Bind

**方法功能**: 启动DHCP绑定过程(DHCP DISCOVER → OFFER → REQUEST → ACK)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.Bind()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 3. Enable

**方法功能**: 使能DHCP Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.Enable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 4. Disable

**方法功能**: 停止DHCP Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.Disable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 5. ReBind

**方法功能**: 启动DHCP重新绑定(直接发送DHCP REQUEST,跳过DISCOVER)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.ReBind()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 6. Reboot

**方法功能**: DHCP Host重新启动,完成完整的释放过程,重新开始新的循环。Reboot应该发送请求以前分配的IP地址

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.Reboot()
```

**作者**: liuzhihui 12041
**日期**: 2024-03-12

---

### 7. Abort

**方法功能**: 停止所有活动Session的DHCP host,迫使其状态进入idle

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.Abort()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 8. Release

**方法功能**: 释放IP地址绑定(发送DHCP RELEASE)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| m_deviceblockid | int | ⚪ | Device ID | "" |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 释放所有Host
dhcphost1.Release()

# 释放指定Host
dhcphost1.Release(m_deviceblockid=1)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 9. RetrieveHostState

**方法功能**: 获取DHCP Host状态信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Mac | str | ✅ | MAC地址,支持三种表示方式 | - |
| state | str | ⚪ | Host状态 | - |
| ipaddr | str | ⚪ | 分配的IP地址 | - |
| leaseTimer | str | ⚪ | Lease Timer | - |
| DhcpServer | str | ⚪ | DHCP服务器IP地址 | - |
| Option82CircuitId | str | ⚪ | Option82 Circuit ID(暂不支持) | - |
| Option82RemoteId | str | ⚪ | Option82 Remote ID(暂不支持) | - |
| EstablishmentTimer | str | ⚪ | Bind获取时间(暂不支持) | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.RetrieveHostState(
    Mac='01-11-22',
    state='state',
    ipaddr='ipaddr'
)
```

**作者**: liuxia 18695
**日期**: 2023-11-29

---

### 10. Renew

**方法功能**: 续租IP地址(单播发送DHCP REQUEST到原服务器)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dhcphost1.Renew()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 11. RetrieveRouterStats

**方法功能**: 获取DHCP统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| StateBoundNum | str | ⚪ | 当前Bound状态的client数量 | - |
| StateInitNum | str | ⚪ | 当前Init状态的client数量 | - |
| StateRequestingNum | str | ⚪ | 当前Requesting状态的client数量 | - |
| ACKRxCount | str | ⚪ | 接收ACK数量 | - |
| NAKRxCount | str | ⚪ | 接收NAK数量 | - |
| ReleaseRxCount | str | ⚪ | 接收Release数量 | - |
| ForceRenewRxCount | str | ⚪ | 接收ForceRenew数量 | - |
| OfferRxCount | str | ⚪ | 接收Offer数量 | - |
| DiscoverTxCount | str | ⚪ | 发送Discover数量 | - |
| RequestTxCount | str | ⚪ | 发送Request数量 | - |
| DeclineTxCount | str | ⚪ | 发送Decline数量 | - |
| ACKTxCount | str | ⚪ | 发送ACK数量 | - |
| NAKTxCount | str | ⚪ | 发送NAK数量 | - |
| ReleaseTxCount | str | ⚪ | 发送Release数量 | - |
| ForceRenewTxCount | str | ⚪ | 发送ForceRenew数量 | - |
| OfferTxCount | str | ⚪ | 发送Offer数量 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
res = dhcphost1.RetrieveRouterStats(ACKRxCount='ACKRxCount')
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 12. RetrieveRouter

**方法功能**: 获取DHCP Host配置

**入口参数**: 与SetSession参数相同,用于指定要获取的配置项

**出口参数**: 以字典形式返回,键为参数名,值为参数对应的取值

**Python示例**:
```python
res = dhcphost1.RetrieveRouter(Count='Count')
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

## 使用说明

### DHCP状态机

DHCP客户端有以下几个主要状态:

1. **INIT**: 初始状态
2. **SELECTING**: 等待Offer
3. **REQUESTING**: 等待ACK
4. **BOUND**: 已获得IP地址
5. **RENEWING**: 尝试续租(T1计时器到期)
6. **REBINDING**: 尝试重新绑定(T2计时器到期)

### 基本使用流程

1. **创建DHCP Host**: 通过Port.CreateHost()创建DHCP Host对象
2. **配置参数**: 使用SetSession配置DHCP参数
3. **启动DHCP**: 使用Bind()启动绑定过程
4. **获取IP**: DHCP服务器分配IP地址
5. **续租IP**: 使用Renew()续租IP地址
6. **释放IP**: 使用Release()释放IP地址

### VLAN配置

DHCP支持单层和双层VLAN标签:
```python
dhcphost1.SetSession(
    Count=10,
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1,  # 每个host递增1
    VlanType2="0x88A8",
    VlanId2=200,
    VlanIdModifier2=1
)
```

### DHCP Relay Agent Option (Option 82)

配置Option 82用于DHCP中继场景:
```python
dhcphost1.SetSession(
    FlagRelayAgentOption=True,
    CircuitId="vlan100",
    RemoteId="switch01"
)
```

### DHCP Options配置

自定义DHCP Options:
```python
dhcphost1.SetSession(
    DiscoveryOptionType=["submask", "DNS", "Gateway"],
    DiscoveryOptionValue=["255.255.255.0", "8.8.8.8", "10.0.0.1"]
)
```

### 连接速率控制

控制DHCP客户端的连接和断开速率:
```python
dhcphost1.SetSession(
    Count=100,
    ConnectRate=50,  # 每秒建立50个连接
    DisConnectRate=10  # 每秒断开10个连接
)
```

---

## 注意事项

1. **MAC地址格式**: 支持三种MAC地址表示方式: "00:11:22:33:44:55", "00-11-22-33-44-55", "0011.2233.4455"
2. **PoolName**: 必须与流量配置中的地址池名称一致
3. **VLAN封装**: VLAN类型必须是标准枚举值: 0x8100(802.1Q), 0x9100(802.1ad), 0x88A8, 0x9200
4. **广播标志**: FlagBroadcast=1使用广播,FlagBroadcast=0使用单播
5. **AutoRetryNum**: 设置DHCP客户端最大重试次数
6. **Renew vs ReBind**:
   - Renew: 单播REQUEST到原服务器(T1到期,一般为租期50%)
   - ReBind: 广播REQUEST到所有服务器(T2到期,一般为租期87.5%)
7. **Release vs Abort**:
   - Release: 正常释放IP,发送DHCP RELEASE
   - Abort: 强制中止,不发送RELEASE
8. **Reboot**: 释放当前IP并重新申请,会请求之前分配的IP地址
9. **ApplyFlag**: 大多数方法支持ApplyFlag=False用于只配置不立即下发

---

## DHCP Option类型

支持的Option类型:

| Option名称 | Option编号 | 描述 |
|-----------|-----------|------|
| submask | 1 | 子网掩码 |
| DNS | 6 | DNS服务器 |
| Gateway | 3 | 网关地址 |
| RelayAgent | 82 | Relay Agent Information |

---

**文档版本**: 1.0
**最后更新**: 2024-03-12
**维护人员**: zhouyuanhui(24755), liuzhihui(12041), liuxia(18695)
