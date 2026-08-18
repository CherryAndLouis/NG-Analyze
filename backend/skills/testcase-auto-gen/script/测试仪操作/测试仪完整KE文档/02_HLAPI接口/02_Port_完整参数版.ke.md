---
tags: [test-automation, testmaster, hlapi, port]
keywords: [Port, CSTMPort, TestMaster, HLAPI, 端口]
priority: high
module: testmaster.CSTMPort
category: HLAPI接口
source: 测试仪源文档
---

# Port (CSTMPort) 完整参数文档

## 类概述

**类名**: `testmaster.CSTMPort`

**说明**: TestMaster测试仪器端口类，包含L23流量创建、HLAPI中与port端口相关的device和stream创建

**基类**: `Port`

---

## 方法列表

| 序号 | 方法名 | 功能描述 | 参数数量 |
|:---:|:---|:---|:---:|
| 1 | GetLoadedDevices | 查询端口下的device信息 | 1 |
| 2 | GetLoadedStreams | 查询端口下的stream信息 | 1 |
| 3 | CreateRouter | 创建指定类型的Router | 8 |
| 4 | CreateHost | 创建端口下的主机对象 | 29 |
| 5 | CreateAccessHost | 创建端口下的接入主机对象 | 8 |
| 6 | StartRouter | 开启指定的Router | 2 |
| 7 | StopRouter | 关闭指定的Router | 3 |
| 8 | DestroyHost | 销毁端口下的host对象 | 2 |
| 9 | DestroyRouter | 销毁指定的Router对象 | 2 |
| 10 | CreateTraffic | 创建流量发送引擎对象 | 1 |
| 11 | StartArpd | 使能ARP/ND地址解析 | 3 |
| 12 | StartTraffic | 启动当前端口上的数据流发送 | 5 |
| 13 | StopTraffic | 停止当前端口上的数据流发送 | 2 |
| 14 | CreateStaEngine | 创建统计分析类对象 | 2 |
| 15 | CreateFilter | 创建过滤器对象 | 3 |
| 16 | DestroyFilter | 销毁指定的过滤器对象 | 1 |
| 17 | DestroyTraffic | 删除流量发送引擎对象 | 1 |
| 18 | CreateSubInt | 创建子接口 | 1 |
| 19 | ConfigArpEntry | 创建ARP主机 | 13 |
| 20 | DeleteArpEntry | 删除ARP主机 | 1 |
| 21 | DestroySubInt | 销毁子接口对象 | 2 |
| 22 | StartLinkFaultSignalling | 开始发送Link Fault Signal | 2 |
| 23 | StopLinkFaultSignalling | 停止发送Link Fault Signal | 0 |

---

## 方法详细说明

### 1. GetLoadedDevices

**功能**: 查询端口下的device信息

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| detail | bool | ⚪ 可选 | 是否获取device的具体信息 | False |

**返回值**: 列表类型，列表的数据为字典类型

**Python示例**:
```python
# 获取基本信息
devices = PORT1.GetLoadedDevices()

# 获取详细信息
devices = PORT1.GetLoadedDevices(detail=True)
```

---

### 2. GetLoadedStreams

**功能**: 查询端口下的stream信息

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| detail | bool | ⚪ 可选 | 是否获取stream的具体信息 | False |

**返回值**: 列表类型，列表的数据为字典类型

**Python示例**:
```python
# 获取基本信息
streams = PORT1.GetLoadedStreams()

# 获取详细信息
streams = PORT1.GetLoadedStreams(detail=True)
```

---

### 3. CreateRouter

**功能**: 创建指定类型的Router，并配置其RouterId

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| RouterType | str | ✅ 必选 | Router类型 | 未指定 |
| RouterName | str | ✅ 必选 | Router名称标识 | 未指定 |
| RouterId | str | ✅ 必选 | Router的RouterId | 未指定 |
| HostName | str | ⚪ 可选 | Router的名称标识，当HostName存在时，保存的各类值用HostName | 未指定 |
| FlagPing | bool | ⚪ 可选 | 是否使能Ping的标志 | False |
| Bfd_enable | bool | ⚪ 可选 | 是否使能设备的Bfd检查功能 | False |
| DeviceBlockType | str | ⚪ 可选 | 协议的device的ip类型：ipv4、ipv6、both/ipv4v6 | 未指定 |
| RelatedRouter | str | ⚪ 可选 | 关联Router | '' |

**返回值**: 成功返回创建的router对象,失败返回False

**Python示例**:
```python
router = PORT1.CreateRouter(
    RouterType='RipRouter',
    RouterName='router1',
    RouterId='3.3.3.3'
)
```

