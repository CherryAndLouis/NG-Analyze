---
tags: [test-automation, testmaster, hlapi, ripng]
keywords: [RIPng, ripng_session, IPv6, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.ripng.ripng_session
category: HLAPI接口
source: 测试仪源文档
---

# RIPng (ripng_session) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.ripng.ripng_session`
**基类**: `STMAutoNode`
**描述**: RIPng路由器类,用于模拟IPv6 RIP路由器行为,包括路由通告、认证、统计等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | RipngSetSession | 配置RIPng Router属性 |
| 2 | RipngCreateRouteBlock | 添加地址池路由到RIPng Router |
| 3 | RipngEnable | 使能RIPng Router |
| 4 | RipngDisable | 去使能RIPng Router |
| 5 | RipngWithdrawRouteBlock | 撤销正在通告的地址池路由 |
| 6 | RipngAdvertiseRouteBlock | 发布正在通告的地址池路由 |

---

## 方法详细说明

### 1. RipngSetSession

**方法功能**: 配置RIPng Router属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| SutIp | str | ✅ | 被测设备充当的RIP Router的IP地址 | - |
| TestIp | str | ✅ | 测试仪仿真的RIP Router的IP地址 | - |
| PrefixLen | str | ✅ | IP地址的前缀长度 | - |
| LocalMac | str | ⚪ | 本地MAC地址,当模拟主机数>1时递增 | - |
| LinklocalAddress | str | ⚪ | 链路本地地址 | - |
| Active | bool | ✅ | 是否激活该会话 | - |
| Version | str | ✅ | RIP版本类型: RIPv1/RIPv2/RIPng | - |
| UpdateType | str | ⚪ | 更新类型: RIPv1支持[broadcast], RIPv2支持[broadcast,multicast], RIPng支持[Multicast] | - |
| Authentication | str | ⚪ | 认证类型: none/simple/md5 | - |
| Password | str | ⚪ | MD5认证密码 | - |
| Md5KeyId | int | ⚪ | 认证MD5值(1-255) | - |
| metric | int | ⚪ | 度量值 | 1 |
| VlanType1 | str | ⚪ | 一层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型: 0x8100/0x9100/0x88A8/0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# RIPng基本配置
RipngRouter1.RipngSetSession(
    SutIp="1999::1",
    TestIp="1999::2",
    PrefixLen="64",
    Active=True,
    Version="RIPng"
)

# RIPng + 链路本地地址
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    LinklocalAddress="fe80::1",
    Active=True,
    Version="RIPng"
)

# RIPng + MD5认证
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    Active=True,
    Version="RIPng",
    Authentication="md5",
    Password="h3c123456",
    Md5KeyId=1
)

# RIPng + VLAN
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    Active=True,
    Version="RIPng",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=0
)

# 自定义度量值
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    metric=5  # 度量值
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-12

---

### 2. RipngCreateRouteBlock

**方法功能**: 添加地址池路由到RIPng Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ✅ | RIPng地址池的名称标识,要求唯一 | - |
| StartIPAddress | str | ✅ | 第一个IP地址 | - |
| PrefixLength | str | ✅ | 地址掩码长度 | - |
| Number | int | ✅ | 地址条目数量 | - |
| routeTag | int | ⚪ | 路由标签 | - |
| NextHop | str | ⚪ | 下一跳地址 | - |
| Modifier | int | ⚪ | 变化的步长 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 创建5000条/64路由
RipngRouter1.RipngCreateRouteBlock(
    BlockName="p1",
    NextHop="fe80::1",
    StartIPAddress="2001::1",
    PrefixLength="64",
    Number=5000
)

# 创建/128主机路由
RipngRouter1.RipngCreateRouteBlock(
    BlockName="hosts",
    StartIPAddress="2001:db8::1",
    PrefixLength="128",
    Number=1000,
    Modifier=1
)

# 创建/64子网路由
RipngRouter1.RipngCreateRouteBlock(
    BlockName="subnets",
    StartIPAddress="2001:db8:1::",
    PrefixLength="64",
    Number=100,
    Modifier=65536  # /64网络递增
)

# 带路由标签
RipngRouter1.RipngCreateRouteBlock(
    BlockName="tagged",
    StartIPAddress="2001:db8::1",
    PrefixLength="64",
    Number=10,
    routeTag=1
)
```

**作者**: jiangxue 19310
**日期**: 2022-07-12

---

### 3. RipngEnable

**方法功能**: 使能RIPng Router仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
RipngRouter.RipngEnable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-12

---

### 4. RipngDisable

**方法功能**: 去使能RIPng Router仿真功能

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
RipngRouter.RipngDisable()
```

**作者**: jiangxue 19310
**日期**: 2022-07-08

---

### 5. RipngWithdrawRouteBlock

**方法功能**: 撤销正在通告的地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | 地址池的名称标识,不指定则撤销所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 撤销指定地址池
ripRouter1.RipngWithdrawRouteBlock(BlockName="block1")

