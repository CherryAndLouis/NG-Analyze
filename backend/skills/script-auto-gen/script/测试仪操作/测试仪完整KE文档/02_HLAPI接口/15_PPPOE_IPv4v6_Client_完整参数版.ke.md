---
tags: [test-automation, testmaster, hlapi, pppoe-ipv4v6]
keywords: [PPPOE IPv4v6, pppoe_ipv4v6_client, dual-stack, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.pppoe_ipv4v6_client.pppoe_ipv4v6_client
category: HLAPI接口
source: 测试仪源文档
---

# PPPOE_IPv4v6_Client (pppoe_ipv4v6_client) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.pppoe_ipv4v6_client.pppoe_ipv4v6_client`
**基类**: `STMAutoNode`
**描述**: PPPoE IPv4/IPv6双栈客户端类,用于模拟PPPoE双栈用户行为,支持IPv4和IPv6栈同时上线,也支持单独控制IPv4或IPv6栈上下线

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | Config | 配置PPPoE IPv4v6 Client参数 |
| 2 | ConnectPpp | PPP用户拨号上线(IPv4和IPv6同时) |
| 3 | ConnectPppIpv4 | PPP用户IPv4栈单独上线 |
| 4 | ConnectPppIpv6 | PPP用户IPv6栈单独上线 |
| 5 | DisconnectPppIpv4 | PPP用户IPv4栈单独下线 |
| 6 | DisconnectPppIpv6 | PPP用户IPv6栈单独下线 |
| 7 | DisconnectPpp | PPP用户下线(IPv4和IPv6同时) |
| 8 | AbortPpp | PPP用户中断连接 |
| 9 | RetryPpp | PPP用户重试上线 |
| 10 | GetPppStats | 获取PPP拨号统计信息 |

---

## 方法详细说明

### 1. Config

**方法功能**: 配置PPPoE IPv4v6 Client参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| deviceCount | int | ✅ | Client Block中包含的Client数量 | - |
| macStart | str | ✅ | MAC地址起始值 | - |
| vlan1IdStart | int | ⚪ | 一层VLAN ID起始值(vlanLayerCnt=1或2时) | - |
| vlan1IdStep | int | ⚪ | 一层VLAN ID递增步长 | - |
| vlan2IdStart | int | ⚪ | 二层VLAN ID起始值(vlanLayerCnt=2时) | - |
| vlan2IdStep | int | ⚪ | 二层VLAN ID递增步长 | - |
| pppAuthMode | str | ⚪ | PPP认证模式: NONE/AUTO/CHAP_MD5/PAP | - |
| pppAuthUser | str | ⚪ | PPP认证用户名 | - |
| pppAuthPass | str | ⚪ | PPP认证密码 | - |
| pppConnectRate | int | ⚪ | PPP上线拨号速率(用户数/秒) | - |
| pppDisconnectRate | int | ⚪ | PPP下线速率(用户数/秒) | - |
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
PPPoE_IPv4v6_Client1.Config(
    deviceCount=100,
    macStart="00:11:94:00:00:01",
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=10,
    pppDisconnectRate=10
)

# 带VLAN配置(双层VLAN)
PPPoE_IPv4v6_Client1.Config(
    deviceCount=100,
    macStart="00:11:94:00:00:01",
    vlan1IdStart=66,
    vlan1IdStep=0,
    vlan2IdStart=100,
    vlan2IdStep=0,
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=10,
    pppDisconnectRate=10
)

# PAP认证
PPPoE_IPv4v6_Client1.Config(
    deviceCount=50,
    macStart="00:11:94:00:00:01",
    pppAuthMode="PAP",
    pppAuthUser="user",
    pppAuthPass="pass123",
    pppConnectRate=5,
    pppDisconnectRate=5
)

# 无认证
PPPoE_IPv4v6_Client1.Config(
    deviceCount=10,
    macStart="00:11:94:00:00:01",
    pppAuthMode="NONE",
    pppConnectRate=1,
    pppDisconnectRate=1
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 2. ConnectPpp

**方法功能**: PPP用户拨号上线(IPv4和IPv6栈同时上线)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# IPv4和IPv6同时上线
PPPoE_IPv4v6_Client1.ConnectPpp()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 3. ConnectPppIpv4

**方法功能**: PPP用户IPv4栈单独上线(TEM-2642: PPPOE双栈用户IPv4栈和IPv6栈单独上下线)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 只上线IPv4栈
PPPoE_IPv4v6_Client1.ConnectPppIpv4()
```

**作者**: xuekunwei
**日期**: 2024-10-16

---

### 4. ConnectPppIpv6

**方法功能**: PPP用户IPv6栈单独上线(TEM-2642: PPPOE双栈用户IPv4栈和IPv6栈单独上下线)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 只上线IPv6栈
PPPoE_IPv4v6_Client1.ConnectPppIpv6()
```

**作者**: xuekunwei
**日期**: 2024-10-16

---

### 5. DisconnectPppIpv4

**方法功能**: PPP用户IPv4栈单独下线(TEM-2642: PPPOE双栈用户IPv4栈和IPv6栈单独上下线)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 只下线IPv4栈
PPPoE_IPv4v6_Client1.DisconnectPppIpv4()
```

**作者**: xuekunwei
**日期**: 2024-10-16

---

### 6. DisconnectPppIpv6

**方法功能**: PPP用户IPv6栈单独下线(TEM-2642: PPPOE双栈用户IPv4栈和IPv6栈单独上下线)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 只下线IPv6栈
PPPoE_IPv4v6_Client1.DisconnectPppIpv6()
```

**作者**: xuekunwei
**日期**: 2024-10-16

---

### 7. DisconnectPpp

**方法功能**: PPP用户下线(IPv4和IPv6栈同时下线)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# IPv4和IPv6同时下线
PPPoE_IPv4v6_Client1.DisconnectPpp()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 8. AbortPpp

**方法功能**: PPP用户中断连接(不发送下线报文)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 强制中断PPP连接
PPPoE_IPv4v6_Client1.AbortPpp()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 9. RetryPpp

**方法功能**: PPP用户重试上线(对失败的连接进行重试)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 重试失败的PPP连接
PPPoE_IPv4v6_Client1.RetryPpp()
```

**作者**: jiangxue 19310
**日期**: 2022-07-19

---

### 10. GetPppStats

**方法功能**: 获取PPP拨号统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| sessionsup | str | ⚪ | 成功建立session的个数 | - |
| attemptedcount | str | ⚪ | 尝试建立连接次数 | - |
| failedconnectcount | str | ⚪ | 建立连接失败次数 | - |
| retrycount | str | ⚪ | 重试建立连接次数 | - |
| succsetuprate | str | ⚪ | 建连速率 | - |
| connectedsuccesscount | str | ⚪ | 连接成功个数 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
# 获取基本统计
stats = PPPoE_IPv4v6_Client1.GetPppStats(
    sessionsup="sessionsup",
    succsetuprate="SuccSetupRate"
)
print(f"成功建立session数: {stats['sessionsup']}")
print(f"建连速率: {stats['SuccSetupRate']}")

# 获取详细统计
stats = PPPoE_IPv4v6_Client1.GetPppStats(
    sessionsup="sessionsup",
    attemptedcount="attemptedcount",
    failedconnectcount="failedconnectcount",
    retrycount="retrycount",
    succsetuprate="SuccSetupRate",
    connectedsuccesscount="connectedsuccesscount"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-20

---

## 使用说明

### PPPoE双栈概述

PPPoE双栈(IPv4/IPv6)客户端是指通过一个PPPoE连接同时获取IPv4和IPv6地址的客户端。

#### 双栈模式优势

1. **统一认证**: IPv4和IPv6共享同一个PPP会话和认证
2. **简化管理**: 只需维护一个PPPoE连接
3. **灵活控制**: 支持IPv4和IPv6栈独立上下线
4. **高效测试**: 可同时测试IPv4和IPv6业务

### 基本使用流程

1. **创建PPPoE IPv4v6 Client**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用Config配置PPPoE参数
3. **拨号上线**: 使用ConnectPpp上线双栈,或单独上线IPv4/IPv6
4. **获取统计**: 使用GetPppStats获取统计信息
5. **下线**: 使用DisconnectPpp下线双栈,或单独下线IPv4/IPv6

### 典型应用场景

```python
# 场景1: 双栈同时上下线
# 1. 创建PPPoE IPv4v6 Client
pppoe_dual = port.CreateRouter("pppoe_dual", "pppoe_ipv4v6_client")

# 2. 配置参数
pppoe_dual.Config(
    deviceCount=100,
    macStart="00:11:94:00:00:01",
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=10,
    pppDisconnectRate=10
)

# 3. 双栈同时上线
pppoe_dual.ConnectPpp()

# 4. 等待连接建立
time.sleep(15)

# 5. 获取统计
stats = pppoe_dual.GetPppStats(
    sessionsup="sessionsup",
    succsetuprate="SuccSetupRate"
)
print(f"成功建立session: {stats['sessionsup']}")

# 6. 双栈同时下线
pppoe_dual.DisconnectPpp()

# 场景2: IPv4和IPv6栈独立控制
# 1. 配置
pppoe_dual.Config(
    deviceCount=100,
    macStart="00:11:94:00:00:01",
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=10
)

# 2. 先上线IPv4
pppoe_dual.ConnectPppIpv4()
time.sleep(10)

# 3. 再上线IPv6
pppoe_dual.ConnectPppIpv6()
time.sleep(10)

# 4. 只下线IPv4,保留IPv6
pppoe_dual.DisconnectPppIpv4()

# 5. 最后下线IPv6
pppoe_dual.DisconnectPppIpv6()

# 场景3: 测试PPP重试机制
# 1. 配置
pppoe_dual.Config(
    deviceCount=100,
    macStart="00:11:94:00:00:01",
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="wrong_password",  # 错误密码
    pppConnectRate=10
)

# 2. 尝试上线(会失败)
pppoe_dual.ConnectPpp()
time.sleep(10)

# 3. 获取失败统计
stats = pppoe_dual.GetPppStats(
    failedconnectcount="failedconnectcount",
    attemptedcount="attemptedcount"
)
print(f"失败次数: {stats['failedconnectcount']}")

# 4. 修正密码后重试
# (需要重新配置正确的密码)
# pppoe_dual.Config(pppAuthPass="correct_password")
pppoe_dual.RetryPpp()
time.sleep(10)

# 5. 验证重试成功
stats = pppoe_dual.GetPppStats(
    sessionsup="sessionsup",
    retrycount="retrycount"
)
print(f"成功建立session: {stats['sessionsup']}")
print(f"重试次数: {stats['retrycount']}")
```

### 认证模式配置

支持四种PPP认证模式:

```python
# CHAP_MD5认证(推荐)
pppoe_dual.Config(
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456"
)

# PAP认证
pppoe_dual.Config(
    pppAuthMode="PAP",
    pppAuthUser="test",
    pppAuthPass="h3c_123456"
)

# 自动模式(协商)
pppoe_dual.Config(
    pppAuthMode="AUTO",
    pppAuthUser="test",
    pppAuthPass="h3c_123456"
)

# 无认证
pppoe_dual.Config(
    pppAuthMode="NONE"
)
```

### VLAN支持

PPPoE双栈支持单层和双层VLAN:

```python
# 无VLAN
pppoe_dual.Config(
    deviceCount=10,
    macStart="00:11:94:00:00:01"
)

# 单层VLAN
pppoe_dual.Config(
    deviceCount=10,
    macStart="00:11:94:00:00:01",
    vlan1IdStart=100,
    vlan1IdStep=1
)

# 双层VLAN(QinQ)
pppoe_dual.Config(
    deviceCount=10,
    macStart="00:11:94:00:00:01",
    vlan1IdStart=100,  # 外层VLAN
    vlan1IdStep=0,
    vlan2IdStart=200,  # 内层VLAN
    vlan2IdStep=0
)
```

### 连接速率控制

控制PPPoE双栈客户端的连接和断开速率:

```python
pppoe_dual.Config(
    deviceCount=1000,
    pppConnectRate=100,  # 每秒上线100个用户
    pppDisconnectRate=50  # 每秒下线50个用户
)

# 上线1000个用户需要: 1000/100 = 10秒
# 下线1000个用户需要: 1000/50 = 20秒
```

### MAC地址生成

多个PPPoE双栈Client时,MAC地址自动递增:

```python
pppoe_dual.Config(
    deviceCount=10,
    macStart="00:11:94:00:00:01"
)
# Client 1: 00:11:94:00:00:01
# Client 2: 00:11:94:00:00:02
# Client 3: 00:11:94:00:00:03
# ...
# Client 10: 00:11:94:00:00:0a
```

### IPv4/IPv6栈独立控制示例

```python
# 测试IPv4业务时只上线IPv4栈
pppoe_dual.ConnectPppIpv4()
# 运行IPv4流量测试
# ...
# 测试完成后下线IPv4
pppoe_dual.DisconnectPppIpv4()

# 测试IPv6业务时只上线IPv6栈
pppoe_dual.ConnectPppIpv6()
# 运行IPv6流量测试
# ...
# 测试完成后下线IPv6
pppoe_dual.DisconnectPppIpv6()
```

---

## 注意事项

1. **双栈特性**: IPv4和IPv6共享同一个PPPoE连接,但可以独立控制上下线
2. **认证模式**: pppAuthMode必须明确指定(NONE/AUTO/CHAP_MD5/PAP)
3. **VLAN配置**: vlan1IdStart/vlan2IdStart必须与实际VLAN配置匹配
4. **连接速率**: pppConnectRate和pppDisconnectRate控制上下线速率
5. **独立上下线**: ConnectPppIpv4/ConnectPppIpv6/DisconnectPppIpv4/DisconnectPppIpv6方法支持IPv4/IPv6栈独立控制
6. **ApplyFlag**: ConnectPpp和DisconnectPpp支持ApplyFlag参数
7. **AbortPpp**: 强制中断连接,不发送下线报文
8. **RetryPpp**: 用于重试失败的连接
9. **统计信息**: GetPppStats获取的统计信息包括IPv4和IPv6栈的综合数据
10. **MAC地址**: macStart必须使用标准MAC地址格式(00:11:22:33:44:55)

---

## PPPoE双栈与单栈对比

| 特性 | PPPoE (IPv4) | PPPoEv6 (IPv6) | PPPoE IPv4v6 (双栈) |
|-----|-------------|---------------|-------------------|
| 协议栈 | 仅IPv4 | 仅IPv6 | IPv4+IPv6 |
| PPP会话 | 1个 | 1个 | 1个(共享) |
| 认证 | PPP认证 | PPP认证 | PPP认证(统一) |
| 地址分配 | IPCP | IPv6CP | IPCP+IPv6CP |
| 独立控制 | 不支持 | 不支持 | 支持 |
| 测试场景 | IPv4业务 | IPv6业务 | 双栈业务 |

---

## PPPoE双栈会话建立流程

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
   |--- CHAP Response --------->|
   |<-- CHAP Success -----------|
   |                            |
   |        [NCP - IPCP]        |
   |--- IPCP Config Request --->| (IPv4)
   |<-- IPCP Config Ack --------|
   |                            |
   |        [NCP - IPv6CP]      |
   |--- IPv6CP Config Request ->| (IPv6)
   |<-- IPv6CP Config Ack ------|
   |                            |
   |   [Dual-Stack Established] |
   |   (IPv4 + IPv6)            |
```

---

## 常见问题排查

1. **双栈连接失败**:
   - 检查服务器是否支持双栈
   - 确认pppAuthMode与服务器配置匹配
   - 验证用户名和密码
   - 检查VLAN配置

2. **只有IPv4或IPv6上线**:
   - 检查服务器是否配置了IPv4或IPv6地址池
   - 验证IPCP/IPv6CP协商是否成功
   - 查看GetPppStats统计信息

3. **独立上下线失败**:
   - 确认使用正确的方法(ConnectPppIpv4/ConnectPppIpv6)
   - 检查对应的栈是否已经上线
   - 验证网络连接状态

4. **连接速率异常**:
   - 调整pppConnectRate/pppDisconnectRate
   - 检查服务器性能
   - 验证网络带宽

5. **统计信息不准确**:
   - 确认统计参数名称正确
   - 检查sessionsup与attemptedcount
   - 验证failedconnectcount

---

## 双栈业务测试场景

### 场景1: 双栈用户上线测试

```python
# 1. 配置100个双栈用户
pppoe_dual.Config(
    deviceCount=100,
    macStart="00:11:94:00:00:01",
    pppAuthMode="CHAP_MD5",
    pppAuthUser="test",
    pppAuthPass="h3c_123456",
    pppConnectRate=10
)

# 2. 双栈同时上线
pppoe_dual.ConnectPpp()

# 3. 等待连接建立(10秒: 100用户/10速率)
time.sleep(15)

# 4. 验证连接成功
stats = pppoe_dual.GetPppStats(
    sessionsup="sessionsup",
    attemptedcount="attemptedcount",
    failedconnectcount="failedconnectcount"
)

assert int(stats['sessionsup']) == 100, "所有双栈用户应成功上线"
print(f"✅ 双栈用户上线成功: {stats['sessionsup']}/100")
```

### 场景2: IPv4/IPv6独立上下线测试

```python
# 1. 先上线IPv4
pppoe_dual.ConnectPppIpv4()
time.sleep(10)

# 2. 验证IPv4上线(检查IPv4路由)
# ...

# 3. 再上线IPv6
pppoe_dual.ConnectPppIpv6()
time.sleep(10)

# 4. 验证IPv6上线(检查IPv6路由)
# ...

# 5. 下线IPv4,保持IPv6
pppoe_dual.DisconnectPppIpv4()
time.sleep(5)

# 6. 验证IPv4下线,IPv6保持
# ...

# 7. 最后下线IPv6
pppoe_dual.DisconnectPppIpv6()
```

### 场景3: 双栈用户稳定性测试

```python
# 1. 上线1000个双栈用户
pppoe_dual.Config(
    deviceCount=1000,
    pppConnectRate=100,
    pppDisconnectRate=100
)
pppoe_dual.ConnectPpp()
time.sleep(15)

# 2. 持续运行流量测试
# ...

# 3. 定期检查统计
for i in range(10):
    stats = pppoe_dual.GetPppStats(
        sessionsup="sessionsup",
        failedconnectcount="failedconnectcount"
    )
    print(f"检查 {i+1}: 成功={stats['sessionsup']}, 失败={stats['failedconnectcount']}")
    time.sleep(60)

# 4. 下线所有用户
pppoe_dual.DisconnectPpp()
time.sleep(15)
```

---

**文档版本**: 1.0
**最后更新**: 2024-10-16
**维护人员**: jiangxue(19310), xuekunwei
