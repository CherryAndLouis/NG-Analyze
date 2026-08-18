---
tags: [test-automation, testmaster, hlapi, chassis]
keywords: [Chassis, CSTM, TestMaster, HLAPI, 机框]
priority: high
module: testmaster.CSTM
category: HLAPI接口
source: 测试仪源文档
---

# Chassis (CSTM) 完整参数文档

## 类概述

**类名**: `testmaster.CSTM`

**说明**: TestMaster测试仪器机框类，提供端口管理、流量控制、配置导入导出等核心功能

**基类**: `CDevice`

**作者**: zhouyuanhui 24755

---

## 方法列表

| 序号 | 方法名 | 功能描述 | 参数数量 |
|:---:|:---|:---|:---:|
| 1 | ReleaseAll | 释放所有占用的端口 | 0 |
| 2 | StartAllDevices | 启动所有devices | 1 |
| 3 | StopAllDevices | 停止所有devices | 1 |
| 4 | CreateTestPort | 创建TestPort | 3 |
| 5 | CleanupTest | 销毁测试对象，释放资源 | 0 |
| 6 | ResetSession | 清除会话 | 0 |
| 7 | StartTraffic | 启动流量发送 | 4 |
| 8 | StopTraffic | 停止流量发送 | 1 |
| 9 | BreakLinks | 中断端口连接 | 1 |
| 10 | RestoreLinks | 恢复端口连接 | 1 |
| 11 | UploadConfig | 上传JSON配置 | 2 |
| 12 | SaveConfig | 保存配置为JSON | 1 |
| 13 | ConfigStreams | 配置stream属性 | 2 |
| 14 | GetStreamDetailedResults | 获取stream详细结果 | 2 |
| 15 | GetStreamResults | 获取stream统计结果 | 2 |
| 16 | LoadFromXml | 从XML导入配置 | 2 |
| 17 | SaveConfigAsXML | 保存配置为XML | 1 |
| 18 | ConfigRealismMode | 配置仿真模式 | 1 |
| 19 | StartRouter | 启动Router | 2 |
| 20 | StopRouter | 停止Router | 1 |
| 21 | easycheckstream | 简化流量检查 | 多个 |
| 22 | StartArpd | 启动ARP学习 | 1 |
| 23 | L2_EasyCheckStream | L2简化流量检查 | 多个 |
| 24 | L3_EasyCheckStream | L3简化流量检查 | 多个 |
| 25 | RunAndCheckStream | 运行并检查流量 | 多个 |

---

## 方法详细说明

### 1. ReleaseAll

**功能**: 释放所有占用的端口

**参数**: 无

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.ReleaseAll()
```

---

### 2. StartAllDevices

**功能**: 启动所有devices

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortList | list | ⚪ 可选 | 指明要开始协议仿真的端口的名称 | [] |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动所有端口
SMB.StartAllDevices()

# 启动指定端口
SMB.StartAllDevices(PortList=["port1", "port2"])
```

---

### 3. StopAllDevices

**功能**: 停止所有devices

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortList | list | ⚪ 可选 | 指明要停止协议仿真的端口的名称 | [] |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止所有端口
SMB.StopAllDevices()

# 停止指定端口
SMB.StopAllDevices(PortList=["port1", "port2"])
```

---

### 4. CreateTestPort

**功能**: 创建TestPort，为了适配tcl的接口，实际接口未做任何操作

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortName | str | ✅ 必选 | 指明port的名称标识，例如:PORT1 | 未指定 |
| PortLocation | str | ✅ 必选 | 指明port在当前chassis上的位置，格式为slotId/portId，例如:1/1 | 未指定 |
| PortType | str | ⚪ 可选 | 指明port的类型，取值范围为:Ethernet、Wan、Atm、LowRate | 'ethernet' |

**返回值**: 成功返回创建的TestPort对象,失败返回False

**Python示例**:
```python
Port1 = SMB.CreateTestPort(PortName="Port1", PortLocation="1/1", PortType="Ethernet")
```

---

### 5. CleanupTest

**功能**: 销毁之前脚本中创建的对象，释放占用的资源，为了适配tcl的接口，实际接口未做任何操作

**参数**: 无

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.CleanupTest()
```

