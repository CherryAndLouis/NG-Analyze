---
tags: [test-automation, testmaster, hlapi, pppoev6]
keywords: [PPPOEv6, pppoev6client_session, IPv6, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.pppoev6.pppoev6client_session
category: HLAPI接口
source: 测试仪源文档
---

# PPPOEv6 (pppoev6client_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.pppoev6.pppoev6client_session`
**基类**: `STMAutoNode`
**描述**: PPPoEv6客户端类,用于模拟IPv6 PPPoE客户端行为,包括认证、连接管理、统计等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | SetSession | 配置PPPoEv6 Client参数 |
| 2 | Enable | 使能PPPoEv6 Client |
| 3 | Disable | 停止PPPoEv6 Client |
| 4 | Abort | 断开PPPoE连接(不发送断开连接报文) |
| 5 | Retry | 重试PPPoE对等体 |
| 6 | RetrieveRouterStats | 获取PPPoE统计信息 |
| 7 | Close | 断开PPPoE用户连接 |
| 8 | RetryFailedPeer | 重试失败的PPPoE对等体 |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置PPPoEv6 Client参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| HostName | str | ⚪ | 主机对象名称 | - |
| Count | int | ✅ | 模拟的主机数量 | - |
| Active | str | ⚪ | 使能该仿真功能与否: Enable/Disable | - |
| LocalMac | str | ✅ | 本地MAC地址,当模拟主机数>1时递增 | - |
| LocalMacModifier | str | ⚪ | MAC地址变化步长 | - |
| PoolName | str | ✅ | 地址池名称,用于创建流量的目的地址和源地址,仪表应完成相应的地址变化和封装 | - |
| PPPoEServerName | str | ⚪ | PPPoEv6服务器名称 | - |
| MRU | int | ⚪ | 最大接收单位(自动配置MRU设置为disable时可配),单位:字节 | 1500 |
| AuthenticationRole | str | ✅ | 认证类型: PAPSender/CHAPResponder/PAPSenderOrCHAPResponder | - |
| Username | str | ⚪ | 用户名 | - |
| Password | str | ⚪ | 用户密码 | - |
| ConnectRate | int | ⚪ | 连接速率 | - |
| DisConnectRate | int | ⚪ | 断开连接速率 | - |
| PPPoERetransmitTimer | int | ⚪ | PPPoE最大传输时间间隔(PADI,PADR),单位:秒 | - |
| PPPoEMaxRetransmitCount | int | ⚪ | PPPoE最大重传次数 | - |
| VlanType1 | str | ⚪ | 一层VLAN类型: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    AuthenticationRole="CHAPResponder",
    Username="test",
    Password="h3c_123456",
    PPPoERetransmitTimer=3,
    PPPoEMaxRetransmitCount=10,
    ConnectRate=10,
    DisconnectRate=10
)

# 带VLAN配置(双层VLAN)
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=66,
    VlanIdModifier1=0,
    VlanType2="0x8100",
    VlanId2=100,
    VlanIdModifier2=0,
    AuthenticationRole="CHAPResponder",
    Username="test",
    Password="h3c_123456",
    PPPoERetransmitTimer=3,
    PPPoEMaxRetransmitCount=10,
    ConnectRate=10,
    DisconnectRate=10
)

# PAP认证
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    AuthenticationRole="PAPSender",
    Username="user",
    Password="pass123",
    ConnectRate=5,
    DisconnectRate=5
)

# 自定义MRU
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    MRU=1492,  # 常见的PPPoE MTU值
    AuthenticationRole="CHAPResponder",
    Username="test",
    Password="h3c_123456"
)

# 指定PPPoE服务器
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    PPPoEServerName="pppoe_server",
    AuthenticationRole="CHAPResponder",
    Username="test",
    Password="h3c_123456"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 2. Enable

**方法功能**: 使能PPPoEv6 Client仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoev6Client1.Enable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 3. Disable

**方法功能**: 停止PPPoEv6 Client仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoev6Client1.Disable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 4. Abort

**方法功能**: 断开PPPoE连接,不发送断开连接报文

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoev6Client1.Abort()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 5. Retry

**方法功能**: 重试PPPoE对等体

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoev6Client1.Retry()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 6. RetrieveRouterStats

