---
tags: [test-automation, testmaster, hlapi, pppoe]
keywords: [PPPOE, pppoeclient_session, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.pppoe.pppoeclient_session
category: HLAPI接口
source: 测试仪源文档
---

# PPPOE (pppoeclient_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.pppoe.pppoeclient_session`
**基类**: `STMAutoNode`
**描述**: PPPoE客户端类,用于模拟PPPoE客户端行为,包括认证、连接管理、统计等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | SetSession | 配置PPPoE Client参数 |
| 2 | Enable | 使能PPPoE Client |
| 3 | Disable | 去使能PPPoE Client |
| 4 | Abort | 断开PPPoE连接(不发送断开连接报文) |
| 5 | RetrieveRouterStats | 获取PPPoE统计信息 |
| 6 | Close | 断开PPPoE用户连接 |
| 7 | RetryFailedPeer | 重试失败的PPPoE对等体 |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置PPPoE Client参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Count | int | ✅ | 模拟的主机数量 | - |
| LocalMac | str | ✅ | 本地MAC地址,当模拟主机数大于1时递增 | - |
| LocalMacModifier | str | ⚪ | MAC地址变化步长 | - |
| PoolName | str | ✅ | 地址池名称,用于创建流量的目的地址和源地址,仪表应完成相应的地址变化和封装 | - |
| AuthenticationRole | str | ⚪ | 认证类型: chapresponder/papsender/papsenderorchapresponder | - |
| Username | str | ⚪ | 用户名 | - |
| Password | str | ⚪ | 密码 | - |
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
| usernamemode | str | ⚪ | 用户名模式: fixed/incre | fixed |
| usernamecount | int | ⚪ | 用户名数量 | 1 |
| usernamestep | int | ⚪ | 用户名步长 | 1 |
| passwordmode | str | ⚪ | 密码模式: fixed/incre | fixed |
| passwordcount | int | ⚪ | 密码数量 | 1 |
| passwordstep | int | ⚪ | 密码步长 | 1 |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
pppoeClient1.SetSession(
    Count=100,
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    AuthenticationRole="chapresponder",
    Username="test",
    Password="h3c_123456",
    PPPoERetransmitTimer=3,
    PPPoEMaxRetransmitCount=10,
    ConnectRate=10,
    DisconnectRate=10
)

# 带VLAN配置(双层VLAN)
pppoeClient1.SetSession(
    Count=100,
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    VlanType1="0x8100",
    VlanId1=66,
    VlanIdModifier1=0,
    VlanType2="0x8100",
    VlanId2=100,
    VlanIdModifier2=0,
    AuthenticationRole="chapresponder",
    Username="test",
    Password="h3c_123456",
    PPPoERetransmitTimer=3,
    PPPoEMaxRetransmitCount=10,
    ConnectRate=10,
    DisconnectRate=10
)

# 用户名密码递增模式
pppoeClient1.SetSession(
    Count=100,
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    usernamemode="incre",
    usernamecount=100,
    usernamestep=1,
    passwordmode="incre",
    passwordcount=100,
    passwordstep=1
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 2. Enable

**方法功能**: 使能PPPoE Client(启动device请用StartRouter)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.Enable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 3. Disable

**方法功能**: 去使能PPPoE Client

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.Disable()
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
pppoeClient1.Abort()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 5. RetrieveRouterStats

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
| SessionMaxEstTime | str | ⚪ | 会话最大建立时间 | - |
| SessionMinEstTime | str | ⚪ | 会话最小建立时间 | - |
| SessionAveEstTime | str | ⚪ | 会话平均建立时间 | - |
| LcpConfigRxRequest | str | ⚪ | LCP配置接收请求个数 | - |
| LcpConfigRxAck | str | ⚪ | LCP配置接收回复个数 | - |
| LcpConfigRxNak | str | ⚪ | LCP配置接收未回复个数 | - |
| LcpConfigRxReject | str | ⚪ | LCP配置接收拒绝个数 | - |
| LcpTerminateRxRequest | str | ⚪ | LCP终止接收请求个数 | - |
| LcpTerminateRxAck | str | ⚪ | LCP终止接收回复个数 | - |
| LcpEchoRequest | str | ⚪ | LCP Echo请求个数 | - |
| LcpEchoReply | str | ⚪ | LCP Echo回复个数 | - |
| LcpConfigTxRequest | str | ⚪ | LCP配置发送请求个数 | - |
| LcpConfigTxAck | str | ⚪ | LCP配置发送回复个数 | - |
| LcpConfigTxNak | str | ⚪ | LCP配置发送未回复个数 | - |
| LcpConfigTxReject | str | ⚪ | LCP配置发送拒绝个数 | - |
| LcpTerminateTxRequest | str | ⚪ | LCP终止发送请求个数 | - |
| LcpTerminateTxAck | str | ⚪ | LCP终止发送回复个数 | - |
| LcpEchoRxReply | str | ⚪ | LCP Echo回复接收个数 | - |
| LcpEchoRxRequest | str | ⚪ | LCP Echo请求接收个数 | - |
| LcpEchoTxReply | str | ⚪ | LCP Echo回复发送个数 | - |
| LcpEchoTxRequest | str | ⚪ | LCP Echo请求发送个数 | - |
| SessionRate | str | ⚪ | 会话速率 | - |
| SessionRateAve | str | ⚪ | 会话平均速率 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
# 获取会话统计
stats = pppoeClient1.RetrieveRouterStats(
    SessionRateAve="SessionRateAve",
    SessionEstablishedCount="SessionEstablishedCount"
)

# 获取PPPoE Discovery阶段统计
stats = pppoeClient1.RetrieveRouterStats(
    PadoRxCount="PadoRxCount",
    padsRxCount="padsRxCount",
    PadiTxCount="PadiTxCount",
    PadrTxCount="PadrTxCount"
)

# 获取LCP统计
stats = pppoeClient1.RetrieveRouterStats(
    LcpConfigRxRequest="LcpConfigRxRequest",
    LcpConfigTxAck="LcpConfigTxAck",
    LcpEchoRequest="LcpEchoRequest"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 6. Close

**方法功能**: 断开PPPoE用户连接

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.Close()
```

**作者**: zhouyuanhui 24755
**日期**: 2023-01-03

---

### 7. RetryFailedPeer

**方法功能**: 重试失败的PPPoE对等体

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
pppoeClient1.RetryFailedPeer()
```

**作者**: wanglin ys43730
**日期**: 2024-04-12

---

## 使用说明

### PPPoE协议概述

PPPoE(Point-to-Point Protocol over Ethernet)是以太网上的点对点协议,广泛用于DSL宽带接入。

#### PPPoE两个阶段

1. **Discovery阶段(发现阶段)**
   - PADI (PPPoE Active Discovery Initiation): 客户端广播寻找PPPoE服务器
   - PADO (PPPoE Active Discovery Offer): 服务器响应提供AC名称
   - PADR (PPPoE Active Discovery Request): 客户端单播请求会话
   - PADS (PPPoE Active Discovery Session-confirmation): 服务器确认建立会话

2. **Session阶段(会话阶段)**
   - LCP (Link Control Protocol): 链路控制协议,建立和配置链路
   - Authentication: 认证阶段(PAP/CHAP)
   - NCP (Network Control Protocol): 网络控制协议,配置网络层(IPCP)

### 基本使用流程

1. **创建PPPoE Client**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用SetSession配置PPPoE参数
3. **使能Client**: 使用Enable()使能PPPoE Client
4. **启动设备**: 使用StartRouter()启动设备
5. **获取统计**: 使用RetrieveRouterStats获取统计信息
6. **断开连接**: 使用Close()正常断开或Abort()强制断开

### 典型应用场景

```python
# 1. 创建PPPoE Client
pppoeClient1 = port.CreateRouter("pppoeClient1", "pppoe")

# 2. 配置参数
pppoeClient1.SetSession(
    Count=100,
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    AuthenticationRole="chapresponder",
    Username="test",
    Password="h3c_123456",
    PPPoERetransmitTimer=3,
    PPPoEMaxRetransmitCount=10,
    ConnectRate=10,
    DisconnectRate=10
)

# 3. 使能PPPoE Client
pppoeClient1.Enable()

# 4. 启动设备
pppoeClient1.StartRouter()

# 5. 等待连接建立
time.sleep(10)

# 6. 获取统计信息
stats = pppoeClient1.RetrieveRouterStats(
    SessionEstablishedCount="SessionEstablishedCount",
    SessionRateAve="SessionRateAve"
)
print(f"会话建立数: {stats['SessionEstablishedCount']}")
print(f"会话平均速率: {stats['SessionRateAve']}")

# 7. 断开连接
pppoeClient1.Close()
```

### 认证配置

PPPoE支持三种认证模式:

```python
# CHAP认证(推荐)
pppoeClient1.SetSession(
    AuthenticationRole="chapresponder",
    Username="test",
    Password="h3c_123456"
)

# PAP认证
pppoeClient1.SetSession(
    AuthenticationRole="papsender",
    Username="test",
    Password="h3c_123456"
)

# PAP或CHAP
pppoeClient1.SetSession(
    AuthenticationRole="papsenderorchapresponder",
    Username="test",
    Password="h3c_123456"
)
```

### VLAN支持

PPPoE支持单层和双层VLAN标签:

```python
# 无VLAN
pppoeClient1.SetSession(
    Count=10,
    PoolName="Client",
    LocalMac="00:11:94:00:00:01"
)

# 单层VLAN
pppoeClient1.SetSession(
    Count=10,
    PoolName="Client",
    LocalMac="00:11:94:00:00:01",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1
)

# 双层VLAN(QinQ)
pppoeClient1.SetSession(
    Count=10,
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

### 用户名密码模式

支持固定模式和递增模式:

```python
# 固定模式(默认)
pppoeClient1.SetSession(
    Count=100,
    PoolName="Client",
    usernamemode="fixed",
    usernamecount=1,
    Username="test",
    passwordmode="fixed",
    passwordcount=1,
    Password="h3c_123456"
)

# 递增模式
pppoeClient1.SetSession(
    Count=100,
    PoolName="Client",
    usernamemode="incre",
    usernamecount=100,
    usernamestep=1,
    Username="user001",
    passwordmode="incre",
    passwordcount=100,
    passwordstep=1,
    Password="pass001"
)
# 结果:
# User1: user001 / pass001
# User2: user002 / pass002
# ...
# User100: user100 / pass100
```

### 连接速率控制

控制PPPoE客户端的连接和断开速率:

```python
pppoeClient1.SetSession(
    Count=1000,
    ConnectRate=100,  # 每秒建立100个连接
    DisconnectRate=50  # 每秒断开50个连接
)
```

### 重传参数配置

配置PPPoE Discovery阶段的重传参数:

```python
pppoeClient1.SetSession(
    PPPoERetransmitTimer=3,  # 重传间隔3秒
    PPPoEMaxRetransmitCount=10  # 最多重传10次
)
```

### MAC地址生成

多个PPPoE Client时,MAC地址自动递增:

```python
pppoeClient1.SetSession(
    Count=10,
    LocalMac="00:11:94:00:00:01",
    LocalMacModifier="00:00:00:00:00:01"
)
# Client 1: 00:11:94:00:00:01
# Client 2: 00:11:94:00:00:02
# Client 3: 00:11:94:00:00:03
# ...
# Client 10: 00:11:94:00:00:0a
```

---

## 注意事项

1. **PoolName**: 必选参数,用于流量地址池,影响流量创建时的源地址和目的地址
2. **AuthenticationRole**: 必须明确指定认证类型
   - chapresponder: CHAP认证(推荐,更安全)
   - papsender: PAP认证(明文传输)
   - papsenderorchapresponder: PAP或CHAP
3. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
4. **PPPoE重传**: PPPoERetransmitTimer和PPPoEMaxRetransmitCount控制Discovery阶段重传
5. **用户名密码模式**: usernamemode和passwordmode支持fixed和incre模式
6. **连接速率**: ConnectRate和DisconnectRate控制连接建立和断开的速率
7. **LocalMacModifier**: MAC地址从最后一位开始递增
8. **ApplyFlag**: Enable和Disable支持ApplyFlag参数
9. **启动设备**: Enable后需要使用StartRouter启动设备
10. **断开连接**: Close正常断开(发送PADT),Abort强制断开(不发送PADT)

---

## PPPoE报文类型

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
| IPCP | IP Control Protocol | 0x8021 | IP控制协议 |

---

## 认证方式对比

| 特性 | PAP | CHAP |
|-----|-----|------|
| 安全性 | 低(明文传输) | 高(密文传输) |
| 认证方式 | 两次握手(用户名/密码) | 三次握手(挑战/响应) |
| 重传机制 | 客户端重传 | 服务器重传挑战 |
| 适用场景 | 测试环境 | 生产环境(推荐) |

---

## 常见问题排查

1. **无法建立PPPoE连接**:
   - 检查PPPoE服务器是否在线
   - 确认VLAN配置正确
   - 验证用户名和密码
   - 检查PPPoERetransmitTimer和PPPoEMaxRetransmitCount设置

2. **认证失败**:
   - 确认AuthenticationRole与服务器配置匹配
   - 验证用户名和密码正确
   - 检查服务器是否支持该认证方式

3. **连接建立速率慢**:
   - 调整PPPoERetransmitTimer(减小)
   - 调整PPPoEMaxRetransmitCount(减小)
   - 增加ConnectRate值

4. **MAC地址冲突**:
   - 确保LocalMac唯一
   - 检查LocalMacModifier设置
   - 验证Count数量合理

5. **统计信息异常**:
   - 检查SessionEstablishedCount与SessionAttempedCount
   - 验证SessionFailedCount
   - 检查LCP阶段的统计信息

---

## PPPoE状态机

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
   |        [NCP/IPCP]          |
   |--- IPCP Config Request --->|
   |<-- IPCP Config Ack --------|
   |                            |
   |      [Session Established] |
   |                            |
   |--- PADT ------------------>| (或Close)
   |                            |
```

---

**文档版本**: 1.0
**最后更新**: 2024-04-12
**维护人员**: jiangxue(19310), zhouyuanhui(24755), wanglin(ys43730)