---

### 6. ResetSession

**功能**: 清除CSTM和CSTMPort以外的所有对象

**参数**: 无

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.ResetSession()
```

---

### 7. StartTraffic

**功能**: 启动指定的端口，开始流量发送

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortList | list | ⚪ 可选 | 指明要开始流量发送的端口的名称 | [] |
| FlagArp | bool | ⚪ 可选 | 指明是否要做ARP解析 | False |
| ClearStatistic | int | ⚪ 可选 | 是否清除端口的统计计数。1表示清除，0表示不清除 | 1 |
| ApplyFalg | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动所有端口流量
SMB.StartTraffic()

# 启动指定端口流量并进行ARP解析
SMB.StartTraffic(PortList=["port1", "port2"], FlagArp=True)

# 启动流量并清除统计
SMB.StartTraffic(PortList=["port1"], ClearStatistic=1)
```

---

### 8. StopTraffic

**功能**: 停止指定的端口的流量发送

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortList | list | ⚪ 可选 | 端口列表，未指定时则停止所有端口下的流量 | [] |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止所有端口流量
SMB.StopTraffic()

# 停止指定端口流量
SMB.StopTraffic(PortList=["port1", "port2"])
```

---

### 9. BreakLinks

**功能**: 中断端口和被测设备之间的连接

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortNameList | list | ✅ 必选 | 端口列表 | 未指定 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.BreakLinks(PortNameList=["PORT1", "PORT2"])
```

---

### 10. RestoreLinks

**功能**: 恢复端口和被测设备之间的连接

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortNameList | list | ✅ 必选 | 端口列表 | 未指定 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.RestoreLinks(PortNameList=["PORT1", "PORT2"])
```

---

### 11. UploadConfig

**功能**: 上传JSON文件的字符串来导入配置

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| ori_file | str | ✅ 必选 | 上传的json文件的字符串 | 未指定 |
| timeout | int | ⚪ 可选 | 上传超时时间，单位为毫秒 | 3000 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.UploadConfig(ori_file=jsonstr)
SMB.UploadConfig(ori_file=jsonstr, timeout=5000)
```

---

### 12. SaveConfig

**功能**: 获取用户测试配置JSON文件，将获取结果写入至入参file指定的文件中(file为绝对路径，类型为json)

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| save_file | str | ✅ 必选 | 保存的配置文件名称（绝对路径） | 未指定 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.SaveConfig(save_file=filepath)
```

---

### 13. ConfigStreams

**功能**: 配置stream属性

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| StreamNameList | list | ⚪ 可选 | 指明stream name列表，形如["stream1","stream2"]，["*"]表示所有stream | ['*'] |
| EnableStreamForRawStreamblock | bool | ⚪ 可选 | 指明是否使能基于flow的统计 | False |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 配置所有stream
SMB.ConfigStreams(StreamNameList=["*"], EnableStreamForRawStreamblock=True)

# 配置指定stream
SMB.ConfigStreams(StreamNameList=["stream1", "stream2"])
```

---

### 14. GetStreamDetailedResults

**功能**: 获取stream详细结果

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| Write2cvsFile | str | ✅ 必选 | 指明csv文件路径，形如: c:/temp/streamstats.csv | 未指定 |
| StreamNameList | list | ⚪ 可选 | 指明stream name列表，形如["stream1","stream2"]，["*"]表示所有stream | ['*'] |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.GetStreamDetailedResults(StreamNameList=["*"], Write2cvsFile="d:/test.csv")
```

---

### 15. GetStreamResults

**功能**: 获取流统计并写入到csv文件

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| Write2cvsFile | str | ✅ 必选 | 指明csv文件路径，形如: c:/temp/streamstats.csv | 未指定 |
| StreamNameList | list | ⚪ 可选 | 指明stream name列表，形如["stream1","stream2"]，["*"]表示所有stream | ['*'] |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.GetStreamResults(StreamNameList=["*"], Write2cvsFile="d:/test.csv")
```