# 撤销所有地址池
ripRouter1.RipngWithdrawRouteBlock()
```

**作者**: wanglin 43730
**日期**: 2024-10-08

---

### 6. RipngAdvertiseRouteBlock

**方法功能**: 发布正在通告的地址池路由

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| BlockName | str | ⚪ | 地址池的名称标识,不指定则发布所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 发布指定地址池
ripRouter1.RipngAdvertiseRouteBlock(BlockName="block1")

# 发布所有地址池
ripRouter1.RipngAdvertiseRouteBlock()
```

**作者**: wanglin 43730
**日期**: 2024-10-08

---

## 使用说明

### RIPng概述

RIPng(RIP Next Generation)是IPv6版的RIP协议,基于UDP端口号521。

#### RIP vs RIPng对比

| 特性 | RIP | RIPng |
|-----|-----|-------|
| 网络层协议 | IPv4 | IPv6 |
| 传输协议 | UDP 520 | UDP 521 |
| 地址类型 | IPv4 | IPv6 |
| 支持VLSM | RIPv2支持 | 支持 |
| 认证 | RIPv2支持 | 支持 |
| 度量值 | 跳数(1-16) | 跳数(1-16) |
| 更新方式 | Broadcast/Multicast | Multicast(FF02::9) |

### 基本使用流程

1. **创建RIPng Router**: 通过Port.CreateRouter()创建
2. **配置参数**: 使用RipngSetSession配置RIPng参数
3. **创建路由块**: 使用RipngCreateRouteBlock创建路由
4. **使能Router**: 使用RipngEnable()使能RIPng Router
5. **撤销/发布路由**: 使用RipngWithdrawRouteBlock/RipngAdvertiseRouteBlock控制路由通告
6. **去使能**: 使用RipngDisable()去使能

### 典型应用场景

```python
# 场景1: RIPng基本路由通告
# 1. 配置RIPng Router
RipngRouter1.RipngSetSession(
    SutIp="1999::1",
    TestIp="1999::2",
    PrefixLen="64",
    Active=True,
    Version="RIPng"
)

# 2. 创建路由块
RipngRouter1.RipngCreateRouteBlock(
    BlockName="p1",
    NextHop="fe80::1",
    StartIPAddress="2001::1",
    PrefixLength="64",
    Number=5000
)

# 3. 使能RIPng
RipngRouter1.RipngEnable()

# 场景2: RIPng + 链路本地地址
# 1. 配置RIPng Router
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    LinklocalAddress="fe80::1",
    Active=True,
    Version="RIPng"
)

# 2. 创建路由块
RipngRouter1.RipngCreateRouteBlock(
    BlockName="p1",
    StartIPAddress="2001:db8:1::1",
    PrefixLength="64",
    Number=100,
    Modifier=65536
)

# 3. 使能RIPng
RipngRouter1.RipngEnable()

# 场景3: 路由撤销和发布
# 1. 撤销指定路由
RipngRouter1.RipngWithdrawRouteBlock(BlockName="p1")

# 2. 重新发布路由
RipngRouter1.RipngAdvertiseRouteBlock(BlockName="p1")

# 3. 撤销所有路由
RipngRouter1.RipngWithdrawRouteBlock()

# 场景4: 多MAC地址
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    LocalMac="00:01:00:01:00:01",  # MAC地址自动递增
    Active=True,
    Version="RIPng"
)
```

### UpdateType配置

RIPng只支持Multicast:

```python
# RIPng: 只支持Multicast
RipngRouter1.RipngSetSession(
    Version="RIPng",
    UpdateType="Multicast"  # 使用组播FF02::9
)
```

### 认证配置

RIPng支持三种认证模式:

```python
# 无认证
RipngRouter1.RipngSetSession(
    Version="RIPng",
    Authentication="none"
)

# 简单密码认证
RipngRouter1.RipngSetSession(
    Version="RIPng",
    Authentication="simple",
    Password="password123"
)

# MD5认证
RipngRouter1.RipngSetSession(
    Version="RIPng",
    Authentication="md5",
    Password="h3c123456",
    Md5KeyId=1  # 密钥ID(1-255)
)
```

### 路由块创建

创建不同规模的IPv6路由块:

```python
# 主机路由(/128)
RipngRouter1.RipngCreateRouteBlock(
    BlockName="hosts",
    StartIPAddress="2001:db8::1",
    PrefixLength="128",
    Number=1000,
    Modifier=1
)
# 生成: 2001:db8::1/128, 2001:db8::2/128, ..., 2001:db8::1000/128

# 子网路由(/64)
RipngRouter1.RipngCreateRouteBlock(
    BlockName="subnets",
    StartIPAddress="2001:db8:1::",
    PrefixLength="64",
    Number=100,
    Modifier=65536
)
# 生成: 2001:db8:1::/64, 2001:db8:2::/64, ..., 2001:db8:100::/64

# 网段路由(/48)
RipngRouter1.RipngCreateRouteBlock(
    BlockName="networks",
    StartIPAddress="2001:db8:1::",
    PrefixLength="48",
    Number=10,
    Modifier=65536*256
)
# 生成: 2001:db8:1::/48, 2001:db8:2::/48, ..., 2001:db8:a::/48
```

