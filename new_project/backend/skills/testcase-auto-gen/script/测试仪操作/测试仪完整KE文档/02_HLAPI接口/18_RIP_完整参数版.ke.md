---
tags: [test-automation, testmaster, hlapi, rip]
keywords: [RIP, rip_session, RIPv1, RIPv2, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.rip.rip_session
category: HLAPI接口
source: 测试仪源文档
---

# RIP (rip_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.rip.rip_session`
**基类**: `STMAutoNode`
**描述**: RIP路由器类,用于模拟RIPv1/RIPv2路由器行为,包括路由通告、认证、统计等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | RipSetSession | 配置RIP Router属性 |
| 2 | RipCreateRouteBlock | 添加地址池路由到RIP Router |
| 3 | RipEnable | 使能RIP Router |
| 4 | RipDisable | 去使能RIP Router |
| 5 | RipWithdrawRouteBlock | 撤销正在通告的地址池路由 |
| 6 | RipAdvertiseRouteBlock | 发布正在通告的地址池路由 |

---

## 方法详细说明

### 1. RipSetSession

**方法功能**: 配置RIP Router属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| TestIp | str | ✅ | 测试仪仿真的RIP Router的IP地址 | - |
| PrefixLen | int | ✅ | IP地址的前缀长度 | - |
| gateway | str | ✅ | 网关地址 | - |
| Active | bool | ✅ | 是否激活该会话 | - |
| Version | str | ✅ | RIP版本类型: RIPv1/RIPv2/RIPng | - |
| UpdateType | str | ⚪ | 更新类型: RIPv1支持[broadcast], RIPv2支持[broadcast,multicast], RIPng支持[Multicast] | - |
| Authentication | str | ⚪ | 认证类型: none/simple/md5 | - |
| Password | str | ⚪ | MD5认证密码 | - |
| Md5KeyId | int | ⚪ | 认证MD5值(1-255) | - |
| VlanType1 | str | ⚪ | 一层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |
| updatetype | str | ⚪ | RIPv1支持[broadcast], RIPv2支持[broadcast,multicast] | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# RIPv2基本配置
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    gateway="10.1.1.1",
    Active=True,
    Version="V2"
)

# RIPv1配置
RipRouter2.RipSetSession(
    TestIp="192.168.1.2",
    PrefixLen=24,
    gateway="192.168.1.1",
    Active=True,
    Version="V1",
    UpdateType="broadcast"
)

# RIPv2 + MD5认证
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    gateway="10.1.1.1",
    Active=True,
    Version="V2",
    UpdateType="multicast",
    Authentication="md5",
    Password="h3c123456",
    Md5KeyId=1
)

# 带VLAN配置
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    gateway="10.1.1.1",
    Active=True,
    Version="V2",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=0,
    VlanPriority1=0
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-08

---

### 2. RipCreateRouteBlock

**方法功能**: 添加地址池路由到RIP Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | 地址池唯一标识 | - |
| StartIPAddress | str | ✅ | RouteDevice起始地址 | - |
| PrefixLength | int | ✅ | RouteDevice前缀长度 | - |
| Number | int | ✅ | routerblock数目 | - |
| Modifier | int | ✅ | RouteDevice地址递增步长 | - |
| routeTag | int | ⚪ | 路由标签 | - |
| NextHop | str | ⚪ | 下一跳地址 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 创建5000条/32路由
RipRouter2.RipCreateRouteBlock(
    BlockName="p1",
    NextHop="10.1.1.1",
    StartIPAddress="10.1.1.10",
    PrefixLength=32,
    Number=5000,
    Modifier=1
)

# 创建/24路由块
RipRouter2.RipCreateRouteBlock(
    BlockName="block1",
    StartIPAddress="192.168.1.0",
    PrefixLength=24,
    Number=100,
    Modifier=256,  # /24网络递增256
    routeTag=0,
    NextHop="10.1.1.2"
)