---

### 4. CreateHost

**功能**: 创建端口下的主机对象,并初始化相应的端口配置信息

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| HostName | str | ✅ 必选 | 主机对象名称 | 未指定 |
| count | int | ⚪ 可选 | 主机个数 | 1 |
| IpVersion | str | ⚪ 可选 | IP的版本 | ipv4 |
| HostType | str | ⚪ 可选 | 服务器类型 | normal |
| Ipv4Addr | str | ⚪ 可选 | 主机ipv4地址 | 未指定 |
| Ipv4AddrGateway | str | ⚪ 可选 | 主机ipv4网关 | 未指定 |
| Ipv4StepMask | str | ⚪ 可选 | 主机ipv4的掩码 | 0.0.0.255 |
| Ipv4AddrPrefix | int | ⚪ 可选 | Host IPv4地址Prefix长度 | 未指定 |
| Ipv6Addr | str | ⚪ 可选 | 主机ipv6地址 | 未指定 |
| Ipv6StepMask | int | ⚪ 可选 | 主机ipv6的掩码 | 未指定 |
| LinkLocalAddress | str | ⚪ 可选 | Host起始IPv6 Link Local地址 | 未指定 |
| Ipv6LinkLocalAddr | str | ⚪ 可选 | Host起始IPv6 Link Local地址 | 未指定 |
| Ipv6AddrGateway | str | ⚪ 可选 | 主机ipv6网关 | 未指定 |
| Ipv6AddrPrefix | int | ⚪ 可选 | 主机ipv6掩码 | 未指定 |
| LocalMac/MacAddr | str | ⚪ 可选 | Host起始MAC地址 | 未指定 |
| MacStepMask | str | ⚪ 可选 | Host起始MAC的掩码地址 | 未指定 |
| MacCount | int | ⚪ 可选 | Mac地址变化的数量 | 未指定 |
| LocalMacModifier | str | ⚪ 可选 | Mac地址递增的步长 | 未指定 |
| Count | int | ⚪ 可选 | Host IP地址个数 | 未指定 |
| Increase | str | ⚪ 可选 | IP地址增幅 | 未指定 |
| FlagPing | str | ⚪ 可选 | 是否支持Ping功能 | 未指定 |
| Vlan1 | int | ⚪ 可选 | 第一层Vlan编号 | 未指定 |
| Vlan2 | int | ⚪ 可选 | 第二层Vlan编号 | 未指定 |
| Vlan1Step | int | ⚪ 可选 | 第一层Vlan的ID递增步长 | 未指定 |
| Vlan2Step | int | ⚪ 可选 | 第二层Vlan的ID递增步长 | 未指定 |
| ipv4gwstep | str | ⚪ 可选 | ipv4网关地址步长 | 未指定 |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | True |
| increaseipv6 | str | ⚪ 可选 | ipv6地址步长 | :: |
| ipv6gwstep | str | ⚪ 可选 | ipv6网关地址步长 | 未指定 |

**返回值**: 成功返回创建的host对象,失败返回False

**Python示例**:
```python
host = PORT1.CreateHost(
    HostName='host1',
    IpVersion='ipv4',
    Ipv4Addr='192.168.1.10',
    Ipv4AddrPrefix=24
)
```

---

### 5. CreateAccessHost

**功能**: 创建端口下的接入主机对象,并初始化相应的端口配置信息

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| HostName | str | ✅ 必选 | 主机对象名称 | 未指定 |
| UpperLayer/IpVersion | str | ⚪ 可选 | IP的版本，可设置ipv4/ipv6/both/dualstack | ipv4 |
| Ipv6Addr | str | ⚪ 可选 | 主机ipv6地址 | 未指定 |
| Ipv6LinkLocalAddr | str | ⚪ 可选 | Host起始IPv6 Link Local地址 | 未指定 |
| Ipv6SutAddr | str | ⚪ 可选 | 主机ipv6网关，同Ipv6AddrGateway | 未指定 |
| MacAddr | str | ⚪ 可选 | Host起始MAC地址，同LocalMac | 未指定 |
| Ipv6Mask | int | ⚪ 可选 | 主机ipv6掩码，同Ipv6AddrPrefix | 未指定 |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回创建的host对象,失败返回False

**Python示例**:
```python
host = PORT1.CreateAccessHost(
    HostName='host1',
    UpperLayer='ipv6',
    Ipv6Addr='2000::1',
    ipv6sutaddr='2000::1',
    Ipv6Mask=64
)
```

---

### 6. StartRouter

