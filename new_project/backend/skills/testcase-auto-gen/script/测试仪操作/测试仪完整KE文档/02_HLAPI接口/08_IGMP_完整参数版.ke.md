---
tags: [test-automation, testmaster, hlapi, igmp]
keywords: [IGMP, igmphost, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.igmp.igmphost
category: HLAPI接口
source: 测试仪源文档
---

# IGMP (igmphost) 完整参数文档

## 类概述

**类名**: `testmaster.hlapi.igmp.igmphost`
**基类**: `STMAutoNode`
**描述**: IGMP主机类,用于模拟IGMPv1/v2/v3主机行为,包括组播加入、离开、统计等功能

## 方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | SetSession | 配置IGMP Host属性 |
| 2 | Enable | 使能IGMP Host会话 |
| 3 | Disable | 停止IGMP Host会话 |
| 4 | CreateGroupPool | 创建IGMP组播组 |
| 5 | SetGroupPool | 配置IGMP组播组属性 |
| 6 | DeleteGroupPool | 删除IGMP组播组 |
| 7 | SendReport | 发送IGMP Join报文 |
| 8 | ResendReport | 重新发送IGMP Join报文 |
| 9 | SendLeave | 发送IGMP Leave报文 |
| 10 | RetrieveRouterStats | 获取IGMP统计信息 |

---

## 方法详细说明

### 1. SetSession

**方法功能**: 配置IGMP Host属性

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| SrcMac | str | ✅ | 源MAC地址,多个Host时按步长递增 | - |
| SrcMacStep | str | ⚪ | MAC地址变化步长 | - |
| Ipv4Addr | str | ✅ | Host起始IPv4地址 | - |
| Ipv4AddrGateway | str | ⚪ | 网关IPv4地址 | - |
| Ipv4AddrPrefixLen | int | ⚪ | IPv4地址前缀长度(1-32) | 24 |
| Count | int | ⚪ | Host IP/MAC地址个数 | 1 |
| Increase | int | ⚪ | IP地址增幅 | 1 |
| ProtocolType | str | ⚪ | IGMP版本: igmpv1/igmpv2/igmpv3 | igmpv2 |
| SendGroupRate | str | ⚪ | 发送组播协议报文速率(fps) | 线速 |
| Active | bool | ⚪ | IGMP Host会话是否激活 | True |
| V1RouterPresentTimeout | int | ⚪ | 收到Query与发送Report的时间间隔(毫秒) | 400 |
| ForceRobustJoin | bool | ⚪ | 第一个IGMPv1/v2 host加入时是否连续发送2个 | False |
| ForceLeave | bool | ⚪ | IGMPv2 Host离开时是否发送Leave报文 | False |
| UnsolicitedReportInterval | int | ⚪ | 发送Unsolicited Report的时间间隔(秒) | 10 |
| InsertCheckSumErrors | bool | ⚪ | 是否在报文中插入Checksum错误 | False |
| InsertLengthErrors | bool | ⚪ | 是否在报文中插入Length错误 | False |
| Ipv4DontFragment | bool | ⚪ | 报文大于MTU时是否分片 | False |
| VlanType1 | str | ⚪ | 一层VLAN类型: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId1 | int | ⚪ | 一层VLAN ID | - |
| VlanIdModifier1 | int | ⚪ | 一层VLAN ID变化步长 | - |
| VlanPriority1 | int | ⚪ | 一层VLAN优先级 | - |
| VlanType2 | str | ⚪ | 二层VLAN类型: 0x8100, 0x9100, 0x88A8, 0x9200 | - |
| VlanId2 | int | ⚪ | 二层VLAN ID | - |
| VlanIdModifier2 | int | ⚪ | 二层VLAN ID变化步长 | - |
| VlanPriority2 | int | ⚪ | 二层VLAN优先级 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmproute1.SetSession(
    ProtocolType="IGMPv2",
    SrcMac="00:01:00:01:00:01",
    Ipv4Addr="192.168.1.1",
    Count=10
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-27

---

### 2. Enable

**方法功能**: 使能IGMP Host会话

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmproute1.Enable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 3. Disable

**方法功能**: 停止IGMP Host会话

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmproute1.Disable()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

### 4. CreateGroupPool

**方法功能**: 创建IGMP组播组

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolName | str | ✅ | IGMP Group名称(唯一) | - |
| StartIP | str | ✅ | 组播组起始IP地址 | - |
| PrefixLen | int | ⚪ | IP地址前缀长度(5-32) | - |
| GroupCnt | int | ⚪ | 组播组个数 | - |
| GroupIncrement | int | ⚪ | 组播组IP地址增幅 | - |
| FilterMode | str | ⚪ | IGMPv3源过滤模式: Include/Exclude | - |
| SrcStartIP | str | ⚪ | 起始源IP地址(IGMPv3) | - |
| SrcCnt | int | ⚪ | 源地址个数(IGMPv3) | - |
| SrcIncrement | int | ⚪ | 源IP地址增幅(IGMPv3) | - |
| SrcPrefixLen | int | ⚪ | 源IP地址前缀长度(1-32) | - |
| DeviceGroupMapping | str | ⚪ | 设备组映射: many-to-many/one-to-one/round-robin | many-to-many |
| FilteredSourcesType | str | ⚪ | 过滤源类型: none/use-existing-device/custom-range | none |
| SpecificSourceAsList | bool | ⚪ | 是否使用特定源列表 | False |
| SpecificSourceList | list | ⚪ | 特定源列表(SpecificSourceAsList=True时) | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# IGMPv2/IGMPv1组
igmproute1.CreateGroupPool(
    GroupPoolName="group1",
    StartIP="225.0.0.2"
)

# IGMPv3 Include模式
igmproute1.CreateGroupPool(
    GroupPoolName="group2",
    StartIP="225.0.1.1",
    FilterMode="Include",
    SrcStartIP="192.168.1.100",
    SrcCnt=10
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-22

---

### 5. SetGroupPool

**方法功能**: 配置IGMP组播组属性

**入口参数**: 与CreateGroupPool相同,额外支持:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| Active | bool | ⚪ | 是否激活组 | True |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmproute1.SetGroupPool(
    GroupPoolName="group1",
    StartIP="225.0.0.2",
    Active=True
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-22

---

### 6. DeleteGroupPool

**方法功能**: 删除IGMP组播组

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | list | ⚪ | IGMP Group名称列表,不指定则删除所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 删除指定组
igmproute1.DeleteGroupPool(GroupPoolList=["group1", "group2"])

# 删除所有组
igmproute1.DeleteGroupPool()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-26

---

### 7. SendReport

**方法功能**: 发送IGMP Join(组播加入)报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| ApplyFlag | bool | ⚪ | 是否下发配置 | True |
| GroupPoolList | list | ⚪ | IGMP Group名称列表,不指定默认所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 加入指定组
igmproute1.SendReport(GroupPoolList=["group1", "group2"])

# 加入所有组
igmproute1.SendReport()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 8. ResendReport

**方法功能**: 重新发送IGMP Join报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | list | ⚪ | IGMP Group名称列表,不指定默认所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
igmproute1.ResendReport(GroupPoolList=["group1", "group2"])
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 9. SendLeave

**方法功能**: 发送IGMP Leave(组播离开)报文

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| GroupPoolList | list | ⚪ | IGMP Group名称列表,不指定默认所有 | - |

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 离开指定组
igmproute1.SendLeave(GroupPoolList=["group1", "group2"])

# 离开所有组
igmproute1.SendLeave()
```

**作者**: zhouyuanhui 24755
**日期**: 2022-07-19

---

### 10. RetrieveRouterStats

**方法功能**: 获取IGMP Host统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| RxFrameCount | str | ⚪ | 接收的IGMP报文数 | - |
| RxIgmpLengthErrorCount | str | ⚪ | 接收的IGMP长度错误报文数(暂不支持) | - |
| RxUnknownTypeCount | str | ⚪ | 接收的未知类型报文数(暂不支持) | - |
| TxFrameCount | str | ⚪ | 发送的IGMP报文数 | - |

**出口参数**: 成功返回获取值,失败返回False

**Python示例**:
```python
stats = igmproute1.RetrieveRouterStats(
    RxFrameCount="RxFrameCount",
    TxFrameCount="TxFrameCount"
)
```

**作者**: zhouyuanhui 24755
**日期**: 2022-06-30

---

## 使用说明

### IGMP版本

支持三种IGMP版本:

1. **IGMPv1**: 简单组播,无Leave报文
2. **IGMPv2**: 支持Leave报文,最常用
3. **IGMPv3**: 支持源特定组播(SSM)

### 基本使用流程

1. **创建IGMP Host**: 通过Port.CreateRouter()创建IGMP Host对象
2. **配置参数**: 使用SetSession配置IGMP参数
3. **创建组播组**: 使用CreateGroupPool创建组播组
4. **使能Host**: 使用Enable()使能IGMP Host
5. **加入组播**: 使用SendReport()发送Join报文
6. **离开组播**: 使用SendLeave()发送Leave报文

### IGMPv3源过滤模式

IGMPv3支持两种源过滤模式:

```python
# Include模式: 仅接收指定源的组播
igmproute1.CreateGroupPool(
    GroupPoolName="include_group",
    StartIP="225.0.1.1",
    FilterMode="Include",
    SrcStartIP="192.168.1.100",
    SrcCnt=10
)

# Exclude模式: 接收除指定源外的所有源的组播
igmproute1.CreateGroupPool(
    GroupPoolName="exclude_group",
    StartIP="225.0.2.1",
    FilterMode="Exclude",
    SrcStartIP="192.168.1.200",
    SrcCnt=5
)
```

### 设备组映射模式

DeviceGroupMapping控制Host与Group的映射关系:

```python
# many-to-many: 每个Host加入所有Group(默认)
igmproute1.CreateGroupPool(
    GroupPoolName="group1",
    StartIP="225.0.0.1",
    DeviceGroupMapping="many-to-many"
)

# one-to-one: 第1个Host加入第1个Group,第2个Host加入第2个Group...
igmproute1.CreateGroupPool(
    GroupPoolName="group1",
    StartIP="225.0.0.1",
    DeviceGroupMapping="one-to-one"
)

# round-robin: Host轮流加入Group
igmproute1.CreateGroupPool(
    GroupPoolName="group1",
    StartIP="225.0.0.1",
    DeviceGroupMapping="round-robin"
)
```

### VLAN支持

IGMP支持单层和双层VLAN标签:

```python
igmproute1.SetSession(
    ProtocolType="IGMPv2",
    SrcMac="00:01:00:01:00:01",
    Ipv4Addr="192.168.1.1",
    VlanType1="0x8100",
    VlanId1=100,
    VlanIdModifier1=1,
    VlanType2="0x88A8",
    VlanId2=200,
    VlanIdModifier2=1
)
```

### 报文错误注入

用于测试设备对错误报文的处理能力:

```python
igmproute1.SetSession(
    ProtocolType="IGMPv2",
    InsertCheckSumErrors=True,  # 插入校验和错误
    InsertLengthErrors=True,  # 插入长度错误
    Ipv4DontFragment=True  # 禁止分片
)
```

---

## 注意事项

1. **ProtocolType**: 必须明确指定IGMP版本,不区分大小写
2. **组播组IP地址**: 必须使用D类地址(224.0.0.0-239.255.255.255)
3. **GroupPoolName**: 在同一IGMP Host内必须唯一
4. **FilterMode**: 仅IGMPv3支持,IGMPv1/v2会忽略此参数
5. **ForceLeave**: 仅IGMPv2有效,IGMPv1不支持Leave报文
6. **UnsolicitedReportInterval**: 范围0-604800秒(7天)
7. **SendGroupRate**: 控制组播协议报文发送速率
8. **SrcMacStep**: MAC地址从最后一位开始递增
9. **ApplyFlag**: Enable和Disable支持ApplyFlag参数
10. **GroupPoolList**: 可以为单个Group名称字符串或Group名称列表

---

## IGMP版本对比

| 特性 | IGMPv1 | IGMPv2 | IGMPv3 |
|-----|-------|-------|-------|
| Query类型 | General Query | General/Specific Query | General/Group-Specific/Group-Source Query |
| Leave报文 | 不支持 | 支持 | 支持 |
| 源过滤 | 不支持 | 不支持 | 支持(Include/Exclude) |
| 最大响应时间 | 固定 | 可配置 | 可配置 |
| 组地址 | 224.0.0.1 | 所有组地址 | 所有组地址 |
| 兼容性 | 早期协议 | 最常用 | 新特性 |

---

## 常见组播地址范围

| 地址范围 | 用途 |
|---------|------|
| 224.0.0.0-224.0.0.255 | 本地网络组(不转发) |
| 224.0.1.0-224.0.1.255 | 互联网组播 |
| 232.0.0.0-232.255.255.255 | SSM(源特定组播) |
| 239.0.0.0-239.255.255.255 | 管理范围组播 |

---

**文档版本**: 1.0
**最后更新**: 2022-07-26
**维护人员**: zhouyuanhui(24755)