# 创建/16路由块
RipRouter2.RipCreateRouteBlock(
    BlockName="block2",
    StartIPAddress="172.16.0.0",
    PrefixLength=16,
    Number=10,
    Modifier=65536,  # /16网络递增65536
    routeTag=1
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-08

---

### 3. RipEnable

**方法功能**: 使能RIP Router仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
RipRouter2.RipEnable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-08

---

### 4. RipDisable

**方法功能**: 去使能RIP Router仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
RipRouter2.RipDisable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-08

---

### 5. RipWithdrawRouteBlock

**方法功能**: 撤销正在通告的地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | 地址池的名称标识,不指定则撤销所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 撤销指定地址池
ripRouter1.RipWithdrawRouteBlock(BlockName="block1")

# 撤销所有地址池
ripRouter1.RipWithdrawRouteBlock()
```

**作者**: wanglin 43730
**日期**: 2024-09-12

---

### 6. RipAdvertiseRouteBlock

**方法功能**: 发布正在通告的地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | 地址池的名称标识,不指定则发布所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 发布指定地址池
ripRouter1.RipAdvertiseRouteBlock(BlockName="block1")

# 发布所有地址池
ripRouter1.RipAdvertiseRouteBlock()
```

**作者**: wanglin 43730
**日期**: 2024-10-08

---

## 使用说明

### RIP协议概述

RIP(Routing Information Protocol)是一种距离矢量路由协议,使用跳数作为度量值。

#### RIP版本对比

| 特性 | RIPv1 | RIPv2 |
|-----|-------|-------|
| 地址类型 | IPv4 | IPv4 |
| 更新方式 | Broadcast | Broadcast/Multicast |
| 支持VLSM | 否 | 是 |
| 认证 | 无 | 明文/MD5 |
| 路由标签 | 不支持 | 支持 |
| 下一跳 | 不支持 | 支持 |

### 基本使用流程

1. **创建RIP Router**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用RipSetSession配置RIP参数
3. **创建路由块**: 使用RipCreateRouteBlock创建路由
4. **使能Router**: 使用RipEnable()使能RIP Router
5. **撤销/发布路由**: 使用RipWithdrawRouteBlock/RipAdvertiseRouteBlock控制路由通告
6. **去使能**: 使用RipDisable()去使能

### 典型应用场景

```python
# 场景1: RIPv2基本路由通告
# 1. 配置RIP Router
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    gateway="10.1.1.1",
    Active=True,
    Version="V2"
)

# 2. 创建路由块
RipRouter2.RipCreateRouteBlock(
    BlockName="p1",
    NextHop="10.1.1.1",
    StartIPAddress="10.1.1.10",
    PrefixLength=32,
    Number=5000
)

# 3. 使能RIP
RipRouter2.RipEnable()

# 场景2: RIPv2 + MD5认证
# 1. 配置RIP Router(带MD5认证)
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    gateway="10.1.1.1",
    Active=True,
    Version="V2",
    Authentication="md5",
    Password="h3c123456",
    Md5KeyId=1
)

# 2. 创建路由块
RipRouter2.RipCreateRouteBlock(
    BlockName="p1",
    StartIPAddress="192.168.1.0",
    PrefixLength=24,
    Number=100,
    Modifier=256
)

# 3. 使能RIP
RipRouter2.RipEnable()

# 场景3: 路由撤销和发布
# 1. 撤销指定路由
RipRouter2.RipWithdrawRouteBlock(BlockName="p1")

# 2. 重新发布路由
RipRouter2.RipAdvertiseRouteBlock(BlockName="p1")

# 3. 撤销所有路由
RipRouter2.RipWithdrawRouteBlock()

# 场景4: 带VLAN的RIP
# 1. 配置RIP Router(带VLAN)
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    gateway="10.1.1.1",
    Active=True,
    Version="V2",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=0
)

# 2. 使能RIP
RipRouter2.RipEnable()
```

### UpdateType配置

不同RIP版本支持的UpdateType:

```python
# RIPv1: 只支持broadcast
RipRouter2.RipSetSession(
    Version="V1",
    UpdateType="broadcast"  # 唯一选项
)

# RIPv2: 支持broadcast和multicast
RipRouter2.RipSetSession(
    Version="V2",
    UpdateType="broadcast"  # 或 "multicast"
)

# RIPng: 只支持multicast
RipRouter2.RipSetSession(
    Version="RIPng",
    UpdateType="Multicast"
)
```

### 认证配置

RIPv2支持三种认证模式:

```python
# 无认证
RipRouter2.RipSetSession(
    Version="V2",
    Authentication="none"
)

# 简单密码认证(明文)
RipRouter2.RipSetSession(
    Version="V2",
    Authentication="simple",
    Password="password123"
)

# MD5认证
RipRouter2.RipSetSession(
    Version="V2",
    Authentication="md5",
    Password="h3c123456",
    Md5KeyId=1  # 密钥ID(1-255)
)
```

### 路由块创建

创建不同规模的路由块:

```python
# 主机路由(/32)
RipRouter2.RipCreateRouteBlock(
    BlockName="hosts",
    StartIPAddress="10.1.1.1",
    PrefixLength=32,
    Number=1000,
    Modifier=1
)
# 生成: 10.1.1.1/32, 10.1.1.2/32, ..., 10.1.1.1000/32

# 子网路由(/24)
RipRouter2.RipCreateRouteBlock(
    BlockName="subnets",
    StartIPAddress="192.168.1.0",
    PrefixLength=24,
    Number=100,
    Modifier=256
)
# 生成: 192.168.1.0/24, 192.168.2.0/24, ..., 192.168.100.0/24

# 网段路由(/16)
RipRouter2.RipCreateRouteBlock(
    BlockName="networks",
    StartIPAddress="172.16.0.0",
    PrefixLength=16,
    Number=10,
    Modifier=65536
)
# 生成: 172.16.0.0/16, 172.17.0.0/16, ..., 172.25.0.0/16
```

### 路由标签

Route Tag用于路由标记和过滤:

```python
RipRouter2.RipCreateRouteBlock(
    BlockName="tagged_routes",
    StartIPAddress="10.1.1.0",
    PrefixLength=24,
    Number=10,
    Modifier=256,
    routeTag=1  # 路由标签
)
```

### 下一跳

NextHop指定路由的下一跳地址:

```python
RipRouter2.RipCreateRouteBlock(
    BlockName="routes",
    StartIPAddress="10.1.1.0",
    PrefixLength=24,
    Number=10,
    Modifier=256,
    NextHop="10.1.1.254"  # 下一跳地址
)
```

### VLAN支持

RIP支持单层和双层VLAN:

```python
# 单层VLAN
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    Version="V2",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=0,
    VlanPriority1=0
)

# 双层VLAN(QinQ)
RipRouter2.RipSetSession(
    TestIp="10.1.1.2",
    PrefixLen=24,
    Version="V2",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=0,
    VlanType2="0x88A8",
    VlanId2=200,
    VlanIdModifier2=0,
    VlanPriority2=0
)
```

---

## 注意事项

1. **Version**: 必须明确指定RIP版本(RIPv1/RIPv2/RIPng)
2. **UpdateType**: 必须与Version匹配
   - RIPv1: 只支持broadcast
   - RIPv2: 支持broadcast/multicast
   - RIPng: 只支持Multicast
3. **认证**: 只有RIPv2支持认证(none/simple/md5)
4. **BlockName**: 地址池名称必须唯一
5. **PrefixLength**: 前缀长度必须符合CIDR规范
6. **Modifier**: 地址递增步长必须与前缀长度匹配
7. **Md5KeyId**: 范围1-255
8. **ApplyFlag**: RipEnable和RipDisable支持ApplyFlag参数
9. **路由撤销/发布**: RipWithdrawRouteBlock/RipAdvertiseRouteBlock不指定BlockName则对所有路由生效
10. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)

