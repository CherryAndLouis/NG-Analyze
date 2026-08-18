---
tags: [test-automation, testmaster, hlapi, pim]
keywords: [PIM, pimsession, PIM-SM, PIM-SSM, RP, BSR, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.pim.pimsession
category: HLAPI接口
source: 测试仪源文档
---

# PIM (pimsession) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.pim.pimsession`
**基类**: `STMAutoNode`
**描述**: PIM(Protocol Independent Multicast)路由器类,用于模拟PIM-SM/PIM-SSM组播路由器行为,包括RP、BSR、Join/Prune、Bootstrap等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | PimSetSession | 配置PIM Router属性 |
| 2 | PimRetrieveRouter | 获取Router配置信息 |
| 3 | PimCreateGroupPool | 创建组播组地址池 |
| 4 | PimSetGroupPool | 修改组播组地址池 |
| 5 | PimDeleteGroupPool | 删除组播组地址池 |
| 6 | PimRetrievePimGroup | 获取组播组统计信息 |
| 7 | PimCreateRpMap | 创建RP映射 |
| 8 | PimSetRpMap | 修改RP映射 |
| 9 | PimDeleteRpMap | 删除RP映射 |
| 10 | PimEnable | 使能PIM Router |
| 11 | PimDisable | 去使能PIM Router |
| 12 | PimSendJoin | 发送Join报文 |
| 13 | PimStopJoin | 发送Stop Join报文 |
| 14 | PimStartHello | 启动Hello报文 |
| 15 | PimStopHello | 停止Hello报文 |
| 16 | PimResumeHello | 恢复Hello报文 |
| 17 | PimResumeJoin | 恢复Join报文 |
| 18 | PimSendRegister | 发送Register报文 |
| 19 | PimStopRegister | 停止Register报文 |
| 20 | PimSendPrune | 发送Prune报文 |
| 21 | PimRetrieveRouterStats | 获取Router统计信息 |

---

## 方法详细说明

### 1. PimSetSession

**方法功能**: 配置PIM Router属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| TesterIp | str | ✅ | PIM Router的接口IP地址 | - |
| PimMode | str | ⚪ | PIM模式: SM/SSM | SM |
| BiDirOptionSet | bool | ⚪ | 是否在Hello报文中携带BI-DIR选项 | FALSE |
| PimRole | str | ⚪ | PIM Router角色: RemoteRP/CBSR/CRP | RemoteRP |
| DrPriority | int | ⚪ | DR优先级 | 1 |
| GenIdMode | str | ⚪ | Generation ID模式: FIXED/INCREMENT/RANDOM | FIXED |
| HelloInterval | int | ⚪ | Hello报文发送间隔(秒) | 30 |
| HelloHoldTime | int | ⚪ | Hello报文超时值(秒) | 105 |
| JoinPruneInterval | int | ⚪ | Join/Prune报文发送间隔(秒) | 60 |
| JoinPruneRate | int | ⚪ | Join/Prune报文发送速率(fps) | 100 |
| JoinPruneHoldTime | int | ⚪ | Join/Prune消息超时值(秒) | 210 |
| UpStreamNeighbor | str | ⚪ | 上游PIM Router的IPv4/IPv6地址 | - |
| Active | bool | ⚪ | 激活该路由对象 | TRUE |
| RemoterpRpAddr | str | ⚪ | RemoteRP时的指定RP地址 | 192.85.1.1 |
| CrpRpAddr | str | ⚪ | CRP时的C-RP-Adv消息中的RP地址 | 192.85.1.1 |
| CrpBsrAddr | str | ⚪ | CRP时的C-RP-Adv消息中的BSR地址 | 192.85.1.1 |
| CrpRpPriority | int | ⚪ | CRP时的C-RP-Adv消息中的RP优先级 | 192 |
| CrpGroups | str | ⚪ | CRP时的C-RP-Adv消息中的组播地址列表 | 224.0.0.1/0 |
| BsrPriority | int | ⚪ | CBSR时的BSR优先级 | 1 |
| BSMInterval | int | ⚪ | BSR发送Bootstrap报文间隔(秒) | 60 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 基本PIM-SM配置
Pimrouter.PimSetSession(
    TesterIp="1.1.1.2",
    PimMode="SM",
    PimRole="RemoteRP"
)

# PIM-SSM配置
Pimrouter.PimSetSession(
    TesterIp="1.1.1.2",
    PimMode="SSM",
    PimRole="RemoteRP"
)

# BSR配置
Pimrouter.PimSetSession(
    TesterIp="1.1.1.2",
    PimMode="SM",
    PimRole="CBSR",
    BsrPriority=10,
    BSMInterval=60
)

# CRP配置
Pimrouter.PimSetSession(
    TesterIp="1.1.1.2",
    PimMode="SM",
    PimRole="CRP",
    CrpRpAddr="1.1.1.1",
    CrpBsrAddr="1.1.1.2",
    CrpRpPriority=100,
    CrpGroups="224.0.0.0/4"
)

# 完整配置
Pimrouter.PimSetSession(
    TesterIp="192.85.0.12",
    PimMode="SM",
    PimRole="RemoteRP",
    DrPriority=100,
    HelloInterval=30,
    HelloHoldTime=105,
    JoinPruneInterval=60,
    JoinPruneHoldTime=210,
    Active=True
)
```

**作者**: wanglin 43730
**日期**: 2025-05-13

---

### 2. PimRetrieveRouter

**方法功能**: 获取当前Router的配置信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| TesterIp | str | ⚪ | PIM Router的接口IP地址 | - |
| PimMode | str | ⚪ | PIM模式: SM/SSM | - |
| BiDirOptionSet | bool | ⚪ | 是否在Hello报文中携带BI-DIR选项 | - |
| PimRole | str | ⚪ | PIM Router角色: RemoteRP/CBSR/CRP | - |
| DrPriority | int | ⚪ | DR优先级 | - |
| GenIdMode | str | ⚪ | Generation ID模式 | - |
| HelloInterval | int | ⚪ | Hello报文发送间隔(秒) | - |
| HelloHoldTime | int | ⚪ | Hello报文超时值(秒) | - |
| JoinPruneInterval | int | ⚪ | Join/Prune报文发送间隔(秒) | - |
| JoinPruneRate | int | ⚪ | Join/Prune报文发送速率(fps) | - |
| JoinPruneHoldTime | int | ⚪ | Join/Prune消息超时值(秒) | - |
| UpStreamNeighbor | str | ⚪ | 上游PIM Router地址 | - |
| Active | bool | ⚪ | 激活状态 | - |
| RemoterpRpAddr | str | ⚪ | RemoteRP地址 | - |
| CrpRpAddr | str | ⚪ | CRP地址 | - |
| CrpBsrAddr | str | ⚪ | CRP的BSR地址 | - |
| CrpRpPriority | int | ⚪ | CRP优先级 | - |
| CrpGroups | str | ⚪ | CRP组播地址列表 | - |
| BsrPriority | int | ⚪ | BSR优先级 | - |
| BSMInterval | int | ⚪ | Bootstrap报文间隔(秒) | - |

**出口参数**: 成功返回获取值列表,失败返回False

**Python示例**:
```python
# 获取BSMInterval配置
bsm_interval = pim.PimRetrieveRouter(BSMInterval="BSMInterval")

# 获取PimMode配置
mode = pim.PimRetrieveRouter(PimMode="PimMode")

# 获取多个配置
config = pim.PimRetrieveRouter(
    TesterIp="TesterIp",
    PimRole="PimRole",
    DrPriority="DrPriority"
)
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 3. PimCreateGroupPool

**方法功能**: 创建组播组地址池

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupName | str | ✅ | Group的名称标识 | - |
| GroupType | str | ⚪ | Group类型: STARG/SG/STARSTARRP | STARG |
| RpIp | str | ⚪ | GroupType为STARG或STARSTARRP时的RP地址 | 192.0.0.1 |
| GroupIpStart | str | ✅ | Group IP地址起始值 | - |
| GroupIpStep | int | ⚪ | Group IP地址步长值 | 1 |
| GroupCnt | int | ⚪ | Group数目 | 1 |
| EnablingPruning | bool | ⚪ | SG时是否在(*,G)中加入Prune Source | FALSE |
| SrcIpAddr | str | ⚪ | SG时的源地址 | 192.0.1.1 |
| SrcIpAddrPrefix | int | ⚪ | SG时的源地址前缀长度 | 24 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 创建(*,G)组
pim.PimCreateGroupPool(
    GroupName="group1",
    GroupType="STARG",
    GroupIpStart="224.1.1.1",
    GroupIpStep=1,
    GroupCnt=100,
    RpIp="192.0.0.1"
)

# 创建(S,G)组
pim.PimCreateGroupPool(
    GroupName="group2",
    GroupType="SG",
    GroupIpStart="224.2.1.1",
    GroupIpStep=1,
    GroupCnt=50,
    SrcIpAddr="192.0.1.1",
    SrcIpAddrPrefix=24,
    EnablingPruning=True
)

# 创建(*,G,RP)组
pim.PimCreateGroupPool(
    GroupName="group3",
    GroupType="STARSTARRP",
    GroupIpStart="225.1.1.1",
    GroupIpStep=1,
    GroupCnt=200,
    RpIp="192.0.0.1"
)

# SSM组(232.0.0.0/8)
pim.PimCreateGroupPool(
    GroupName="ssm_group",
    GroupType="SG",
    GroupIpStart="232.1.1.1",
    GroupIpStep=1,
    GroupCnt=1000,
    SrcIpAddr="192.0.1.1"
)
```

**作者**: wanglin 43730
**日期**: 2025-05-14

---

### 4. PimSetGroupPool

**方法功能**: 修改组播组地址池

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupName | str | ✅ | Group的名称标识 | - |
| GroupType | str | ⚪ | Group类型: STARG/SG/STARSTARRP | STARG |
| RpIp | str | ⚪ | RP地址 | 192.0.0.1 |
| GroupIpStart | str | ✅ | Group IP地址起始值 | - |
| GroupIpStep | int | ⚪ | Group IP地址步长值 | 1 |
| GroupCnt | int | ⚪ | Group数目 | 1 |
| EnablingPruning | bool | ⚪ | 是否加入Prune Source | FALSE |
| SrcIpAddr | str | ⚪ | 源地址 | 192.0.1.1 |
| SrcIpAddrPrefix | int | ⚪ | 源地址前缀长度 | 24 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 修改组播组
pim.PimSetGroupPool(
    GroupName="test",
    GroupIpStart="225.0.0.1",
    GroupIpStep=1,
    GroupCnt=5,
    EnablingPruning=True
)

# 修改RP地址
pim.PimSetGroupPool(
    GroupName="group1",
    GroupType="STARG",
    RpIp="192.0.0.2"
)
```

**作者**: wanglin 43730
**日期**: 2025-05-14

---

### 5. PimDeleteGroupPool

**方法功能**: 删除组播组地址池

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupName | str | ⚪ | Group的名称标识,不指定则删除所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 删除指定组
pim.PimDeleteGroupPool(GroupName="group1")

# 删除所有组
pim.PimDeleteGroupPool()
```

**作者**: wanglin 43730
**日期**: 2025-05-14

---

### 6. PimRetrievePimGroup

**方法功能**: 获取组播组统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| NumNeighbors | str | ⚪ | PIM Router的邻居个数 | - |
| RcvAsserts | str | ⚪ | 收到的Assert报文个数 | - |
| RcvBootstraps | str | ⚪ | 收到的Bootstrap报文个数 | - |
| RcvCandRPAdvertisements | str | ⚪ | 收到的CandRPAdvertisement报文个数 | - |
| RcvGroupGs | str | ⚪ | 收到的(*,G)个数 | - |
| RcvGroupRPs | str | ⚪ | 收到的(*,RP)个数 | - |
| RcvGroupSGRPTs | str | ⚪ | 收到的(S,G,rpt)个数 | - |
| RcvGroupSGs | str | ⚪ | 收到的(S,G)个数 | - |
| RcvHellos | str | ⚪ | 收到的Hello报文个数 | - |
| RcvJoinsPrunes | str | ⚪ | 收到的join/prune报文个数 | - |
| RcvRegs | str | ⚪ | 收到的register报文个数 | - |
| RcvRegStops | str | ⚪ | 收到的register stop报文个数 | - |
| SentAsserts | str | ⚪ | 发送的Assert报文个数 | - |
| SentBootstraps | str | ⚪ | 发送的Bootstrap报文个数 | - |
| SendCandRPAdvertisements | str | ⚪ | 发送的CandRPAdvertisement报文个数 | - |
| SentGroupGs | str | ⚪ | 发送的(*,G)个数 | - |
| SentGroupRPs | str | ⚪ | 发送的(*,RP)个数 | - |
| SentGroupSGRPs | str | ⚪ | 发送的(S,G,rpt)个数 | - |
| SentGroupSGs | str | ⚪ | 发送的(S,G)个数 | - |
| SentHellos | str | ⚪ | 发送的Hello报文个数 | - |
| SentJoinPrunes | str | ⚪ | 发送的join/prune报文个数 | - |
| SentRegs | str | ⚪ | 发送的register报文个数 | - |
| SentRegStops | str | ⚪ | 发送的register stop报文个数 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 获取邻居数量
neighbors = pim.PimRetrievePimGroup(NumNeighbors="NumNeighbors")

# 获取Hello报文统计
sent_hellos = pim.PimRetrievePimGroup(SentHellos="SentHellos")
rcvd_hellos = pim.PimRetrievePimGroup(RcvHellos="RcvHellos")

# 获取Join/Prune统计
sent_jp = pim.PimRetrievePimGroup(SentJoinPrunes="SentJoinPrunes")
rcvd_jp = pim.PimRetrievePimGroup(RcvJoinsPrunes="RcvJoinsPrunes")
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 7. PimCreateRpMap

**方法功能**: 创建RP映射

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RpMapName | str | ✅ | RP Map的名称标识 | - |
| GroupName | str | ✅ | 相关的Group名称标识 | - |
| RpHoldTime | int | ⚪ | RP Map的超时值 | 150 |
| RpIp | str | ⚪ | RP的IP地址 | 192.0.0.1 |
| RpPriority | int | ⚪ | RP的优先级 | 0 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 创建RP映射
pim.PimCreateRpMap(
    RpMapName="rpmap1",
    GroupName="test",
    RpIp="192.0.0.1",
    RpPriority=100,
    RpHoldTime=150
)

# 创建多个RP映射
pim.PimCreateRpMap(
    RpMapName="rpmap2",
    GroupName="group1",
    RpIp="192.0.0.2",
    RpPriority=200
)
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 8. PimSetRpMap

**方法功能**: 修改RP映射

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RpMapName | str | ✅ | RP Map的名称标识 | - |
| GroupName | str | ✅ | 相关的Group名称标识 | - |
| RpHoldTime | int | ⚪ | RP Map的超时值 | 150 |
| RpIp | str | ⚪ | RP的IP地址 | 192.0.0.1 |
| RpPriority | int | ⚪ | RP的优先级 | 0 |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 修改RP地址
pim.PimSetRpMap(
    RpMapName="group1",
    GroupName="test",
    RpIp="192.0.0.10"
)

# 修改RP优先级
pim.PimSetRpMap(
    RpMapName="group1",
    GroupName="test",
    RpPriority=255
)
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 9. PimDeleteRpMap

**方法功能**: 删除RP映射

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RpMapName | str | ⚪ | RP Map的名称标识,不指定则删除所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 删除指定RP映射
pim.PimDeleteRpMap(RpMapName="group1")

# 删除所有RP映射
pim.PimDeleteRpMap()
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 10. PimEnable

**方法功能**: 使能PIM Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 使能PIM Router
pim.PimEnable()

# 仅配置不下发
pim.PimEnable(ApplyFlag=False)
```

**作者**: wanglin 43730
**日期**: 2025-05-14

---

### 11. PimDisable

**方法功能**: 去使能PIM Router

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 去使能PIM Router
pim.PimDisable()
```

**作者**: wanglin 43730
**日期**: 2025-05-14

---

### 12. PimSendJoin

**方法功能**: 发送Join报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | str | ⚪ | 组播组的名称标识,不指定则发送所有组 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 发送所有组的Join
pim.PimSendJoin()

# 发送指定组的Join
pim.PimSendJoin(GroupPoolList="group1")
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 13. PimStopJoin

**方法功能**: 发送Stop Join报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | str | ⚪ | 组播组的名称标识 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止所有Join
pim.PimStopJoin()

# 停止指定组的Join
pim.PimStopJoin(GroupPoolList="group1")
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 14. PimStartHello

**方法功能**: 启动Hello报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | str | ⚪ | 组播组的名称标识 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动Hello
pim.PimStartHello()
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 15. PimStopHello

**方法功能**: 停止Hello报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | str | ⚪ | 组播组的名称标识 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止Hello
pim.PimStopHello()
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 16. PimResumeHello

**方法功能**: 恢复Hello报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | str | ⚪ | 组播组的名称标识 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 恢复Hello
pim.PimResumeHello()
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 17. PimResumeJoin

**方法功能**: 恢复Join报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | str | ⚪ | 组播组的名称标识 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 恢复Join
pim.PimResumeJoin()
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 18. PimSendRegister

**方法功能**: 发送Register报文

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 发送Register
pim.PimSendRegister()
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 19. PimStopRegister

**方法功能**: 停止Register报文(发送stop_null_register)

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止Register
pim.PimStopRegister()
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 20. PimSendPrune

**方法功能**: 发送Prune报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | str | ⚪ | 组播组的名称标识,不指定则剪枝所有组 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 剪枝所有组
pim.PimSendPrune()

# 剪枝指定组
pim.PimSendPrune(GroupPoolList="group1")
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

### 21. PimRetrieveRouterStats

**方法功能**: 获取Router统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| NumNeighbors | str | ⚪ | PIM Router的邻居个数 | - |
| RcvAsserts | str | ⚪ | 收到的Assert报文个数 | - |
| RcvBootstraps | str | ⚪ | 收到的Bootstrap报文个数 | - |
| RcvCandRPAdvertisements | str | ⚪ | 收到的CandRPAdvertisement报文个数 | - |
| RcvGroupGs | str | ⚪ | 收到的(*,G)个数 | - |
| RcvGroupRPs | str | ⚪ | 收到的(*,RP)个数 | - |
| RcvGroupSGRPTs | str | ⚪ | 收到的(S,G,rpt)个数 | - |
| RcvGroupSGs | str | ⚪ | 收到的(S,G)个数 | - |
| RcvHellos | str | ⚪ | 收到的Hello报文个数 | - |
| RcvJoinsPrunes | str | ⚪ | 收到的join/prune报文个数 | - |
| RcvRegs | str | ⚪ | 收到的register报文个数 | - |
| RcvRegStops | str | ⚪ | 收到的register stop报文个数 | - |
| SentAsserts | str | ⚪ | 发送的Assert报文个数 | - |
| SentBootstraps | str | ⚪ | 发送的Bootstrap报文个数 | - |
| SendCandRPAdvertisements | str | ⚪ | 发送的CandRPAdvertisement报文个数 | - |
| SentGroupGs | str | ⚪ | 发送的(*,G)个数 | - |
| SentGroupRPs | str | ⚪ | 发送的(*,RP)个数 | - |
| SentGroupSGRPs | str | ⚪ | 发送的(S,G,rpt)个数 | - |
| SentGroupSGs | str | ⚪ | 发送的(S,G)个数 | - |
| SentHellos | str | ⚪ | 发送的Hello报文个数 | - |
| SentJoinPrunes | str | ⚪ | 发送的join/prune报文个数 | - |
| SentRegs | str | ⚪ | 发送的register报文个数 | - |
| SentRegStops | str | ⚪ | 发送的register stop报文个数 | - |

**出口参数**: 成功返回获取值列表,失败返回False

**Python示例**:
```python
# 获取发送的register stop统计
sent_reg_stops = pim.PimRetrieveRouterStats(SentRegStops="SentRegStops")

# 获取邻居数
neighbors = pim.PimRetrieveRouterStats(NumNeighbors="NumNeighbors")

# 获取Bootstrap统计
sent_bsm = pim.PimRetrieveRouterStats(SentBootstraps="SentBootstraps")
rcvd_bsm = pim.PimRetrieveRouterStats(RcvBootstraps="RcvBootstraps")
```

**作者**: wanglin 43730
**日期**: 2025-05-15

---

## 使用说明

### PIM协议概述

PIM(Protocol Independent Multicast)是一种与单播路由协议无关的组播路由协议。

#### PIM模式对比

| 特性 | PIM-SM | PIM-SSM |
|-----|--------|--------|
| 组地址范围 | 224.0.0.0/4 | 232.0.0.0/8 |
| RP需求 | 需要RP | 不需要RP |
| 共享树 | (*,G) | 不使用 |
| 源特定树 | (S,G) | 仅(S,G) |
| 组播源 | 任意源 | 指定源 |

### PIM角色

| 角色 | 全称 | 功能 |
|-----|------|------|
| RemoteRP | Remote Rendezvous Point | 远程RP |
| CBSR | Candidate BSR | 候选BSR |
| CRP | Candidate RP | 候选RP |

### 基本使用流程

1. **创建PIM Router**: 通过Port.CreatePimRouter()创建
2. **配置PIM参数**: 使用PimSetSession配置PIM Router
3. **创建组播组**: 使用PimCreateGroupPool创建组播组
4. **创建RP映射**: 使用PimCreateRpMap创建RP映射(可选)
5. **使能PIM**: 使用PimEnable()使能PIM Router
6. **控制报文发送**: 使用PimSendJoin/PimSendPrune等控制报文

### 典型应用场景

```python
# 场景1: PIM-SM基本配置
# 1. 配置PIM Router
pim.PimSetSession(
    TesterIp="192.85.0.12",
    PimMode="SM",
    PimRole="RemoteRP",
    DrPriority=100
)

# 2. 创建(*,G)组
pim.PimCreateGroupPool(
    GroupName="group1",
    GroupType="STARG",
    GroupIpStart="224.1.1.1",
    GroupIpStep=1,
    GroupCnt=100,
    RpIp="192.0.0.1"
)

# 3. 使能PIM
pim.PimEnable()

# 场景2: PIM-SSM配置
# 1. 配置PIM Router
pim.PimSetSession(
    TesterIp="192.85.0.12",
    PimMode="SSM",
    PimRole="RemoteRP"
)

# 2. 创建(S,G)组(232.0.0.0/8)
pim.PimCreateGroupPool(
    GroupName="ssm_group",
    GroupType="SG",
    GroupIpStart="232.1.1.1",
    GroupIpStep=1,
    GroupCnt=1000,
    SrcIpAddr="192.0.1.1",
    SrcIpAddrPrefix=24
)

# 3. 使能PIM
pim.PimEnable()

# 场景3: BSR/CRP配置
# 1. 配置BSR
pim1.PimSetSession(
    TesterIp="192.85.0.12",
    PimMode="SM",
    PimRole="CBSR",
    BsrPriority=10,
    BSMInterval=60
)
pim1.PimEnable()

# 2. 配置CRP
pim2.PimSetSession(
    TesterIp="192.85.0.13",
    PimMode="SM",
    PimRole="CRP",
    CrpRpAddr="192.85.0.13",
    CrpBsrAddr="192.85.0.12",
    CrpRpPriority=100,
    CrpGroups="224.0.0.0/4"
)
pim2.PimEnable()

# 场景4: Join/Prune控制
# 1. 发送Join
pim.PimSendJoin(GroupPoolList="group1")

# 2. 等待一段时间
time.sleep(60)

# 3. 发送Prune
pim.PimSendPrune(GroupPoolList="group1")

# 场景5: Hello控制
# 1. 停止Hello
pim.PimStopHello()

# 2. 等待一段时间
time.sleep(30)

# 3. 恢复Hello
pim.PimResumeHello()

# 场景6: Register控制(用于源DR)
# 1. 发送Register
pim.PimSendRegister()

# 2. 停止Register
pim.PimStopRegister()
```

### Group类型说明

PIM支持三种Group类型:

```python
# 1. (*,G) - 共享树
pim.PimCreateGroupPool(
    GroupName="starg",
    GroupType="STARG",
    GroupIpStart="224.1.1.1",
    GroupCnt=100,
    RpIp="192.0.0.1"
)

# 2. (S,G) - 源特定树
pim.PimCreateGroupPool(
    GroupName="sg",
    GroupType="SG",
    GroupIpStart="224.2.1.1",
    GroupCnt=50,
    SrcIpAddr="192.0.1.1",
    SrcIpAddrPrefix=24,
    EnablingPruning=True
)

# 3. (*,G,RP) - 带RP的共享树
pim.PimCreateGroupPool(
    GroupName="starrp",
    GroupType="STARSTARRP",
    GroupIpStart="224.3.1.1",
    GroupCnt=200,
    RpIp="192.0.0.1"
)
```

### RP映射配置

RP映射用于指定组播组的RP:

```python
# 创建RP映射
pim.PimCreateRpMap(
    RpMapName="rpmap1",
    GroupName="group1",
    RpIp="192.0.0.1",
    RpPriority=100,
    RpHoldTime=150
)

# 修改RP优先级
pim.PimSetRpMap(
    RpMapName="rpmap1",
    GroupName="group1",
    RpPriority=200
)
```

### BSR机制

BSR(Bootstrap Router)用于在PIM-SM网络中自动发现RP:

```python
# 配置BSR
pim.PimSetSession(
    TesterIp="192.85.0.12",
    PimMode="SM",
    PimRole="CBSR",
    BsrPriority=10,
    BSMInterval=60
)

# 配置CRP
pim.PimSetSession(
    TesterIp="192.85.0.13",
    PimMode="SM",
    PimRole="CRP",
    CrpRpAddr="192.85.0.13",
    CrpBsrAddr="192.85.0.12",
    CrpRpPriority=100,
    CrpGroups="224.0.0.0/4"
)
```

### DR优先级

DR(Designated Router)优先级用于选举DR:

```python
# 设置DR优先级
pim.PimSetSession(
    TesterIp="192.85.0.12",
    DrPriority=100  # 优先级越高越可能成为DR
)
```

### Hello参数

Hello报文用于邻居发现:

```python
# 配置Hello参数
pim.PimSetSession(
    TesterIp="192.85.0.12",
    HelloInterval=30,      # Hello间隔
    HelloHoldTime=105,     # Hello超时时间
    GenIdMode="FIXED"      # Generation ID模式
)
```

### Join/Prune参数

Join/Prune报文用于组播树的建立和维护:

```python
# 配置Join/Prune参数
pim.PimSetSession(
    TesterIp="192.85.0.12",
    JoinPruneInterval=60,   # Join/Prune间隔
    JoinPruneRate=100,      # Join/Prune速率
    JoinPruneHoldTime=210   # Join/Prune超时时间
)
```

---

## 注意事项

1. **PimMode**: 必须明确指定PIM模式(SM/SSM)
2. **PimRole**: 根据网络角色选择正确的角色(RemoteRP/CBSR/CRP)
3. **GroupName**: 组播组名称必须唯一
4. **RpIp**: STARG和STARSTARRP类型必须指定RpIp
5. **GroupIpStep**: 地址步长必须合理设置
6. **SSM地址范围**: SSM使用232.0.0.0/8地址范围
7. **BSR配置**: CBSR和CRP必须配合使用
8. **DrPriority**: DR优先级越高越可能成为DR
9. **HelloHoldTime**: 通常设置为HelloInterval的3.5倍
10. **JoinPruneHoldTime**: 通常设置为JoinPruneInterval的3.5倍
11. **ApplyFlag**: PimEnable和PimDisable支持ApplyFlag参数
12. **GroupPoolList**: 不指定则对所有组播组生效
13. **CRP Groups**: CrpGroups使用CIDR格式(如224.0.0.0/4)

---

## PIM报文类型

| 报文类型 | 功能 | 方向 |
|---------|------|------|
| Hello | 邻居发现 | All-PIM-Routers |
| Register | 源DR向RP注册 | 单播到RP |
| Register-Stop | RP停止注册 | 单播到源DR |
| Join/Prune | 加入/剪枝组播树 | 上游邻居 |
| Bootstrap | BSR向全网通告RP信息 | All-PIM-Routers |
| Assert | 断言选举 | 特定LAN上的PIM路由器 |
| Candidate-RP-Advertisement | CRP向BSR通告 | 单播到BSR |

---

## PIM-SM vs PIM-SSM

| 特性 | PIM-SM | PIM-SSM |
|-----|--------|--------|
| 组地址 | 224.0.0.0/4 | 232.0.0.0/8 |
| RP | 必需 | 不需要 |
| 共享树 | (*,G) | 不使用 |
| 源树 | (S,G) | 仅(S,G) |
| 初始路径 | 通过RP | 直接到源 |
| 复杂度 | 高 | 低 |
| 适用场景 | 任意源 | 特定源 |

---

## 常见问题排查

1. **组播组无法加入**:
   - 检查PimMode配置
   - 验证GroupType是否正确
   - 确认RpIp配置

2. **BSR选举失败**:
   - 检查BsrPriority配置
   - 确认BSMInterval设置
   - 验证网络连通性

3. **Join/Prune失败**:
   - 确认上游邻居存在
   - 检查GroupPoolList参数
   - 验证组播组状态

4. **DR选举异常**:
   - 检查DrPriority配置
   - 确认Hello报文正常
   - 验证接口地址配置

5. **Register失败**:
   - 确认RP地址可达
   - 检查RP配置
   - 验证源DR配置

---

**文档版本**: 1.0
**最后更新**: 2025-05-15
**维护人员**: wanglin(43730)