**功能**: 开启指定的Router，开始协议仿真

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| RouterList | list | ⚪ 可选 | 指明要开始协议仿真的Router对象的名称 | [] |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动所有Router
PORT1.StartRouter()

# 启动指定Router
PORT1.StartRouter(RouterList=[router1, router2])
```

---

### 7. StopRouter

**功能**: 关闭指定的Router，停止协议仿真

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| RouterList | list | ⚪ 可选 | 指明要停止协议仿真的Router对象的名称 | [] |
| ChassisIP | str | ⚪ 可选 | 机框IP地址 | '' |
| Port | str | ⚪ 可选 | 端口名称 | '' |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止所有Router
PORT1.StopRouter()

# 停止指定Router
PORT1.StopRouter(RouterList=[router1, router2])
```

---

### 8. DestroyHost

**功能**: 销毁端口下已创建的host对象

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| HostName | str | ⚪ 可选 | 已创建的端口的host对象名称 | '' |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
PORT1.DestroyHost(HostName='host1')
```

---

### 9. DestroyRouter

**功能**: 销毁指定的Router对象

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| RouterName | list | ⚪ 可选 | 需要删除的router名称 | [] |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 删除所有Router
PORT1.DestroyRouter()

# 删除指定Router
PORT1.DestroyRouter(RouterName=['router1', 'router2'])
```

---

### 10. CreateTraffic

**功能**: 创建流量发送引擎对象

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| TrafficName | str | ✅ 必选 | 流量发送引擎对象名称 | 未指定 |

**返回值**: 成功返回创建的traffic对象,失败返回False

**Python示例**:
```python
traffic1 = PORT1.CreateTraffic(TrafficName="traffic1")
```

---

### 11. StartArpd

**功能**: 使能ARP/ND地址解析

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| HostName | str | ⚪ 可选 | 主机名称 | '' |
| StreamName | str | ⚪ 可选 | 流名称 | '' |
| ApplyFalg | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动所有device和stream的ARP学习
PORT1.StartArpd()

# 启动指定主机的ARP学习
PORT1.StartArpd(HostName='host1')
```

---

### 12. StartTraffic

**功能**: 用于启动当前端口上定义的部分或全部数据流的发送，并可以选择是否清除统计和学习arp

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| StreamNameList | list | ⚪ 可选 | 指明要开始流量发送的数据流名称 | [] |
| ProfileList | list | ⚪ 可选 | 启动该Profile的列表中所有流量 | [] |
| ClearStatistic | int | ⚪ 可选 | 是否清除端口的统计计数 | 1 |
| FlagArp | bool | ⚪ 可选 | 指明是否要做ARP解析 | False |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**注意**: StreamNameList和ProfileList不能同时做入参

**Python示例**:
```python
# 启动所有stream
PORT1.StartTraffic()

# 启动指定stream并进行ARP解析
PORT1.StartTraffic(StreamNameList=["stream1", "stream2"], FlagArp=True)
```

---

### 13. StopTraffic

**功能**: 用于停止当前端口上定义的部分或全部数据流的发送

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| StreamNameList | list | ⚪ 可选 | 待停止流量对象列表 | [] |
| ProfileList | list | ⚪ 可选 | 待停止Profile的对象列表 | [] |

**返回值**: 成功返回True,失败返回False

**注意**: StreamNameList和ProfileList不能同时做入参

**Python示例**:
```python
# 停止所有stream
PORT1.StopTraffic()

# 停止指定stream
PORT1.StopTraffic(StreamNameList=["stream1", "stream2"])
```

---

### 14. CreateStaEngine

**功能**: 创建统计分析类对象

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| StaEngineName | str | ✅ 必选 | 创建的StaEngine的名字 | 未指定 |
| StaType | str | ⚪ 可选 | 创建的StaEngine的类型 | Statistics |

**返回值**: 成功返回创建的engine对象,失败返回False

**Python示例**:
```python
# 创建统计引擎
staEngine1 = PORT1.CreateStaEngine(StaEngineName='staEngine1', StaType='Statistics')

# 创建分析引擎
analysisEngine1 = PORT1.CreateStaEngine(StaEngineName='analysisEngine1', StaType='Analysis')
```

---

### 15. CreateFilter

**功能**: 创建过滤器对象

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| FilterName | str | ✅ 必选 | 过滤器对象名称 | 未指定 |
| FilterType | str | ✅ 必选 | 过滤器对象类型（UDF、Stack） | 未指定 |
| FilterValue | list | ✅ 必选 | 过滤器对象的值 | 未指定 |

**返回值**: 成功返回True,失败返回False

**注意**: testmaster只支持UDF类型

**Python示例**:
```python
# 单个条件过滤
PORT1.CreateFilter(
    FilterName="filter1",
    FilterType="UDF",
    FilterValue=[{'pattern': '0x0806', 'offset': 12, 'mask': '0xFFFF'}]
)

