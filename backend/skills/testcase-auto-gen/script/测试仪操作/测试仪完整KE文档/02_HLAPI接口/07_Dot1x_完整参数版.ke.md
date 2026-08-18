---
tags: [test-automation, testmaster, hlapi, dot1x]
keywords: [Dot1x, 802.1X, EAP, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.dot1x.dot1x
category: HLAPI接口
source: 测试仪源文档
---

# Dot1x (dot1x) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.dot1x.dot1x`
**基类**: `STMAutoNode`
**描述**: IEEE 802.1X认证客户端类,用于模拟802.1X端口认证,支持EAP-MD5、EAP-PEAP等认证方式

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | Config | 配置Dot1x认证参数 |
| 2 | StartAuthentication | 启动802.1X认证 |
| 3 | Logout | 停止802.1X认证 |
| 4 | AbortAuthentication | 中止802.1X认证 |
| 5 | GetRouterStatus | 获取802.1X认证状态 |

---

## 方法详细说明

### 1. Config

**方法功能**: 配置Dot1x认证相关属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| EapAuthMethod | str | ✅ | EAP认证方法: md5, peap | - |
| UserId | str | ✅ | 用户ID | - |
| Password | str | ✅ | 密码 | - |
| PeapVersion | str | ⚪ | PEAP版本 | - |
| InnerUserId | str | ⚪ | 内部隧道用户ID | - |
| InnerPassword | str | ⚪ | 内部隧道密码 | - |
| InnerTunnelEapAuthMethod | str | ⚪ | 内部隧道EAP认证方式 | - |
| DuplicateToInnerTunnel | bool | ⚪ | 将外部隧道的用户名和密码用于认证内部隧道(PEAP时可用) | - |
| AuthRetryCount | int | ⚪ | 认证重试次数 | - |
| AuthRetryInterval | int | ⚪ | 认证重试间隔(毫秒) | - |
| RetransmitCount | int | ⚪ | 报文重传次数 | - |
| RetransmitInterval | int | ⚪ | 报文重传间隔(毫秒) | - |
| UsePAEGroupMac | bool | ⚪ | 是否使用PAE Group MAC | - |
| UseAuthMACforAllTx | bool | ⚪ | 是否发包均使用Authenticator MAC(去勾选PAE Group MAC时可用) | - |
| AuthMac | str | ⚪ | 验证设备的MAC地址(去勾选PAE Group MAC时可用) | - |
| VlanType1 | str | ⚪ | 一层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型,枚举值: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# EAP-MD5认证
dot1xRouter.Config(
    EapAuthMethod="md5",
    UserId="testmaster",
    Password="testmaster"
)

# EAP-PEAP认证
dot1xRouter.Config(
    EapAuthMethod="peap",
    UserId="outeruser",
    Password="outerpass",
    InnerUserId="inneruser",
    InnerPassword="innerpass",
    PeapVersion=0,
    DuplicateToInnerTunnel=False
)
```

**作者**: jiangxue 19310
**日期**: 2022-06-29

---

### 2. StartAuthentication

**方法功能**: 启动802.1X认证

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dot1xRouter.StartAuthentication()
```

**作者**: jiangxue 19310
**日期**: 2022-06-29

---

### 3. Logout

**方法功能**: 停止802.1X认证

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dot1xRouter.Logout()
```

**作者**: jiangxue 19310
**日期**: 2022-06-29

---

### 4. AbortAuthentication

**方法功能**: 下线802.1X认证(强制中止)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
dot1xRouter.AbortAuthentication()
```

**作者**: jiangxue 19310
**日期**: 2022-06-29

---

### 5. GetRouterStatus

**方法功能**: 获取802.1X认证状态信息

**入口参数**: 无

**出口参数**: 成功返回协议状态信息,失败返回False

**Python示例**:
```python
status = dot1xRouter.GetRouterStatus()
```

**作者**: wanglin ys43730
**日期**: 2025-08-15

---

## 使用说明

### 802.1X认证流程

802.1X认证基于EAP(Extensible Authentication Protocol)框架,基本流程如下:

1. **Start**: 客户端发送EAPOL-Start报文
2. **Request**: 认证服务器发送EAP-Request/Identity
3. **Response**: 客户端发送EAP-Response/Identity(包含用户名)
4. **Challenge**: 认证服务器发送EAP-Request(包含Challenge)
5. **Response**: 客户端发送EAP-Response(包含加密的密码)
6. **Success**: 认证服务器发送EAP-Success

### 基本使用流程

1. **创建Dot1x Router**: 通过Port.CreateRouter()创建Dot1x Router对象
2. **配置参数**: 使用Config配置802.1X认证参数
3. **启动认证**: 使用StartAuthentication()启动认证
4. **查看状态**: 使用GetRouterStatus()查看认证状态
5. **停止认证**: 使用Logout()正常停止或AbortAuthentication()强制中止

### EAP认证方式

#### EAP-MD5

最简单的认证方式,基于MD5 Challenge-Response:

```python
dot1xRouter.Config(
    EapAuthMethod="md5",
    UserId="user1",
    Password="password1"
)
```

#### EAP-PEAP

保护EAP(Protected EAP),使用TLS隧道建立安全通道:

```python
dot1xRouter.Config(
    EapAuthMethod="peap",
    UserId="outer_user",
    Password="outer_password",
    InnerUserId="inner_user",
    InnerPassword="inner_password",
    PeapVersion=0,  # PEAP版本
    InnerTunnelEapAuthMethod="md5",  # 隧道内认证方式
    DuplicateToInnerTunnel=False  # 不复用外部凭据
)
```

### 重传和重试配置

配置报文重传和认证重试参数:

```python
dot1xRouter.Config(
    EapAuthMethod="md5",
    UserId="user1",
    Password="password1",
    RetransmitCount=3,  # 报文重传3次
    RetransmitInterval=1000,  # 重传间隔1000ms
    AuthRetryCount=5,  # 认证失败重试5次
    AuthRetryInterval=5000  # 重试间隔5000ms
)
```

### MAC地址配置

配置PAE(端口访问实体)MAC地址相关参数:

```python
# 使用PAE Group MAC
dot1xRouter.Config(
    EapAuthMethod="md5",
    UserId="user1",
    Password="password1",
    UsePAEGroupMac=True
)

# 使用指定Authenticator MAC
dot1xRouter.Config(
    EapAuthMethod="md5",
    UserId="user1",
    Password="password1",
    UsePAEGroupMac=False,
    UseAuthMACforAllTx=True,
    AuthMac="00:11:22:33:44:55"
)
```

### VLAN支持

Dot1x支持单层和双层VLAN标签:

```python
# 单层VLAN
dot1xRouter.Config(
    EapAuthMethod="md5",
    UserId="user1",
    Password="password1",
    VlanType1="0x8100",
    VlanId1=100,
    VlanPriority1=0
)

# 双层VLAN(QinQ)
dot1xRouter.Config(
    EapAuthMethod="md5",
    UserId="user1",
    Password="password1",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1,
    VlanType2="0x88A8",
    VlanId2=200,
    VlanIdModifier2=1
)
```

---

## 注意事项

1. **EapAuthMethod**: 必须明确指定认证方法,常用的有md5和peap
2. **UserId/Password**: 必须提供用户名和密码
3. **PEAP认证**: 使用PEAP时需要配置内外两层认证凭据
   - Outer: 外部隧道认证(建立TLS隧道)
   - Inner: 内部隧道认证(实际用户认证)
4. **DuplicateToInnerTunnel**:
   - True: 内外使用相同的用户名和密码
   - False: 内部使用单独的InnerUserId和InnerPassword
5. **VLAN类型**: VLAN类型必须是标准枚举值
   - 0x8100: 802.1Q
   - 0x9100: 802.1ad
   - 0x88A8
   - 0x9200
6. **Logout vs AbortAuthentication**:
   - Logout: 正常停止认证,发送EAPOL-Logoff报文
   - AbortAuthentication: 强制中止,不发送Logoff报文
7. **重传机制**:
   - RetransmitCount: 单个报文的重传次数
   - RetransmitInterval: 重传间隔时间
   - AuthRetryCount: 整个认证流程的重试次数
   - AuthRetryInterval: 认证重试间隔时间
8. **MAC地址**:
   - UsePAEGroupMac=True: 使用组播MAC(01:80:C2:00:00:03)
   - UsePAEGroupMac=False: 使用单播Authenticator MAC
9. **ApplyFlag**: StartAuthentication和Logout支持ApplyFlag参数,用于只配置不立即下发

---

## EAP认证方法对比

| 认证方法 | 安全性 | 复杂度 | 适用场景 |
|---------|-------|-------|---------|
| EAP-MD5 | 低 | 低 | 简单认证,不推荐生产环境 |
| EAP-PEAP | 高 | 高 | 企业环境,广泛使用 |
| EAP-TLS | 最高 | 最高 | 最高安全性,需要证书 |
| EAP-TTLS | 高 | 高 | 企业环境,支持多种内部认证 |

---

## 802.1X认证状态

认证过程中的主要状态:

1. **Initial**: 初始状态
2. **Restart**: 重新开始认证
3. **Authenticating**: 正在认证
4. **Authenticated**: 认证成功
5. **Authenticating**: 认证失败
6. **Logoff**: 注销中
7. **Force Auth**: 强制授权

---

## 认证失败常见原因

1. **用户名密码错误**: 检查UserId和Password参数
2. **认证方法不匹配**: 检查服务器支持的EAP类型
3. **网络问题**: 检查RetransmitInterval设置
4. **PEAP配置错误**: 检查InnerUserId和InnerPassword
5. **MAC地址问题**: 检查AuthMac或UsePAEGroupMac设置

---

**文档版本**: 1.0
**最后更新**: 2025-08-15
**维护人员**: jiangxue(19310), wanglin(ys43730)