---

### 16. LoadFromXml

**功能**: 从XML文件导入配置

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| xml_file | str | ✅ 必选 | 上传的xml文件的字符串 | 未指定 |
| timeout | int | ⚪ 可选 | 上传超时时间，单位为毫秒 | 3000 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.LoadFromXml(xml_file=xmlstr)
SMB.LoadFromXml(xml_file=xmlstr, timeout=5000)
```

---

### 17. SaveConfigAsXML

**功能**: 配置导出为XML文件

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| xml_file | str | ✅ 必选 | 导出的XML配置文件路径 | 未指定 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.SaveConfigAsXML(xml_file="/tmp/config.xml")
```

---

### 18. ConfigRealismMode

**功能**: 配置Settings里Realism Options的mode

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| Mode | str | ✅ 必选 | 模式选择，可选值: Normal/ControlPlane/Simultaneous | 未指定 |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
SMB.ConfigRealismMode(Mode="ControlPlane")
```

---

### 19. StartRouter

**功能**: 启动指定的端口，开始协议仿真

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortList | list | ⚪ 可选 | 指明要开始协议仿真的端口的名称 | [] |
| ApplyFalg | bool | ⚪ 可选 | 是否下发配置 | True |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 启动所有端口Router
SMB.StartRouter()

# 启动指定端口Router
SMB.StartRouter(PortList=["port1", "port2"])
```

---

### 20. StopRouter

**功能**: 启动指定的端口，停止协议仿真

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| PortList | list | ⚪ 可选 | 指明要停止协议仿真的端口的名称 | [] |

**返回值**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止所有端口Router
SMB.StopRouter()

# 停止指定端口Router
SMB.StopRouter(PortList=["port1", "port2"])
```

---

### 21. easycheckstream

**功能**: 封装的流量检查流程（建立流量、检查流量、配置清除）

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| src_port | object | ✅ 必选 | 创建流量的端口对象 | 未指定 |
| dst_port | object | ✅ 必选 | 检查流量的端口对象 | 未指定 |
| SrcIP | str | ⚪ 可选 | 源IP | 未指定 |
| DesIP | str | ⚪ 可选 | 目的IP | 未指定 |
| SrcMac | str | ⚪ 可选 | 源MAC地址 | 未指定 |
| DesMac | str | ⚪ 可选 | 目的MAC地址 | 未指定 |
| PacketCount | int | ⚪ 可选 | 报文个数 | 未指定 |

**返回值**: 无

**Python示例**:
```python
# 指定源端口port1打一条突发流，突发报文个数为1
gl.SMB.easycheckstream(
    gl.SMB.PORT1,
    gl.SMB.PORT2,
    SrcIP="1.1.1.1",
    DesIP="2.2.2.2",
    SrcMac="00:00:00:00:00:01",
    DesMac="00:00:00:00:00:02",
    PacketCount=1
)
```

---

### 22. StartArpd

**功能**: 同时启动device/stream的arp学习

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| ApplyFlag | bool | ⚪ 可选 | 是否下发配置 | False |

**返回值**: 无

**Python示例**:
```python
SMB.StartArpd()
SMB.StartArpd(ApplyFlag=True)
```

---

### 23. L2_EasyCheckStream

**功能**: 创建二层流量，并对指定端口进行流量检查

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| src_port | object | ✅ 必选 | 创建流量的端口对象 | 未指定 |
| dst_port | object/list | ✅ 必选 | 检查流量的端口对象或列表 | 未指定 |
| SrcIP | str | ⚪ 可选 | 源IP | 未指定 |
| DesIP | str | ⚪ 可选 | 目的IP | 未指定 |
| SrcMac | str | ⚪ 可选 | 源MAC地址 | 未指定 |
| DesMac | str | ⚪ 可选 | 目的MAC地址 | 未指定 |
| PacketCount | int | ⚪ 可选 | 报文个数 | 未指定 |
| Expect_List | list | ⚪ 可选 | 期望检查结果列表 | None |

**返回值**: 无

**Python示例**:
```python
# 单个接收端口
gl.SMB.L2_EasyCheckStream(
    gl.SMB.PORT1,
    gl.SMB.PORT2,
    SrcIP="1.1.1.1",
    DesIP="2.2.2.2",
    SrcMac="00:00:00:00:00:01",
    DesMac="00:00:00:00:00:02",
    PacketCount=1
)