**方法功能**: 获取PPPoE统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PadoRxCount | str | ⚪ | 接收PADO报文数量 | - |
| padsRxCount | str | ⚪ | 接收PADS报文数量 | - |
| PadtRxCount | str | ⚪ | 接收PADT报文数量 | - |
| PadiTxCount | str | ⚪ | 发送PADI报文数量 | - |
| PadrTxCount | str | ⚪ | 发送PADR报文数量 | - |
| PadtTxCount | str | ⚪ | 发送PADT报文数量 | - |
| SessionAttempedCount | str | ⚪ | 会话尝试次数 | - |
| SessionFailedCount | str | ⚪ | 会话失败次数 | - |
| SessionEstablishedCount | str | ⚪ | 会话建立次数 | - |
| SessionClosedCount | str | ⚪ | 关闭的会话次数 | - |
| SessionMaxEstTime | str | ⚪ | 最大建立连接时间 | - |
| SessionMinEstTime | str | ⚪ | 最小建立连接时间 | - |
| SessionAveEstTime | str | ⚪ | 平均建立连接时间 | - |
| LcpConfigRxRequest | str | ⚪ | 接收LCP Config Request报文数量 | - |
| LcpConfigRxAck | str | ⚪ | 接收LCP Config Ack报文数量 | - |
| LcpConfigRxNak | str | ⚪ | 接收LCP Config Nak报文数量 | - |
| LcpConfigRxReject | str | ⚪ | 接收LCP Config Reject报文数量 | - |
| LcpTerminateRxRequest | str | ⚪ | 接收LCP Terminate Request报文数量 | - |
| LcpEchoRxReply | str | ⚪ | 接收LCP Echo Reply报文数量 | - |
| LcpTerminateRxAck | str | ⚪ | 接收LCP Terminate Ack报文数量 | - |
| LcpEchoRxRequest | str | ⚪ | 接收LCP Echo Request报文数量 | - |
| LcpConfigTxRequest | str | ⚪ | 发送LCP Config Request报文数量 | - |
| LcpConfigTxAck | str | ⚪ | 发送LCP Config Ack报文数量 | - |
| LcpConfigTxNak | str | ⚪ | 发送LCP Config Nak报文数量 | - |
| LcpConfigTxReject | str | ⚪ | 发送LCP Config Reject报文数量 | - |
| LcpTerminateTxRequest | str | ⚪ | 发送LCP Terminate Request报文数量 | - |
| LcpTerminateTxAck | str | ⚪ | 发送LCP Terminate Ack报文数量 | - |
| LcpEchoTxRequest | str | ⚪ | 发送LCP Echo Request报文数量 | - |
| LcpEchoTxReply | str | ⚪ | 发送LCP Echo Reply报文数量 | - |
| SessionRate | str | ⚪ | 发送Session的平均速率 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
# 获取基本会话统计
stats = pppoev6Client1.RetrieveRouterStats(
    SessionEstablishedCount="SessionEstablishedCount",
    SessionFailedCount="SessionFailedCount",
    SessionRate="SessionRate"
)
print(f"会话建立数: {stats['SessionEstablishedCount']}")
print(f"会话失败数: {stats['SessionFailedCount']}")
print(f"会话速率: {stats['SessionRate']}")

# 获取PPPoE Discovery阶段统计
stats = pppoev6Client1.RetrieveRouterStats(
    PadoRxCount="PadoRxCount",
    padsRxCount="padsRxCount",
    PadiTxCount="PadiTxCount",
    PadrTxCount="PadrTxCount"
)

# 获取LCP统计
stats = pppoev6Client1.RetrieveRouterStats(
    LcpConfigRxRequest="LcpConfigRxRequest",
    LcpConfigTxAck="LcpConfigTxAck",
    LcpEchoTxRequest="LcpEchoTxRequest",
    LcpEchoRxReply="LcpEchoRxReply"
)