---

## RIP报文格式

### RIPv1报文

| 字段 | 长度 | 描述 |
|------|------|------|
| Command | 1字节 | 命令类型(1=Request, 2=Response) |
| Version | 1字节 | 版本号(1) |
| Must Be Zero | 2字节 | 必须为零 |
| Address Family Identifier | 2字节 | 地址族标识(2=IP) |
| Route Tag | 2字节 | 路由标签 |
| IP Address | 4字节 | IPv4地址 |
| Subnet Mask | 4字节 | 子网掩码 |
| Next Hop | 4字节 | 下一跳地址 |
| Metric | 4字节 | 度量值(跳数) |

### RIPv2报文

与RIPv1相同,但支持:
- 路由标签
- 子网掩码
- 下一跳地址
- 认证

---

## RIP度量值

| 度量值 | 含义 |
|--------|------|
| 0 | 直连网络 |
| 1 | 一个跳数 |
| 16 | 不可达(无穷大) |
| 1-15 | 可达路由 |

---

## 常见问题排查

1. **路由无法学习**:
   - 检查Version是否匹配
   - 验证UpdateType是否正确
   - 确认认证配置正确

2. **认证失败**:
   - 检查Authentication类型
   - 验证Password正确
   - 确认Md5KeyId匹配

3. **路由通告失败**:
   - 确认Active=True
   - 检查路由块是否正确创建
   - 验证NextHop地址可达

4. **VLAN配置错误**:
   - 检查VLAN类型是否正确
   - 验证VLAN ID在有效范围内(1-4094)
   - 确认VLAN配置与网络匹配

5. **Modifier配置错误**:
   - /32路由: Modifier=1
   - /24路由: Modifier=256
   - /16路由: Modifier=65536

---

## RIP与OSPF对比

| 特性 | RIP | OSPF |
|-----|-----|------|
| 算法 | 距离矢量 | 链路状态 |
| 度量值 | 跳数 | 带宽/Cost |
| 收敛速度 | 慢 | 快 |
| 规模 | 小型网络 | 中大型网络 |
| 配置复杂度 | 简单 | 复杂 |
| 资源消耗 | 低 | 高 |

---

**文档版本**: 1.0
**最后更新**: 2024-10-08
**维护人员**: jiangxue(19310), wanglin(43730)