# 多个接收端口
gl.SMB.L2_EasyCheckStream(
    gl.SMB.PORT1,
    [gl.SMB.PORT2, gl.SMB.PORT3],
    SrcIP="1.1.1.1",
    DesIP="2.2.2.2",
    SrcMac="00:00:00:00:00:01",
    DesMac="00:00:00:00:00:02",
    PacketCount=1,
    Expect_List=[True, False]  # PORT2有流量，PORT3无流量
)
```

---

### 24. L3_EasyCheckStream

**功能**: 创建三层流量，并对指定端口进行流量检查

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| src_port | object | ✅ 必选 | 创建流量的端口对象 | 未指定 |
| dst_port | object/list | ✅ 必选 | 检查流量的端口对象或列表 | 未指定 |
| SrcIP | str | ⚪ 可选 | 源IP | 未指定 |
| DesIP | str | ⚪ 可选 | 目的IP | 未指定 |
| SrcVlan | int | ⚪ 可选 | 源端口VLAN | 未指定 |
| DesVlan | int | ⚪ 可选 | 目的端口VLAN | 未指定 |
| SrcGateWay | str | ⚪ 可选 | 源端口网关 | 未指定 |
| DesGateway | str | ⚪ 可选 | 目的端口网关 | 未指定 |
| PacketCount | int | ⚪ 可选 | 报文个数 | 未指定 |
| DesIP_list | list | ⚪ 可选 | 需要创建device的ip列表 | 未指定 |
| DesGateway_list | list | ⚪ 可选 | 需要创建的device的网关列表 | 未指定 |
| Expect_List | list | ⚪ 可选 | 期望检查结果列表 | None |

**返回值**: 无

**Python示例**:
```python
gl.SMB.L3_EasyCheckStream(
    gl.SMB.PORT1,
    gl.SMB.PORT2,
    SrcIP="1.1.1.1",
    DesIP="2.2.2.2",
    DesIP_list=['1.1.1.1', '2.2.2.2'],
    DesGateway_list=['1.1.1.2', '2.2.2.3'],
    PacketCount=1
)
```

---

### 25. RunAndCheckStream

**功能**: 检查端口指定流量统计信息

**参数**:

| 参数名 | 类型 | 必选/可选 | 说明 | 默认值 |
|:---|:---|:---:|:---|:---|
| desc | str | ✅ 必选 | 描述信息 | 未指定 |
| src_port | object | ✅ 必选 | 启动流量端口 | 未指定 |
| dst_port | object | ✅ 必选 | 检查流量的端口 | 未指定 |
| stream_id | str/int | ✅ 必选 | 需要检查流量的id | 未指定 |
| stop_max_attemp | int | ⚪ 可选 | 循环次数 | 未指定 |
| wait_fixed | int | ⚪ 可选 | 间隔时间 | 未指定 |

**返回值**: 无

**Python示例**:
```python
SMB.RunAndCheckStream(
    desc="检查流量统计",
    src_port=PORT1,
    dst_port=PORT2,
    stream_id="stream1",
    stop_max_attemp=10,
    wait_fixed=2
)
```

---

## 文档信息
- **源文档**: 01_Chassis.html
- **生成时间**: 2026-04-25
- **方法总数**: 25