# 获取会话建立时间统计
stats = pppoev6Client1.RetrieveRouterStats(
    SessionMaxEstTime="SessionMaxEstTime",
    SessionMinEstTime="SessionMinEstTime",
    SessionAveEstTime="SessionAveEstTime"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 7. Close

**方法功能**: 断开PPPoE用户连接

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoev6Client1.Close()
```

**作者**: zhouyuanhui 24755
**日期**: 2023-01-03

---

### 8. RetryFailedPeer

**方法功能**: 重试失败的PPPoE对等体

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoev6Client1.RetryFailedPeer()
```

**作者**: wanglin ys43730
**日期**: 2024-04-12

---

## 使用说明

### PPPoEv6概述

PPPoEv6(Point-to-Point Protocol over Ethernet for IPv6)是以太网上的IPv6点对点协议。

#### PPPoEv6与PPPoE的区别

1. **网络层协议**: PPPoEv6使用IPv6CP,PPPoE使用IPCP
2. **地址分配**: PPPoEv6通过IPv6CP协商接口标识符,通过ND/RA获取IPv6地址
3. **DNS**: PPPoEv6通过RA获取DNS服务器地址

### 基本使用流程

1. **创建PPPoEv6 Client**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用SetSession配置PPPoEv6参数
3. **使能Client**: 使用Enable()使能PPPoEv6 Client
4. **启动设备**: 使用StartRouter()启动设备
5. **获取统计**: 使用RetrieveRouterStats获取统计信息
6. **断开连接**: 使用Close()正常断开或Abort()强制断开

### 典型应用场景

```python
# 1. 创建PPPoEv6 Client
pppoev6Client1 = port.CreateRouter("pppoev6Client1", "pppoev6")

# 2. 配置参数
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    AuthenticationRole="CHAPResponder",
    Username="test",
    Password="h3c_123456",
    PPPoERetransmitTimer=3,
    PPPoEMaxRetransmitCount=10,
    ConnectRate=10,
    DisconnectRate=10
)

# 3. 使能PPPoEv6 Client
pppoev6Client1.Enable()

# 4. 启动设备
pppoev6Client1.StartRouter()

# 5. 等待连接建立
time.sleep(10)

# 6. 获取统计信息
stats = pppoev6Client1.RetrieveRouterStats(
    SessionEstablishedCount="SessionEstablishedCount",
    SessionRate="SessionRate"
)
print(f"会话建立数: {stats['SessionEstablishedCount']}")
print(f"会话速率: {stats['SessionRate']}")

# 7. 断开连接
pppoev6Client1.Close()
```

### 认证配置

PPPoEv6支持三种认证模式:

```python
# CHAP认证(推荐)
pppoev6Client1.SetSession(
    AuthenticationRole="CHAPResponder",
    Username="test",
    Password="h3c_123456"
)

# PAP认证
pppoev6Client1.SetSession(
    AuthenticationRole="PAPSender",
    Username="test",
    Password="h3c_123456"
)

# PAP或CHAP
pppoev6Client1.SetSession(
    AuthenticationRole="PAPSenderOrCHAPResponder",
    Username="test",
    Password="h3c_123456"
)
```

### VLAN支持

PPPoEv6支持单层和双层VLAN标签:

```python
# 无VLAN
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01"
)

# 单层VLAN
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN(QinQ)
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=0,
    VlanType2="0x88A8",
    VlanId2=200,
    VlanIdModifier2=0
)
```

### MRU配置

最大接收单元(MRU)配置:

```python
# 标准PPPoE MTU(1492字节)
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    MRU=1492
)

# 增大MRU(某些网络支持jumbo frame)
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    MRU=9000
)
```

### 连接速率控制

控制PPPoEv6客户端的连接和断开速率:

```python
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    ConnectRate=100,  # 每秒建立100个连接
    DisconnectRate=50  # 每秒断开50个连接
)
```

### MAC地址生成

多个PPPoEv6 Client时,MAC地址自动递增:

```python
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    Count=10
)
# Client 1: 00:11:94:00:00:01
# Client 2: 00:11:94:00:00:02
# Client 3: 00:11:94:00:00:03
# ...
# Client 10: 00:11:94:00:00:0a
```

### 重试机制

```python
# 配置重传参数
pppoev6Client1.SetSession(
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    PPPoERetransmitTimer=3,  # 重传间隔3秒
    PPPoEMaxRetransmitCount=10  # 最多重传10次
)

# 手动重试失败的连接
pppoev6Client1.Retry()

# 重试失败的特定对等体
pppoev6Client1.RetryFailedPeer()
```

---

## 注意事项

1. **PoolName**: 必选参数,用于流量地址池,影响流量创建时的源地址和目的地址
2. **AuthenticationRole**: 必选参数,必须明确指定认证类型(PAPSender/CHAPResponder/PAPSenderOrCHAPResponder)
3. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
4. **PPPoE重传**: PPPoERetransmitTimer和PPPoEMaxRetransmitCount控制Discovery阶段重传
5. **MRU**: 默认1500字节,PPPoE通常设置为1492字节
6. **连接速率**: ConnectRate和DisconnectRate控制连接建立和断开的速率
7. **LocalMacModifier**: MAC地址从最后一位开始递增
8. **ApplyFlag**: Enable和Disable支持ApplyFlag参数
9. **启动设备**: Enable后需要使用StartRouter启动设备
10. **断开连接**: Close正常断开(发送PADT),Abort强制断开(不发送PADT)
11. **IPv6CP**: PPPoEv6使用IPv6CP协商接口标识符,而不是IPCP
12. **地址获取**: IPv6地址通过ND/RA获取,不是通过PPP协商

---

## PPPoEv6报文类型

### Discovery阶段报文

| 报文类型 | 全称 | 方向 | 作用 |
|---------|------|------|------|
| PADI | PPPoE Active Discovery Initiation | Client→Server(广播) | 客户端广播寻找服务器 |
| PADO | PPPoE Active Discovery Offer | Server→Client(单播) | 服务器响应,提供AC名称 |
| PADR | PPPoE Active Discovery Request | Client→Server(单播) | 客户端请求建立会话 |
| PADS | PPPoE Active Discovery Session-confirmation | Server→Client(单播) | 服务器确认建立会话 |
| PADT | PPPoE Active Discovery Terminate | Client/Server→对方 | 终止PPPoE会话 |

### PPP协议字段

| 协议 | 协议字段 | 值 | 描述 |
|------|---------|-----|------|
| LCP | Link Control Protocol | 0xC021 | 链路控制协议 |
| PAP | Password Authentication Protocol | 0xC023 | 密码认证协议 |
| CHAP | Challenge Handshake Authentication Protocol | 0xC223 | 挑战握手认证协议 |
| IPv6CP | IPv6 Control Protocol | 0x8057 | IPv6控制协议 |

---

## PPPoE vs PPPoEv6对比

| 特性 | PPPoE | PPPoEv6 |
|-----|-------|---------|
| 网络层协议 | IPCP | IPv6CP |
| 地址协商 | IPCP协商IPv4地址 | IPv6CP协商接口标识符 |
| 地址获取 | 通过IPCP获取 | 通过ND/RA获取 |
| DNS协商 | 通过IPCP | 通过RA获取 |
| MTU | 1492(典型) | 1492(典型) |
| 认证方式 | PAP/CHAP | PAP/CHAP |
| Discovery阶段 | 相同 | 相同 |

---

## 常见问题排查

1. **无法建立PPPoEv6连接**:
   - 检查PPPoE服务器是否支持IPv6
   - 确认VLAN配置正确
   - 验证用户名和密码
   - 检查PPPoERetransmitTimer和PPPoEMaxRetransmitCount设置

2. **认证失败**:
   - 确认AuthenticationRole与服务器配置匹配
   - 验证用户名和密码正确
   - 检查服务器是否支持该认证方式

3. **无法获取IPv6地址**:
   - 检查服务器是否发送RA报文
   - 验证IPv6CP协商是否成功
   - 确认前缀授权配置

4. **连接建立速率慢**:
   - 调整PPPoERetransmitTimer(减小)
   - 调整PPPoEMaxRetransmitCount(减小)
   - 增加ConnectRate值

5. **MAC地址冲突**:
   - 确保LocalMac唯一
   - 检查LocalMacModifier设置
   - 验证Count数量合理

6. **统计信息异常**:
   - 检查SessionEstablishedCount与SessionAttempedCount
   - 验证SessionFailedCount
   - 检查LCP阶段的统计信息

---

## PPPoEv6状态机

```
[Client]                    [Server]
   |                            |
   |--- PADI(广播) ------------->|
   |<-- PADO(单播) -------------|
   |--- PADR(单传) ------------>|
   |<-- PADS(单播) -------------|
   |                            |
   |        [LCP Setup]         |
   |--- LCP Config Request ---->|
   |<-- LCP Config Ack ---------|
   |                            |
   |        [Authentication]    |
   |--- CHAP Response --------->| (或PAP)
   |<-- CHAP Success -----------|
   |                            |
   |        [IPv6CP]            |
   |--- IPv6CP Config Request -->|
   |<-- IPv6CP Config Ack -------|
   |                            |
   |        [ND/RA]             |
   |--- Router Solicitation ---->|
   |<-- Router Advertisement ----|
   |                            |
   |      [Session Established] |
   |      (IPv6 Address Ready)  |
   |                            |
   |--- PADT ------------------>| (或Close)
   |                            |
```

---

## IPv6地址获取流程

PPPoEv6客户端获取IPv6地址的流程:

1. **PPPoE Discovery**: 建立PPPoE会话
2. **LCP协商**: 建立链路
3. **认证**: PAP或CHAP认证
4. **IPv6CP协商**: 协商接口标识符(Interface Identifier)
5. **Router Solicitation**: 发送RS报文
6. **Router Advertisement**: 接收RA报文,获取:
   - 前缀信息(Prefix Information)
   - DNS服务器地址(RDNSS)
   - MTU
7. **地址生成**: 根据前缀+接口标识符生成IPv6地址
8. **DAD**: 重复地址检测

---

**文档版本**: 1.0
**最后更新**: 2024-04-12
**维护人员**: jiangxue(19310), zhouyuanhui(24755), wanglin(ys43730)