# 多个条件过滤
PORT1.CreateFilter(
    FilterName="filter1",
    FilterType="UDF",
    FilterValue=[
        {'pattern': '0x0806', 'offset': 12, 'mask': '0xFFFF'},
        {'pattern': '0xaabb', 'offset': 40, 'mask': '0xFFFF'}
    ]
)
```

---

### 16. DestroyFilter

**功能**: 销毁指定的过滤器对象

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| FilterName | str | ⚪ 可选 | 过滤器对象名称 | '' |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 销毁所有过滤器
PORT1.DestroyFilter()

# 销毁指定过滤器
PORT1.DestroyFilter(FilterName='filter1')
```

---

### 17. DestroyTraffic

**功能**: 删除流量发送引擎对象

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| TrafficName | str | ✅ 必选 | 流量发送引擎对象名称 | 未指定 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
PORT1.DestroyTraffic(TrafficName="traffic1")
```

---

### 18. CreateSubInt

**功能**: 创建子接口

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| SubIntName | str | ✅ 必选 | 子接口的名称 | '' |

**返回值**: 成功返回子接口对象,失败返回False

**Python示例**:
```python
vlan2 = PORT1.CreateSubInt(SubIntName='vlan2')
```

---

### 19. ConfigArpEntry

**功能**: 创建ARP主机

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| HostName | str | ✅ 必选 | 主机名称 | 未指定 |
| HostNum | int | ⚪ 可选 | 主机个数 | 1 |
| GwIp | str | ⚪ 可选 | 需要地址解析的网关IP地址 | 192.168.1.1 |
| SrcIp | str | ⚪ 可选 | 源IP地址 | 192.168.1.2 |
| SrcIpPrefix | int | ⚪ 可选 | 源IP地址掩码 | 24 |
| SrcIpStep | str | ⚪ 可选 | 源IP地址步长 | 0.0.0.1 |
| SrcIpStepMask | str | ⚪ 可选 | 源IP地址步长掩码 | 0.0.0.255 |
| SrcMac | str | ⚪ 可选 | 源MAC地址 | 00:00:00:00:00:01 |
| SrcMacStep | str | ⚪ 可选 | 源MAC地址步长 | 00:00:00:00:00:01 |
| SrcMacStepMask | str | ⚪ 可选 | 源MAC地址步长掩码 | 00:00:ff:ff:ff:ff |
| SrcIpv6 | str | ⚪ 可选 | 源IPv6地址 | 2000::2 |
| SrcIpv6Prefix | int | ⚪ 可选 | 源IPv6地址掩码 | 64 |
| GwIpv6 | str | ⚪ 可选 | ipv6网关MAC地址 | 2000::1 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 创建IPv4 ARP主机
PORT1.ConfigArpEntry(
    HostName='host2',
    GwIp='192.168.2.1',
    SrcIp='192.168.2.2',
    IpSrcMask=24,
    SrcMac='00-00-00-00-00-01'
)
```

---

### 20. DeleteArpEntry

**功能**: 删除ARP主机

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| HostName | str | ✅ 必选 | 主机名称 | '' |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
PORT1.DeleteArpEntry(HostName='host1')
```

---

### 21. DestroySubInt

**功能**: 销毁指定的子接口对象/默认删除所有子接口

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| SubIntName | str | ⚪ 可选 | 子接口的名称 | '' |
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 销毁所有子接口
PORT1.DestroySubInt()

# 销毁指定子接口
PORT1.DestroySubInt(SubIntName='subInt1')
```

---

### 22. StartLinkFaultSignalling

**功能**: 开始发送Link Fault Signal

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| FaultMode | str | ⚪ 可选 | 故障模式：Local/Remote/Reset | LOCAL |
| FaultType | str | ⚪ 可选 | 故障类型：CONTINUOUS/TIMED | CONTINUOUS |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 发送远程故障信号
PORT1.StartLinkFaultSignalling(FaultMode='Remote', FaultType='TIMED')

# 发送本地连续故障信号
PORT1.StartLinkFaultSignalling(FaultMode='Local', FaultType='CONTINUOUS')
```

---

### 23. StopLinkFaultSignalling

**功能**: 停止发送Link Fault Signal

**参数**: 无

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
PORT1.StopLinkFaultSignalling()
```

---

## 文档信息
- **源文档**: 02_Port.html
- **生成时间**: 2026-04-25
- **方法总数**: 23
