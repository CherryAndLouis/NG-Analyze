---
tags: [test-automation, testmaster, hlapi, dhcp, dhcpv4]
keywords: [DHCP, DHCPv4Server, dhcpv4server, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.dhcp.dhcpv4server
category: HLAPI接口
source: 测试仪源文档
---

# DHCPv4Server (dhcpv4server) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.dhcp.dhcpv4server`
**基类**: `STMAutoNode`
**描述**: DHCPv4服务器类,用于模拟DHCP Server行为,为DHCP客户端分配IP地址、网关、租期等网络配置参数

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | SetSession | 配置DHCP Server属性 |
| 2 | RetrieveRouter | 获取DHCP Server配置信息 |
| 3 | Enable | 使能DHCP Server |
| 4 | Disable | 去使能DHCP Server |
| 5 | ForceRenew | 发送强制续租报文(Forcerenew) |
| 6 | Reboot | 重启DHCP Server仿真 |
| 7 | ClearStats | 清除DHCP统计信息 |
| 8 | RetrieveRouterStats | 获取DHCP统计信息 |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置DHCP Server属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | DHCP Server设备个数 | - |
| TesterIpAddr | str | ⚪ | 测试仪的IP地址(也可用TestIpAddr) | - |
| LocalMac | str | ⚪ | MAC地址 | - |
| PoolName | str | ⚪ | 地址池名称,可用于创建流量的目的地址和源地址 | - |
| Active | bool | ⚪ | 是否使能该仿真功能 | True |
| FlagGateway | str | ⚪ | 是否配置网关: true/false | False |
| Ipv4Gateway | str | ⚪ | IPv4网关地址 | 192.0.0.1 |
| LeaseTime | int | ⚪ | 租用时间(秒) | 3600 |
| PoolStart | str | ⚪ | 地址池起始IP地址 | 192.0.0.1 |
| PoolNum | int | ⚪ | 地址池数量 | 254 |
| PoolModifier | str | ⚪ | 地址池IP地址递增步长 | 0.0.0.1 |
| DhcpOfferOption | str | ⚪ | DHCP Offer报文的Option 82子选项182 | - |
| DhcpAckOption | str | ⚪ | DHCP ACK报文的Option 82子选项152 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID递增步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID递增步长 | - |
| Encapsulation | str | ⚪ | 封装类型: EthernetII/SNAP/NAP | - |
| RenewalTime | float | ⚪ | 续租时间(T1) | - |
| RebindingTime | float | ⚪ | 重绑定时间(T2) | - |
| MinAllowedLeaseTime | int | ⚪ | 最小允许租期 | - |
| DeclineReserveTime | int | ⚪ | Decline保留时间 | - |
| OfferReserveTime | int | ⚪ | Offer保留时间 | - |
| ServerHostName | str | ⚪ | 服务器主机名 | - |
| PoolHostAddressStep | str | ⚪ | 地址池起始地址 | - |
| EnableCustomPool | bool | ⚪ | 是否启用自定义地址池 | - |
| PoolHostAddressPrefixLength | int | ⚪ | 地址池前缀长度 | - |
| LimitPoolHostAddressCount | bool | ⚪ | 是否限制地址池数量 | - |
| RouterList | str | ⚪ | 路由器列表 | - |
| PoolHostAddressCount | int | ⚪ | 地址池主机地址数量 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
Server1.SetSession(Count=10)

# 完整配置
Server1.SetSession(
    Count=100,
    TestIpAddr="192.168.1.1",
    LocalMac="00:11:22:33:44:55",
    PoolName="pool1",
    Active=True,
    FlagGateway="true",
    Ipv4Gateway="192.168.1.254",
    LeaseTime=86400,
    PoolStart="192.168.2.1",
    PoolNum=200,
    PoolModifier="0.0.0.1"
)

# 带VLAN配置
Server1.SetSession(
    Count=50,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    PoolNum=100,
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN配置
Server1.SetSession(
    Count=50,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)

# 自定义租期配置
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    LeaseTime=7200,
    RenewalTime=3600,
    RebindingTime=6300
)
```

---

### 2. RetrieveRouter

**方法功能**: 获取DHCP Server的配置信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ⚪ | DHCP Server设备个数 | - |
| TesterIpAddr | str | ⚪ | 测试仪的IP地址 | - |
| LocalMac | str | ⚪ | MAC地址 | - |
| PoolName | str | ⚪ | 地址池名称 | - |
| Active | bool | ⚪ | 是否使能 | - |
| FlagGateway | str | ⚪ | 是否配置网关 | - |
| Ipv4Gateway | str | ⚪ | IPv4网关地址 | - |
| LeaseTime | int | ⚪ | 租用时间(秒) | - |
| PoolStart | str | ⚪ | 地址池起始IP地址 | - |
| PoolNum | int | ⚪ | 地址池数量 | - |
| PoolModifier | str | ⚪ | 地址池IP地址递增步长 | - |
| DhcpOfferOption | str | ⚪ | DHCP Offer报文Option 82 | - |
| DhcpAckOption | str | ⚪ | DHCP ACK报文Option 82 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID递增步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID递增步长 | - |
| Encapsulation | str | ⚪ | 封装类型 | - |

**出口参数**: 成功返回配置值,失败返回False

**Python示例**:
```python
# 获取Server数量
count = Server1.RetrieveRouter(Count="Count")

# 获取地址池起始地址
pool_start = Server1.RetrieveRouter(PoolStart="PoolStart")

# 获取租期时间
lease_time = Server1.RetrieveRouter(LeaseTime="LeaseTime")

# 获取网关配置
gateway = Server1.RetrieveRouter(Ipv4Gateway="Ipv4Gateway")
```

---

### 3. Enable

**方法功能**: 使能DHCP Server

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 使能DHCP Server
Server1.Enable()

# 仅配置不下发
Server1.Enable(ApplyFlag=False)
```

---

### 4. Disable

**方法功能**: 去使能DHCP Server

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 去使能DHCP Server
Server1.Disable()
```

---

### 5. ForceRenew

**方法功能**: 发送强制续租报文(Forcerenew),强制客户端续租

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 发送强制续租报文
Server1.ForceRenew()
```

---

### 6. Reboot

**方法功能**: 重启DHCP Server仿真

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 重启DHCP Server
Server1.Reboot()
```

---

### 7. ClearStats

**方法功能**: 清除DHCP统计信息,为下次统计做准备

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 清除统计信息
Server1.ClearStats()
```

---

### 8. RetrieveRouterStats

**方法功能**: 获取DHCP统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| DiscoverRxCount | str | ⚪ | 接收Discover报文数量 | - |
| RequestRxCount | str | ⚪ | 接收Request报文数量 | - |
| DeclineRxCount | str | ⚪ | 接收Decline报文数量 | - |
| ReleaseRxCount | str | ⚪ | 接收Release报文数量 | - |
| ACKTxCount | str | ⚪ | 发送ACK报文数量 | - |
| NAKTxCount | str | ⚪ | 发送NAK报文数量 | - |
| OfferTxCount | str | ⚪ | 发送Offer报文数量 | - |

**出口参数**: 成功返回统计值,失败返回False

**Python示例**:
```python
# 获取接收的Discover数量
discover_count = Server1.RetrieveRouterStats(DiscoverRxCount="DiscoverRxCount")

# 获取发送的Offer数量
offer_count = Server1.RetrieveRouterStats(OfferTxCount="OfferTxCount")

# 获取发送的ACK数量
ack_count = Server1.RetrieveRouterStats(ACKTxCount="ACKTxCount")

# 获取接收的Request数量
request_count = Server1.RetrieveRouterStats(RequestRxCount="RequestRxCount")

# 获取多个统计
stats = Server1.RetrieveRouterStats(
    DiscoverRxCount="DiscoverRxCount",
    OfferTxCount="OfferTxCount",
    ACKTxCount="ACKTxCount"
)
```

---

## 使用说明

### DHCP协议概述

DHCP(Dynamic Host Configuration Protocol)用于为主机自动分配IP地址和网络配置参数。

#### DHCP报文类型

| 报文类型 | 方向 | 功能 |
|---------|------|------|
| DHCP Discover | Client → Server | 客户端广播发现服务器 |
| DHCP Offer | Server → Client | 服务器提供IP地址 |
| DHCP Request | Client → Server | 客户端请求IP地址 |
| DHCP ACK | Server → Client | 服务器确认分配 |
| DHCP NAK | Server → Client | 服务器拒绝分配 |
| DHCP Decline | Client → Server | 客户端拒绝IP地址 |
| DHCP Release | Client → Server | 客户端释放IP地址 |
| DHCP Forcerenew | Server → Client | 服务器强制续租 |

### 基本使用流程

1. **创建DHCP Server**: 通过Port.CreateDhcpv4Server()创建
2. **配置参数**: 使用SetSession配置DHCP Server
3. **使能Server**: 使用Enable()使能DHCP Server
4. **统计信息**: 使用RetrieveRouterStats获取统计信息
5. **清除统计**: 使用ClearStats()清除统计
6. **去使能**: 使用Disable()去使能

### 典型应用场景

```python
# 场景1: 基本DHCP Server配置
# 1. 配置DHCP Server
Server1.SetSession(
    Count=10,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    PoolNum=100,
    LeaseTime=86400,
    FlagGateway="true",
    Ipv4Gateway="192.168.1.254"
)

# 2. 使能DHCP Server
Server1.Enable()

# 场景2: 带VLAN的DHCP Server
# 1. 配置DHCP Server(带单层VLAN)
Server1.SetSession(
    Count=50,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    PoolNum=200,
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 2. 使能DHCP Server
Server1.Enable()

# 场景3: 带双层VLAN的DHCP Server
# 1. 配置DHCP Server(带双层VLAN)
Server1.SetSession(
    Count=100,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)

# 2. 使能DHCP Server
Server1.Enable()

# 场景4: 自定义租期配置
# 1. 配置DHCP Server
Server1.SetSession(
    Count=100,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    LeaseTime=7200,
    RenewalTime=3600,
    RebindingTime=6300
)

# 2. 使能DHCP Server
Server1.Enable()

# 场景5: 强制续租
# 1. 发送强制续租报文
Server1.ForceRenew()

# 场景6: 统计信息获取
# 1. 清除统计
Server1.ClearStats()

# 2. 等待一段时间
time.sleep(60)

# 3. 获取统计信息
discover_count = Server1.RetrieveRouterStats(DiscoverRxCount="DiscoverRxCount")
offer_count = Server1.RetrieveRouterStats(OfferTxCount="OfferTxCount")
ack_count = Server1.RetrieveRouterStats(ACKTxCount="ACKTxCount")

print(f"Discover: {discover_count}")
print(f"Offer: {offer_count}")
print(f"ACK: {ack_count}")

# 场景7: 重启DHCP Server
# 1. 重启DHCP Server
Server1.Reboot()
```

### 地址池配置

DHCP Server使用地址池为客户端分配IP地址:

```python
# 基本地址池
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    PoolNum=200,
    PoolModifier="0.0.0.1"
)
# 生成: 192.168.2.1 - 192.168.2.200

# 大地址池
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    PoolNum=254,
    PoolModifier="0.0.0.1"
)
# 生成: 192.168.2.1 - 192.168.2.254

# 多网段地址池
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    PoolNum=100,
    PoolModifier="0.0.1.0"
)
# 生成: 192.168.2.1, 192.168.3.1, ..., 192.168.101.1
```

### 租期配置

DHCP租期相关参数:

```python
# 基本租期配置
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    LeaseTime=86400  # 24小时
)

# 完整租期配置
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    LeaseTime=86400,       # 总租期: 24小时
    RenewalTime=43200,     # T1: 12小时 (50%租期)
    RebindingTime=75600    # T2: 21小时 (87.5%租期)
)
```

### 网关配置

DHCP Server可以为客户端分配网关:

```python
# 配置网关
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    FlagGateway="true",
    Ipv4Gateway="192.168.1.254"
)

# 多网关配置
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    FlagGateway="true",
    RouterList="192.168.1.254,192.168.1.253"
)
```

### VLAN支持

DHCP Server支持单层和双层VLAN:

```python
# 单层VLAN
Server1.SetSession(
    Count=50,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN(QinQ)
Server1.SetSession(
    Count=50,
    TestIpAddr="192.168.1.1",
    PoolStart="192.168.2.1",
    VlanType1="0x8100",
    VlanId1=100,
    VlanType2="0x88A8",
    VlanId2=200
)
```

### Option 82配置

DHCP Option 82(Relay Agent Information)用于中继代理信息:

```python
# 配置Offer Option 82
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    DhcpOfferOption="option182_value"
)

# 配置ACK Option 82
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    DhcpAckOption="option152_value"
)
```

### 封装类型

DHCP Server支持不同的以太网封装:

```python
# EthernetII封装
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    Encapsulation="EthernetII"
)

# SNAP封装
Server1.SetSession(
    Count=100,
    PoolStart="192.168.2.1",
    Encapsulation="SNAP"
)
```

### DHCP交互流程

```
客户端                              DHCP Server
  |                                    |
  |------- DHCP Discover ----------->  |
  |                                    |
  |<------ DHCP Offer ----------------  |
  |                                    |
  |------- DHCP Request ------------>  |
  |                                    |
  |<------ DHCP ACK ------------------  |
  |                                    |
```

### 租期续租流程

```
客户端                              DHCP Server
  |                                    |
  | T1时刻 (50%租期)                    |
  |------- DHCP Request ------------>  |
  |<------ DHCP ACK ------------------  |
  |                                    |
  | T2时刻 (87.5%租期)                  |
  |------- DHCP Request ------------>  | (广播)
  |<------ DHCP ACK ------------------  |
  |                                    |
  | 租期到期                            |
  |------- DHCP Release ------------>  |
  |                                    |
```

---

## 注意事项

1. **Count**: 必须指定DHCP Server设备个数
2. **PoolStart**: 地址池起始地址必须配置
3. **PoolNum**: 地址池数量不能超过254(单个/24网段)
4. **PoolModifier**: 地址递增步长必须合理设置
5. **LeaseTime**: 租期单位为秒,默认3600秒(1小时)
6. **RenewalTime**: T1通常设置为租期的50%
7. **RebindingTime**: T2通常设置为租期的87.5%
8. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
9. **VlanIdModifier**: VLAN ID递增步长数量应与Count一致
10. **ApplyFlag**: Enable和Disable支持ApplyFlag参数
11. **FlagGateway**: 设置为"true"时必须配置Ipv4Gateway
12. **地址池范围**: 确保地址池不与网络中其他IP冲突
13. **ClearStats**: 获取统计前建议先清除旧统计
14. **ForceRenew**: 强制续租会触发客户端重新续租

---

## DHCP时间参数

| 参数 | 含义 | 典型值 |
|------|------|--------|
| LeaseTime | 总租期 | 86400秒(24小时) |
| RenewalTime (T1) | 续租时间 | 43200秒(50%租期) |
| RebindingTime (T2) | 重绑定时间 | 75600秒(87.5%租期) |
| OfferReserveTime | Offer保留时间 | 60秒 |
| DeclineReserveTime | Decline保留时间 | 60秒 |

---

## DHCP状态机

| 状态 | 描述 |
|------|------|
| INIT | 初始化状态 |
| SELECTING | 选择DHCP Server |
| REQUESTING | 请求IP地址 |
| BOUND | 已获得IP地址 |
| RENEWING | 续租中(T1) |
| REBINDING | 重绑定中(T2) |
| INIT-REBOOT | 重启后尝试验证租约 |

---

## 常见问题排查

1. **客户端无法获取IP**:
   - 检查地址池配置
   - 验证PoolStart和PoolNum
   - 确认网络连通性

2. **租期过短**:
   - 检查LeaseTime配置
   - 验证RenewalTime和RebindingTime

3. **VLAN配置错误**:
   - 检查VLAN类型是否正确
   - 验证VLAN ID在有效范围内(1-4094)
   - 确认VLAN配置与网络匹配

4. **网关分配失败**:
   - 确认FlagGateway设置为"true"
   - 验证Ipv4Gateway地址正确
   - 检查RouterList配置

5. **统计信息异常**:
   - 使用ClearStats清除旧统计
   - 等待足够时间再获取统计
   - 验证DHCP交互是否正常

---

## DHCP vs BOOTP

| 特性 | DHCP | BOOTP |
|-----|------|-------|
| 地址分配 | 动态 | 静态 |
| 租期 | 支持 | 不支持 |
| 配置参数 | 丰富 | 有限 |
| 自动配置 | 完全自动 | 需要预配置 |
| 适用场景 | 临时网络 | 固定主机 |

---

**文档版本**: 1.0
**最后更新**: 2022-07-08
**维护人员**: zhouyuanhui(24755)
