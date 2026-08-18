---
tags: [test-automation, testmaster, hlapi, ipv6-autoconfig]
keywords: [IPv6 Autoconfig, ipv6_autoconfig_client, SLAAC, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.ipv6_autoconfig_client.ipv6_autoconfig_client
category: HLAPI接口
source: 测试仪源文档
---

# IPv6_autoconfig_Client (ipv6_autoconfig_client) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.ipv6_autoconfig_client.ipv6_autoconfig_client`
**基类**: `STMAutoNode`
**描述**: IPv6自动配置客户端类,用于模拟IPv6无状态自动配置(SLAAC)客户端,通过Router Advertisement(路由器通告)自动获取IPv6地址

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | Config | 配置IPv6 Autoconfig Client参数 |
| 2 | Bind | 启动IPv6自动配置(上线) |
| 3 | Release | 停止IPv6自动配置(下线) |

---

## 方法详细说明

### 1. Config

**方法功能**: 配置IPv6 Autoconfig Client参数

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| deviceCount | int | ✅ | Client Block中包含的Client数量 | - |
| macStart | str | ✅ | MAC地址起始值 | - |
| vlanLayerCnt | int | ⚪ | VLAN层数: 0/1/2 | - |
| vlan1IdStart | int | ⚪ | 一层VLAN ID起始值(vlanLayerCnt=1或2时) | - |
| vlan1IdStep | int | ⚪ | 一层VLAN ID递增步长(vlanLayerCnt=1或2时) | - |
| vlan2IdStart | int | ⚪ | 二层VLAN ID起始值(vlanLayerCnt=2时) | - |
| vlan2IdStep | int | ⚪ | 二层VLAN ID递增步长(vlanLayerCnt=2时) | - |
| Ipv6DefaultGw | str | ⚪ | IPv6默认网关地址 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本配置
ipv6auto.Config(
    deviceCount=10,
    macStart="00:01:00:01:00:01",
    Ipv6DefaultGw="2003::1"
)

# 带VLAN配置
ipv6auto.Config(
    deviceCount=100,
    macStart="00:01:00:01:00:01",
    vlanLayerCnt=1,
    vlan1IdStart=100,
    vlan1IdStep=1,
    Ipv6DefaultGw="2003::1"
)

# 双层VLAN配置
ipv6auto.Config(
    deviceCount=50,
    macStart="00:01:00:01:00:01",
    vlanLayerCnt=2,
    vlan1IdStart=100,
    vlan1IdStep=1,
    vlan2IdStart=200,
    vlan2IdStep=1,
    Ipv6DefaultGw="2003::1"
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-26

---

### 2. Bind

**方法功能**: IPv6 Autoconfig用户上线(启动IPv6自动配置)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ipv6auto.Bind()
```

**作者**: jiangxue 19310
**日期**: 2022-07-26

---

### 3. Release

**方法功能**: IPv6 Autoconfig用户下线(停止IPv6自动配置)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
ipv6auto.Release()
```

**作者**: jiangxue 19310
**日期**: 2022-07-26

---

## 使用说明

### IPv6自动配置(SLAAC)工作原理

IPv6无状态自动配置(Stateless Address Autoconfiguration, SLAAC)流程:

1. **Router Solicitation**: 客户端发送RS报文查找路由器
2. **Router Advertisement**: 路由器回复RA报文,包含前缀信息
3. **地址生成**: 客户端根据RA前缀+接口EUI64生成IPv6地址
4. **DAD**: 重复地址检测,确保地址唯一性
5. **地址使用**: 开始使用该IPv6地址

### 基本使用流程

1. **创建IPv6 Autoconfig Client**: 通过Port.CreateHost()创建
2. **配置参数**: 使用Config()配置Client参数
3. **启动自动配置**: 使用Bind()启动SLAAC
4. **获取IPv6地址**: 自动从Router Advertisement获取前缀并生成地址
5. **停止自动配置**: 使用Release()下线

### 典型应用场景

```python
# 1. 创建IPv6 Autoconfig Client
ipv6auto = port.CreateHost("ipv6auto", "ipv6_autoconfig_client")

# 2. 配置参数
ipv6auto.Config(
    deviceCount=100,
    macStart="00:01:00:01:00:01",
    Ipv6DefaultGw="2003::1"
)

# 3. 启动自动配置
ipv6auto.Bind()

# 4. 等待获取IPv6地址
# 客户端会自动发送Router Solicitation并接收Router Advertisement

# 5. 下线
ipv6auto.Release()
```

### VLAN配置示例

```python
# 无VLAN
ipv6auto.Config(
    deviceCount=10,
    macStart="00:01:00:01:00:01",
    vlanLayerCnt=0,
    Ipv6DefaultGw="2003::1"
)

# 单层VLAN
ipv6auto.Config(
    deviceCount=10,
    macStart="00:01:00:01:00:01",
    vlanLayerCnt=1,
    vlan1IdStart=100,
    vlan1IdStep=1,
    Ipv6DefaultGw="2003::1"
)

# 双层VLAN(QinQ)
ipv6auto.Config(
    deviceCount=10,
    macStart="00:01:00:01:00:01",
    vlanLayerCnt=2,
    vlan1IdStart=100,
    vlan1IdStep=1,
    vlan2IdStart=200,
    vlan2IdStep=1,
    Ipv6DefaultGw="2003::1"
)
```

### MAC地址生成

多个Client时,MAC地址自动递增:
```python
ipv6auto.Config(
    deviceCount=10,
    macStart="00:01:00:01:00:01"  # 第1个Client
)
# Client 1: 00:01:00:01:00:01
# Client 2: 00:01:00:01:00:02
# Client 3: 00:01:00:01:00:03
# ...
# Client 10: 00:01:00:01:00:0a
```

### IPv6地址生成(SLAAC)

SLAAC地址由以下部分组成:
- **前缀**: 从Router Advertisement获取(例如: 2001:db8::/64)
- **接口标识符**: 基于MAC地址生成EUI64
- **最终地址**: 前缀 + 接口标识符

例如:
- MAC地址: 00:01:00:01:00:01
- EUI64: 0201:00ff:fe01:0001
- 前缀: 2001:db8::/64
- 完整地址: 2001:db8::0201:00ff:fe01:0001

---

## 注意事项

1. **Router Advertisement**: 必须有路由器发送RA报文,客户端才能获取IPv6地址
2. **Ipv6DefaultGw**: 虽然是可选参数,但通常需要配置默认网关
3. **vlanLayerCnt**: 必须与vlan1IdStart/vlan2IdStart参数配合使用
   - vlanLayerCnt=0: 不使用VLAN
   - vlanLayerCnt=1: 使用单层VLAN,必须配置vlan1IdStart
   - vlanLayerCnt=2: 使用双层VLAN,必须配置vlan1IdStart和vlan2IdStart
4. **VLAN ID步长**: vlan1IdStep和vlan2IdStep控制多个Client的VLAN ID变化
5. **MAC地址**: macStart必须使用标准MAC地址格式(00:11:22:33:44:55)
6. **deviceCount**: 决定创建的Client数量,每个Client有独立的MAC和IPv6地址
7. **ApplyFlag**: Bind方法支持ApplyFlag参数
8. **地址自动生成**: IPv6地址通过SLAAC自动生成,无需手动指定
9. **与DHCPv6区别**: SLAAC是无状态自动配置,DHCPv6是有状态地址配置
10. **Mandatory Flag**: RA中的Mandatory Flag决定是否必须使用有状态配置(DHCPv6)

---

## IPv6地址配置方式对比

| 特性 | SLAAC | DHCPv6 | 手动配置 |
|-----|-------|--------|---------|
| 地址分配 | 自动 | 服务器分配 | 手动配置 |
| 网络参数 | RA获取 | DHCP获取 | 手动配置 |
| 服务器要求 | 路由器RA | DHCPv6服务器 | 无 |
| 地址追踪 | 困难 | 容易 | 容易 |
| 管理复杂度 | 低 | 中 | 高 |
| 适用场景 | 家庭网络 | 企业网络 | 服务器 |

---

## SLAAC相关协议报文

### Router Solicitation (RS)

- **类型**: 133
- **源地址**: 未指定地址(::)或链路本地地址
- **目的地址**: 所有路由器组播地址(ff02::2)
- **作用**: 请求路由器发送Router Advertisement

### Router Advertisement (RA)

- **类型**: 134
- **源地址**: 路由器的链路本地地址
- **目的地址**: 所有节点组播地址(ff02::1)
- **包含信息**:
  - 前缀信息(Prefix Information)
  - MTU
  - 默认网关
  - Managed地址配置标志
  - Other地址配置标志

---

## 常见问题排查

1. **无法获取IPv6地址**:
   - 检查是否有路由器发送RA报文
   - 确认Ipv6DefaultGw配置正确
   - 验证vlanLayerCnt与VLAN ID配置匹配

2. **MAC地址冲突**:
   - 确保macStart唯一
   - 检查deviceCount是否合理

3. **VLAN配置错误**:
   - vlanLayerCnt=1时,必须配置vlan1IdStart
   - vlanLayerCnt=2时,必须配置vlan1IdStart和vlan2IdStart
   - 检查VLAN ID是否在有效范围内(1-4094)

4. **Bind失败**:
   - 检查端口是否已启动
   - 确认配置参数正确
   - 验证网络连接正常

---

**文档版本**: 1.0
**最后更新**: 2022-07-26
**维护人员**: jiangxue(19310)