### 度量值配置

```python
# 默认度量值(1)
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    metric=1  # 默认值
)

# 自定义度量值
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    metric=5  # 跳数为5
)
```

### 下一跳配置

```python
# 链路本地地址作为下一跳
RipngRouter1.RipngCreateRouteBlock(
    BlockName="p1",
    StartIPAddress="2001::1",
    PrefixLength="64",
    Number=100,
    NextHop="fe80::1"  # 链路本地地址
)

# 全局地址作为下一跳
RipngRouter1.RipngCreateRouteBlock(
    BlockName="p2",
    StartIPAddress="2001:db8::1",
    PrefixLength="64",
    Number=100,
    NextHop="2001:db8::ff"  # 全局单播地址
)
```

### VLAN支持

RIPng支持单层和双层VLAN:

```python
# 单层VLAN
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    Version="RIPng",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=0,
    VlanPriority1=0
)

# 双层VLAN(QinQ)
RipngRouter1.RipngSetSession(
    SutIp="2001:db8::1",
    TestIp="2001:db8::2",
    PrefixLen="64",
    Version="RIPng",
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

1. **Version**: 必须明确指定为RIPng
2. **UpdateType**: RIPng只支持Multicast(使用FF02::9组播地址)
3. **认证**: 支持none/simple/md5三种认证类型
4. **BlockName**: 地址池名称必须唯一
5. **PrefixLength**: IPv6前缀长度(0-128)
6. **Modifier**: 地址递增步长必须与前缀长度匹配
7. **Md5KeyId**: 范围1-255
8. **ApplyFlag**: RipngEnable和RipngDisable支持ApplyFlag参数
9. **路由撤销/发布**: RipngWithdrawRouteBlock/RipngAdvertiseRouteBlock不指定BlockName则对所有路由生效
10. **VLAN类型**: 必须是标准枚举值(0x8100/0x9100/0x88A8/0x9200)
11. **LinklocalAddress**: 通常使用fe80::/10范围内的地址
12. **metric**: 默认值为1,表示一跳

---

## RIPng报文格式

### RIPng报文结构

| 字段 | 长度 | 描述 |
|------|------|------|
| Command | 1字节 | 命令类型(1=Request, 2=Response) |
| Version | 1字节 | 版本号(1) |
| Must Be Zero | 2字节 | 必须为零 |
| Route Table Entry | 变长 | 路由表条目 |

### 路由表条目

| 字段 | 长度 | 描述 |
|------|------|------|
| IPv6 Prefix | 16字节 | IPv6前缀 |
| Route Tag | 2字节 | 路由标签 |
| Prefix Length | 1字节 | 前缀长度 |
| Metric | 1字节 | 度量值 |

### 组播地址

RIPng使用以下组播地址:
- **FF02::9**: 所有RIPng路由器(RIPng路由器发送和接收)
- **FF02::A**: 所有RIPng Speakers(仅接收)

---

## RIPng度量值

| 度量值 | 含义 |
|--------|------|
| 0 | 直连网络 |
| 1 | 一个跳数 |
| 2-15 | 可达路由 |
| 16 | 不可达(无穷大) |

---

## 常见问题排查

1. **路由无法学习**:
   - 检查Version是否为RIPng
   - 验证IPv6地址格式正确
   - 确认组播可达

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
   - /128路由: Modifier=1
   - /64路由: Modifier=65536
   - /48路由: Modifier=65536*256

---

## RIPng与RIP对比

| 特性 | RIP | RIPng |
|-----|-----|-------|
| 地址族 | IPv4 | IPv6 |
| 端口 | UDP 520 | UDP 521 |
| 更新地址 | 224.0.0.9 | FF02::9 |
| 最大跳数 | 15 | 15 |
| 支持VLSM | RIPv2支持 | 支持 |
| 认证 | RIPv2支持 | 支持 |
| 前缀长度 | 0-32 | 0-128 |

---

## IPv6地址格式示例

| 前缀长度 | 示例 |
|---------|------|
| /128 | 2001:db8::1/128 (主机路由) |
| /127 | 2001:db8::/127 (点对点链路) |
| /64 | 2001:db8::/64 (典型子网) |
| /48 | 2001:db8::/48 (小型网络) |
| /32 | 2001:db8::/32 (前缀) |

---

**文档版本**: 1.0
**最后更新**: 2024-10-08
**维护人员**: jiangxue(19310), wanglin(43730)
