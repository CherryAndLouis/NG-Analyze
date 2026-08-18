---
tags: [test-automation, testmaster, hlapi, portal]
keywords: [Portal, portalclient, Portal认证, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.portal
category: HLAPI接口
source: 测试仪源文档
---

# Portal (portalclient) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.portal.portalclient`
**基类**: `STMAutoNode`
**描述**: Portal认证客户端类,用于模拟Portal认证客户端,支持IPv4和IPv6双栈,包括Portal认证、上线、下线、统计等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | clear_class_resource | 清理类变量 |
| 2 | SetSession | 配置Portal Client的属性 |
| 3 | StartIPv4 | 启动IPv4 Portal Client |
| 4 | StopIPv4 | 停止PortalV4 Client |
| 5 | StartIPv6 | 启动IPv6 Portal Client |
| 6 | StopIPv6 | 停止PortalV6 Client |
| 7 | Enable | 使能Portal Client |
| 8 | Disable | 去使能Portal Client |
| 9 | Start | 启动Portal |
| 10 | Stop | 停止Portal |
| 11 | RetrieveRouterStats | 获取Portal统计信息 |

---

## 方法详细说明

### 1. clear_class_resource

**方法功能**: 清理类变量

**入口参数**: 无

**出口参数**: 无

**Python示例**:
```python
PortalClient.clear_class_resource()
```

---

### 2. SetSession

**方法功能**: 配置Portal Client的属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| UserName | str | ✅ | 认证用户名,长度不超过255 | - |
| Password | str | ✅ | 认证密码,长度不超过255 | - |
| ServerType | str | ⚪ | 服务类型 | IMC |
| Count | int | ⚪ | 数量 | - |
| ConnectRate | int | ⚪ | 上线速率 | - |
| AuthType | str | ⚪ | 认证类型 | direct |
| userip | bool | ⚪ | userip被选中 | - |
| usermac | bool | ⚪ | usermac被选中 | - |
| devType | bool | ⚪ | devType被选中 | - |
| nasip | bool | ⚪ | nasip被选中 | - |
| nasid | bool | ⚪ | nasid被选中 | - |
| naspportid | bool | ⚪ | naspportid被选中 | - |
| ssid | bool | ⚪ | ssid被选中 | - |
| LocalMac | str | ⚪ | MAC地址 | - |
| LocalMacModifier | str | ⚪ | MAC地址递增步长 | 00:00:00:00:00:01 |
| VlanId1 | int | ⚪ | VLAN1的值 | - |
| VlanType1 | str | ⚪ | VLAN1的类型 | - |
| VlanIdModifier1 | int | ⚪ | VLAN1的递变步长 | - |
| VlanType2 | str | ⚪ | VLAN2的类型 | - |
| VlanId2 | int | ⚪ | VLAN2的值 | - |
| VlanIdModifier2 | int | ⚪ | VLAN2的递变步长 | - |
| Ipv4Addr | str | ⚪ | IPv4地址 | - |
| ipv4addrgateway | str | ⚪ | IPv4网关 | - |
| Ipv4PrefixLen | int | ⚪ | IPv4地址掩码长度 | - |
| Ipv6Addr | str | ⚪ | IPv6地址 | - |
| ipv6addrgateway | str | ⚪ | IPv6网关 | - |
| Ipv6PrefixLen | int | ⚪ | IPv6地址掩码长度 | - |
| LinklocalAddress | str | ⚪ | linklocal地址 | - |
| MessageTimeout | int | ⚪ | 信息超时时间 | - |
| EnableAutoRetry | bool | ⚪ | 使能自动重试 | - |

**ServerType枚举值**:
- IMC: IMC服务器类型
- SRUN: SRUN服务器类型

**AuthType枚举值**:
- direct: 直接认证

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本Portal配置
PortalClient.SetSession(
    Count=1,
    UserName="TestMaster",
    Password="TestMaster",
    ServerType="SRUN",
    ConnectRate=200,
    AuthType="direct",
    userip=True,
    usermac=True,
    devType=True,
    nasip=True,
    nasid=True
)

# 带VLAN配置
PortalClient.SetSession(
    Count=10,
    UserName="PortalUser",
    Password="PortalPass",
    LocalMac="00:00:00:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    VlanId1=100,
    VlanType1="0x8100",
    VlanIdModifier1=1
)

# 带IPv4配置
PortalClient.SetSession(
    Count=1,
    UserName="user1",
    Password="pass1",
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24
)

# 带IPv6配置
PortalClient.SetSession(
    Count=1,
    UserName="user1",
    Password="pass1",
    Ipv6Addr="2000::1",
    ipv6addrgateway="2000::254",
    Ipv6PrefixLen=64,
    LinklocalAddress="fe80::1"
)

# 双栈配置
PortalClient.SetSession(
    Count=1,
    UserName="dualstack_user",
    Password="dualstack_pass",
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24,
    Ipv6Addr="2000::1",
    ipv6addrgateway="2000::254",
    Ipv6PrefixLen=64
)
```


**作者**: jiangxue 19310
**日期**: 2023-06-15

---

### 3. StartIPv4

**方法功能**: 启动IPv4 Portal Client

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动IPv4 Portal客户端
portalclient1.StartIPv4()

# 启动但不立即下发配置
portalclient1.StartIPv4(ApplyFlag=False)
```


**作者**: jiangxue 19310
**日期**: 2023-06-15

---

### 4. StopIPv4

**方法功能**: 停止PortalV4 Client

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止IPv4 Portal客户端
portalclient1.StopIPv4()
```


**作者**: jiangxue 19310
**日期**: 2023-06-15

---

### 5. StartIPv6

**方法功能**: 启动IPv6 Portal Client

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动IPv6 Portal客户端
portalclient1.StartIPv6()

# 启动但不立即下发配置
portalclient1.StartIPv6(ApplyFlag=False)
```


**作者**: jiangxue 19310
**日期**: 2023-06-15

---

### 6. StopIPv6

**方法功能**: 停止PortalV6 Client

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止IPv6 Portal客户端
portalclient1.StopIPv6()
```


**作者**: jiangxue 19310
**日期**: 2023-06-15

---

### 7. Enable

**方法功能**: 使能Portal Client

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 使能Portal客户端
portalclient1.Enable()

# 使能但不立即下发配置
portalclient1.Enable(ApplyFlag=False)
```


**作者**: jiangxue 19310
**日期**: 2023-07-19

---

### 8. Disable

**方法功能**: 去使能Portal Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 去使能Portal客户端
portalclient1.Disable()

# 去使能但不立即下发配置
portalclient1.Disable(ApplyFlag=False)
```


**作者**: jiangxue 19310
**日期**: 2023-06-15

---

### 9. Start

**方法功能**: 启动Portal

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动Portal
portalclient1.Start()

# 启动但不立即下发配置
portalclient1.Start(ApplyFlag=False)
```


**作者**: jiangxue 19310
**日期**: 2023-06-19

---

### 10. Stop

**方法功能**: 停止Portal

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止Portal
portalclient1.Stop()
```


**作者**: jiangxue 19310
**日期**: 2023-06-19

---

### 11. RetrieveRouterStats

**方法功能**: 获取Portal统计信息

**入口参数**:

**IPv4统计参数**:

| 参数名 | 类型 | 必选 | 描述 |
|-------|------|------|------|
| ipv4loggingcount | str | ⚪ | IPv4上线数量 |
| ipv4loggingoutcount | str | ⚪ | IPv4下线数量 |
| ipv4loginfailedcount | str | ⚪ | IPv4上线失败数量 |
| ipv4loginsuccesscount | str | ⚪ | IPv4上线成功数量 |
| ipv4logoutfailedcount | str | ⚪ | IPv4下线失败数量 |
| ipv4logoutsuccesscount | str | ⚪ | IPv4下线成功数量 |
| ipv4state | str | ⚪ | IPv4状态 |
| ipv4totalcount | str | ⚪ | IPv4总数 |
| ipv4attemptrate | str | ⚪ | IPv4尝试速率 |
| ipv4loginrate | str | ⚪ | IPv4上线速率 |
| ipv4logoutrate | str | ⚪ | IPv4下线速率 |
| ipv4portalretrycount | str | ⚪ | IPv4重试次数 |

**IPv6统计参数**:

| 参数名 | 类型 | 必选 | 描述 |
|-------|------|------|------|
| ipv6loggingcount | str | ⚪ | IPv6上线数量 |
| ipv6loggingoutcount | str | ⚪ | IPv6下线数量 |
| ipv6loginfailedcount | str | ⚪ | IPv6上线失败数量 |
| ipv6loginsuccesscount | str | ⚪ | IPv6上线成功数量 |
| ipv6logoutfailedcount | str | ⚪ | IPv6下线失败数量 |
| ipv6logoutsuccesscount | str | ⚪ | IPv6下线成功数量 |
| ipv6state | str | ⚪ | IPv6状态 |
| ipv6totalcount | str | ⚪ | IPv6总数 |
| ipv6attemptrate | str | ⚪ | IPv6尝试速率 |
| ipv6loginrate | str | ⚪ | IPv6上线速率 |
| ipv6logoutrate | str | ⚪ | IPv6下线速率 |
| ipv6portalretrycount | str | ⚪ | IPv6重试次数 |

**其他参数**:

| 参数名 | 类型 | 必选 | 描述 |
|-------|------|------|------|
| faileddevicename | str | ⚪ | 失败device名称 |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
# 获取IPv4上线数量
ipv4_login_count = portalclient1.RetrieveRouterStats('ipv4loginsuccesscount')
print(f"IPv4登录成功数量: {ipv4_login_count}")

# 获取IPv4下线数量
ipv4_logout_count = portalclient1.RetrieveRouterStats('ipv4logoutsuccesscount')
print(f"IPv4登出成功数量: {ipv4_logout_count}")

# 获取IPv4失败统计
ipv4_login_failed = portalclient1.RetrieveRouterStats('ipv4loginfailedcount')
ipv4_logout_failed = portalclient1.RetrieveRouterStats('ipv4logoutfailedcount')
print(f"IPv4登录失败: {ipv4_login_failed}, 登出失败: {ipv4_logout_failed}")

# 获取IPv4状态
ipv4_state = portalclient1.RetrieveRouterStats('ipv4state')
print(f"IPv4状态: {ipv4_state}")

# 获取IPv4总数和速率
ipv4_total = portalclient1.RetrieveRouterStats('ipv4totalcount')
ipv4_login_rate = portalclient1.RetrieveRouterStats('ipv4loginrate')
ipv4_logout_rate = portalclient1.RetrieveRouterStats('ipv4logoutrate')
print(f"IPv4总数: {ipv4_total}, 上线速率: {ipv4_login_rate}, 下线速率: {ipv4_logout_rate}")

# 获取IPv6统计
ipv6_login_count = portalclient1.RetrieveRouterStats('ipv6loginsuccesscount')
ipv6_logout_count = portalclient1.RetrieveRouterStats('ipv6logoutsuccesscount')
ipv6_total = portalclient1.RetrieveRouterStats('ipv6totalcount')
print(f"IPv6登录成功: {ipv6_login_count}, 登出成功: {ipv6_logout_count}, 总数: {ipv6_total}")

# 获取重试次数
ipv4_retry = portalclient1.RetrieveRouterStats('ipv4portalretrycount')
ipv6_retry = portalclient1.RetrieveRouterStats('ipv6portalretrycount')
print(f"IPv4重试次数: {ipv4_retry}, IPv6重试次数: {ipv6_retry}")

# 获取失败设备名称
failed_device = portalclient1.RetrieveRouterStats('faileddevicename')
if failed_device:
    print(f"失败设备: {failed_device}")
```


**作者**: jiangxue 19310
**日期**: 2023-06-30

---

## 使用说明

### Portal协议概述

Portal认证是一种网络接入控制技术,常用于无线网络和有线网络的用户认证。Portal协议支持:

1. **认证方式**:
   - 直接认证(direct)
   - CHAP认证
   - PAP认证

2. **服务器类型**:
   - IMC (华为IMC服务器)
   - SRUN (华为SRUN服务器)

3. **协议版本**:
   - IPv4 Portal (基于IPv4)
   - IPv6 Portal (基于IPv6)

4. **认证属性**:
   - 用户名/密码认证
   - 用户IP地址(userip)
   - 用户MAC地址(usermac)
   - 设备类型(devType)
   - NAS IP(nasip)
   - NAS ID(nasid)
   - NAS端口ID(naspportid)
   - SSID(ssid)

### 基本使用流程

1. **创建Portal Client**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用SetSession配置Portal参数
3. **使能Client**: 使用Enable()使能Portal客户端
4. **启动认证**: 使用StartIPv4/StartIPv6启动认证
5. **获取统计**: 使用RetrieveRouterStats获取统计信息
6. **停止认证**: 使用StopIPv4/StopIPv6停止认证
7. **去使能**: 使用Disable()去使能

### 典型应用场景

#### 场景1: 基本IPv4 Portal认证

```python
# 1. 创建Portal Client
PortalClient = port1.CreateRouter("portalclient1", "testmaster.hlapi.portal.portalclient")

# 2. 配置Portal参数
PortalClient.SetSession(
    Count=1,
    UserName="portal_user",
    Password="portal_pass",
    ServerType="IMC",
    ConnectRate=100,
    AuthType="direct",
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24
)

# 3. 使能Portal客户端
PortalClient.Enable()

# 4. 启动IPv4 Portal认证
PortalClient.StartIPv4()

# 5. 等待认证完成
time.sleep(10)

# 6. 获取统计
login_success = PortalClient.RetrieveRouterStats('ipv4loginsuccesscount')
print(f"登录成功数量: {login_success}")

# 7. 停止Portal认证
PortalClient.StopIPv4()
```

#### 场景2: IPv6 Portal认证

```python
# 1. 配置IPv6 Portal
PortalClient.SetSession(
    Count=1,
    UserName="ipv6_user",
    Password="ipv6_pass",
    ServerType="IMC",
    ConnectRate=100,
    Ipv6Addr="2000::1",
    ipv6addrgateway="2000::254",
    Ipv6PrefixLen=64,
    LinklocalAddress="fe80::1"
)

# 2. 使能并启动
PortalClient.Enable()
PortalClient.StartIPv6()

# 3. 获取IPv6统计
ipv6_login_count = PortalClient.RetrieveRouterStats('ipv6loginsuccesscount')
print(f"IPv6登录成功: {ipv6_login_count}")

# 4. 停止认证
PortalClient.StopIPv6()
```

#### 场景3: 多用户Portal认证

```python
# 配置100个Portal用户
PortalClient.SetSession(
    Count=100,
    UserName="User",
    Password="Pass123",
    ConnectRate=50,
    LocalMac="00:00:00:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24
)

# 启动认证
PortalClient.Enable()
PortalClient.StartIPv4()

# 等待所有用户认证完成
time.sleep(60)

# 获取统计
total_users = PortalClient.RetrieveRouterStats('ipv4totalcount')
login_success = PortalClient.RetrieveRouterStats('ipv4loginsuccesscount')
login_failed = PortalClient.RetrieveRouterStats('ipv4loginfailedcount')

print(f"总用户数: {total_users}")
print(f"登录成功: {login_success}")
print(f"登录失败: {login_failed}")

# 计算成功率
success_rate = (login_success / total_users * 100) if total_users > 0 else 0
print(f"成功率: {success_rate:.2f}%")
```

#### 场景4: 带VLAN的Portal认证

```python
# 配置带VLAN的Portal用户
PortalClient.SetSession(
    Count=10,
    UserName="VlanUser",
    Password="VlanPass",
    LocalMac="00:00:00:00:00:01",
    LocalMacModifier="00:00:00:00:00:01",
    VlanId1=100,
    VlanType1="0x8100",
    VlanIdModifier1=1,
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24
)

# 启动认证
PortalClient.Enable()
PortalClient.StartIPv4()
```

#### 场景5: 双栈Portal认证(IPv4+IPv6)

```python
# 配置双栈Portal用户
PortalClient.SetSession(
    Count=1,
    UserName="DualStackUser",
    Password="DualPass",
    # IPv4配置
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24,
    # IPv6配置
    Ipv6Addr="2000::1",
    ipv6addrgateway="2000::254",
    Ipv6PrefixLen=64,
    LinklocalAddress="fe80::1"
)

# 使能
PortalClient.Enable()

# 启动IPv4认证
PortalClient.StartIPv4()

# 启动IPv6认证
PortalClient.StartIPv6()

# 获取双栈统计
ipv4_stats = PortalClient.RetrieveRouterStats(
    'ipv4loginsuccesscount',
    'ipv4totalcount'
)
ipv6_stats = PortalClient.RetrieveRouterStats(
    'ipv6loginsuccesscount',
    'ipv6totalcount'
)

print(f"IPv4统计: {ipv4_stats}")
print(f"IPv6统计: {ipv6_stats}")
```

#### 场景6: Portal认证性能测试

```python
# 配置大量Portal用户
PortalClient.SetSession(
    Count=1000,
    UserName="PerfUser",
    Password="PerfPass",
    ConnectRate=500,  # 高上线速率
    EnableAutoRetry=True,
    MessageTimeout=30
)

# 清除统计
PortalClient.clear_class_resource()

# 使能并启动
PortalClient.Enable()
PortalClient.StartIPv4()

# 等待认证完成
time.sleep(120)

# 获取性能统计
total = PortalClient.RetrieveRouterStats('ipv4totalcount')
success = PortalClient.RetrieveRouterStats('ipv4loginsuccesscount')
failed = PortalClient.RetrieveRouterStats('ipv4loginfailedcount')
attempt_rate = PortalClient.RetrieveRouterStats('ipv4attemptrate')
login_rate = PortalClient.RetrieveRouterStats('ipv4loginrate')

print(f"总用户数: {total}")
print(f"成功: {success}, 失败: {failed}")
print(f"尝试速率: {attempt_rate} users/sec")
print(f"登录速率: {login_rate} users/sec")

# 计算性能指标
success_rate = (success / total * 100) if total > 0 else 0
print(f"成功率: {success_rate:.2f}%")

# 停止认证
PortalClient.StopIPv4()
PortalClient.Disable()
```

#### 场景7: Portal认证失败测试

```python
# 配置错误的密码
PortalClient.SetSession(
    Count=1,
    UserName="TestUser",
    Password="WrongPassword",
    ConnectRate=10,
    EnableAutoRetry=True
)

# 启动认证
PortalClient.Enable()
PortalClient.StartIPv4()

# 等待重试
time.sleep(30)

# 获取失败统计
login_failed = PortalClient.RetrieveRouterStats('ipv4loginfailedcount')
retry_count = PortalClient.RetrieveRouterStats('ipv4portalretrycount')
failed_device = PortalClient.RetrieveRouterStats('faileddevicename')

print(f"登录失败次数: {login_failed}")
print(f"重试次数: {retry_count}")
print(f"失败设备: {failed_device}")

# 停止认证
PortalClient.StopIPv4()
```

#### 场景8: Portal上线/下线测试

```python
# 1. 上线测试
PortalClient.SetSession(
    Count=1,
    UserName="TestUser",
    Password="TestPass",
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24
)

PortalClient.Enable()
PortalClient.StartIPv4()

time.sleep(10)

# 检查上线状态
login_success = PortalClient.RetrieveRouterStats('ipv4loginsuccesscount')
print(f"上线成功: {login_success}")

# 2. 下线测试
PortalClient.StopIPv4()

time.sleep(5)

# 检查下线状态
logout_success = PortalClient.RetrieveRouterStats('ipv4logoutsuccesscount')
print(f"下线成功: {logout_success}")

# 3. 获取上线/下线数量
login_count = PortalClient.RetrieveRouterStats('ipv4loggingcount')
logout_count = PortalClient.RetrieveRouterStats('ipv4loggingoutcount')
print(f"上线次数: {login_count}, 下线次数: {logout_count}")
```

### 认证属性配置

#### ServerType配置

```python
# IMC服务器
PortalClient.SetSession(
    UserName="user",
    Password="pass",
    ServerType="IMC"
)

# SRUN服务器
PortalClient.SetSession(
    UserName="user",
    Password="pass",
    ServerType="SRUN"
)
```

#### 认证属性选择

```python
# 选择要包含在认证请求中的属性
PortalClient.SetSession(
    UserName="user",
    Password="pass",
    userip=True,      # 包含用户IP
    usermac=True,     # 包含用户MAC
    devType=True,     # 包含设备类型
    nasip=True,       # 包含NAS IP
    nasid=True,        # 包含NAS ID
    nasportid=True,   # 包含NAS端口ID
    ssid=True         # 包含SSID
)
```

#### VLAN配置

```python
# 单层VLAN
PortalClient.SetSession(
    UserName="user",
    Password="pass",
    LocalMac="00:00:00:00:00:01",
    VlanId1=100,
    VlanType1="0x8100"
)

# 双层VLAN(QinQ)
PortalClient.SetSession(
    UserName="user",
    Password="pass",
    LocalMac="00:00:00:00:00:01",
    VlanId1=100,
    VlanType1="0x8100",
    VlanId2=200,
    VlanType2="0x88A8"
)
```

#### MAC地址配置

```python
# 固定MAC地址
PortalClient.SetSession(
    UserName="user",
    Password="pass",
    LocalMac="00:00:00:00:00:01"
)

# 递增MAC地址
PortalClient.SetSession(
    Count=100,
    UserName="user",
    Password="pass",
    LocalMac="00:00:00:00:00:01",
    LocalMacModifier="00:00:00:00:00:01"  # 每个用户递增1
)
```

### IPv4/IPv6配置

#### IPv4配置

```python
PortalClient.SetSession(
    UserName="ipv4_user",
    Password="ipv4_pass",
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24
)
```

#### IPv6配置

```python
PortalClient.SetSession(
    UserName="ipv6_user",
    Password="ipv6_pass",
    Ipv6Addr="2000::1",
    ipv6addrgateway="2000::254",
    Ipv6PrefixLen=64,
    LinklocalAddress="fe80::1"
)
```

#### 双栈配置

```python
PortalClient.SetSession(
    UserName="dual_user",
    Password="dual_pass",
    # IPv4
    Ipv4Addr="10.1.1.1",
    ipv4addrgateway="10.1.1.254",
    Ipv4PrefixLen=24,
    # IPv6
    Ipv6Addr="2000::1",
    ipv6addrgateway="2000::254",
    Ipv6PrefixLen=64,
    LinklocalAddress="fe80::1"
)
```

### 高级配置

#### 上线速率配置

```python
# 慢速上线(10 users/sec)
PortalClient.SetSession(
    Count=100,
    ConnectRate=10
)

# 中速上线(100 users/sec)
PortalClient.SetSession(
    Count=1000,
    ConnectRate=100
)

# 快速上线(500 users/sec)
PortalClient.SetSession(
    Count=5000,
    ConnectRate=500
)
```

#### 自动重试配置

```python
PortalClient.SetSession(
    UserName="user",
    Password="pass",
    EnableAutoRetry=True,
    MessageTimeout=30  # 30秒超时
)
```

### 统计信息验证

#### 验证认证成功率

```python
# 启动认证
PortalClient.StartIPv4()
time.sleep(30)

# 获取统计
total = PortalClient.RetrieveRouterStats('ipv4totalcount')
success = PortalClient.RetrieveRouterStats('ipv4loginsuccesscount')
failed = PortalClient.RetrieveRouterStats('ipv4loginfailedcount')

# 计算成功率
success_rate = (success / total * 100) if total > 0 else 0

print(f"总数: {total}")
print(f"成功: {success}")
print(f"失败: {failed}")
print(f"成功率: {success_rate:.2f}%")

# 验证成功率 >= 95%
assert success_rate >= 95.0, f"认证成功率过低: {success_rate:.2f}%"
```

#### 验证上线速率

```python
# 获取上线速率
attempt_rate = PortalClient.RetrieveRouterStats('ipv4attemptrate')
login_rate = PortalClient.RetrieveRouterStats('ipv4loginrate')

print(f"尝试速率: {attempt_rate} users/sec")
print(f"登录速率: {login_rate} users/sec")

# 验证速率满足要求
assert login_rate >= 100, f"登录速率过低: {login_rate} users/sec"
```

#### 验证重试行为

```python
# 获取重试统计
retry_count = PortalClient.RetrieveRouterStats('ipv4portalretrycount')

print(f"重试次数: {retry_count}")

# 验证重试次数在合理范围
assert retry_count < 10, f"重试次数过多: {retry_count}"
```

---

## 注意事项

1. **UserName和Password**: 长度不能超过255字符
2. **ServerType**: 必须与实际Portal服务器类型匹配(IMC/SRUN)
3. **Count**: 创建的Portal客户端数量,要与实际需求匹配
4. **ConnectRate**: 上线速率(users/sec),要考虑服务器性能
5. **MAC地址**: LocalMacModifier必须使用格式"XX:XX:XX:XX:XX:XX"
6. **VLAN配置**: VlanType必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
7. **IPv4/IPv6地址**: 必须符合地址格式规范
8. **PrefixLen**: 必须符合CIDR规范(IPv4:0-32, IPv6:0-128)
9. **Enable前必须先SetSession**: 必须配置后才能使能
10. **启动前必须先Enable**: 必须使能后才能启动
11. **ApplyFlag参数**:
    - True: 立即下发配置到测试仪
    - False: 只修改配置,不立即下发
12. **双栈认证**: IPv4和IPv6需要分别启动(StartIPv4和StartIPv6)
13. **统计获取**: RetrieveRouterStats需要在认证过程中或完成后获取才有意义
14. **清理资源**: 测试完成后建议调用Disable释放资源

---

## Portal认证流程

### 标准Portal认证流程

```
1. 客户端发送Portal认证请求
2. Portal服务器返回认证页面
3. 用户输入用户名和密码
4. 客户端提交认证信息给Portal服务器
5. Portal服务器验证用户信息
6. 验证成功后,服务器通知客户端允许访问
7. 客户端可以访问网络资源
```

### 测试仪模拟Portal客户端流程

```
1. SetSession: 配置Portal用户信息(IP/MAC/用户名/密码等)
2. Enable: 使能Portal客户端
3. StartIPv4/StartIPv6: 启动Portal认证流程
4. 自动发送认证请求
5. 自动处理认证响应
6. 更新统计信息
7. StopIPv4/StopIPv6: 停止Portal认证
8. Disable: 去使能Portal客户端
```

---

## Portal与其他协议对比

| 特性 | Portal | 802.1X | PPPoE |
|-----|-------|-------|-------|
| 认证方式 | Web认证 | EAP认证 | CHAP/PAP |
| 认证位置 | 应用层 | 数据链路层 | 数据链路层 |
| 客户端软件 | 需要Web浏览器 | 802.1X客户端 | PPPoE客户端 |
| 适用场景 | 无线/有线网络 | 企业网络 | 宽带接入 |
| 配置复杂度 | 简单 | 复杂 | 中等 |
| 安全性 | 中等 | 高 | 中等 |

---

## 常见问题排查

1. **认证失败**:
   - 检查UserName和Password是否正确
   - 验证ServerType是否匹配
   - 确认认证服务器可访问

2. **无法上线**:
   - 检查IPv4/IPv6地址配置
   - 验证网关地址是否正确
   - 确认网络连通性

3. **MAC地址问题**:
   - 检查LocalMac格式是否正确
   - 确认LocalMacModifier步长合理
   - 验证MAC地址是否唯一

4. **VLAN配置错误**:
   - 检查VlanId是否在有效范围内(1-4094)
   - 确认VlanType是否正确
   - 验证VLAN配置与网络匹配

5. **统计信息获取失败**:
   - 确认Portal已经启动
   - 检查参数名称是否正确
   - 验证是否有对应的统计数据

6. **双栈认证问题**:
   - IPv4和IPv6需要分别启动
   - 确认IPv4和IPv6地址都配置正确
   - 验证双栈网络环境

---

**文档版本**: 1.0
**最后更新**: 2023-07-19
**维护人员**: jiangxue(19310)
