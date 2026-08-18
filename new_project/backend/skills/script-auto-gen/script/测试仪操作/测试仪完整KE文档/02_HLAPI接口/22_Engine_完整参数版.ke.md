---
tags: [test-automation, testmaster, hlapi, engine]
keywords: [Engine, STMEngine, EngineTestAnalysis, Stats, Capture, TestMaster, HLAPI]
priority: high
module: testmaster.hlapi.engine
category: HLAPI接口
source: 测试仪源文档
---

# Engine (STMEngine, EngineTestAnalysis) 完整参数文档

## 类概述

TestMaster Engine模块包含2个核心类,用于统计信息获取和报文捕获分析:

### 1. STMEngine
**类名**: `testmaster.hlapi.engine.STMEngine`
**基类**: `object`
**描述**: 统计信息获取类,用于获取端口和数据流的统计信息

### 2. EngineTestAnalysis
**类名**: `testmaster.hlapi.engine.EngineTestAnalysis`
**基类**: `object`
**描述**: 报文捕获分析类,用于捕获和分析报文内容

---

## STMEngine 类方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | GetPortStats | 获取端口统计信息 |
| 2 | GetStreamStats | 获取指定流量统计信息 |
| 3 | CleanPortStats | 清除端口统计信息 |
| 4 | GetStreamResults | 获取指定流量的统计信息(与GetStreamStats功能相同) |

---

## EngineTestAnalysis 类方法列表

| 序号 | 方法名 | 功能描述 |
|-----|--------|---------|
| 1 | clear_class_resource | 清理类变量 |
| 2 | StartCapture | 开始报文捕获 |
| 3 | StopCapture | 停止报文捕获 |
| 4 | ConfigCaptureMode | 配置报文捕获模式 |
| 5 | GetCapturePacket | 获取捕获报文帧内容 |
| 6 | CleanPortStats | 清除端口统计信息 |

---

## STMEngine 方法详细说明

### 1. GetPortStats

**方法功能**: 获取端口统计信息,支持过滤前后的统计值

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| FilteredStream | int | ⚪ | 是否基于过滤条件获取统计值 | 0 |
| TxSignature | str | ⚪ | 发送标记帧统计值 | - |
| RxSignature | str | ⚪ | 接收标记帧统计值 | - |
| TxSignatureRate | str | ⚪ | 发送标记帧速率 | - |
| RxSignatureRate | str | ⚪ | 接收标记帧速率 | - |
| TxRateFrames | str | ⚪ | 发送帧速率(包数) | - |
| RxRateFrames | str | ⚪ | 接收帧速率(包数) | - |
| TxFrames | str | ⚪ | 发送帧统计值 | - |
| RxFrames | str | ⚪ | 接收帧统计值 | - |
| TxSigFrames | str | ⚪ | 发送标记帧统计值 | - |
| RxSigFrames | str | ⚪ | 接收标记帧统计值 | - |
| TxRateBytes | str | ⚪ | 发送帧速率(字节数) | - |
| RxRateBytes | str | ⚪ | 接收帧速率(字节数) | - |
| TxL1BitRate | str | ⚪ | 发送L1速率(bps) | - |
| RxL1BitRate | str | ⚪ | 接收L1速率(bps) | - |
| RxIPv4Frames | str | ⚪ | 接收IPv4帧统计值 | - |
| RxIPv6Frames | str | ⚪ | 接收IPv6帧统计值 | - |

**FilteredStream说明**:
- 0: 获取过滤前的统计值(默认)
  - 可获取: RxFrames, TxFrames, RxSigFrames, TxSigFrames, RxSignature, RxSignatureRate, TxSignature, TxSignatureRate, RxRateFrames, TxRateFrames, TxRateBytes, RxRateBytes, TxL1BitRate, RxL1BitRate, RxIPv4Frames, RxIPv6Frames
- 1: 获取过滤后的统计值
  - 可获取: RxFrames, TxFrames, RxSigFrames, RxRateFrames, TxRateFrames, RxRateBytes, RxL1BitRate

**出口参数**: 返回列表格式的统计值,失败返回False

**Python示例**:
```python
# 获取发送标记帧统计
TxSignature1 = engineobj3.GetPortStats('TxSignature')

# 获取接收帧速率
RxRateFrames1 = engineobj3.GetPortStats('RxRateFrames')

# 获取L1速率
TxL1BitRate1 = engineobj3.GetPortStats('TxL1BitRate')
RxL1BitRate1 = engineobj3.GetPortStats('RxL1BitRate')

# 获取IPv4/IPv6帧统计
RxIPv4Frames1 = engineobj3.GetPortStats('RxIPv4Frames')
RxIPv6Frames1 = engineobj3.GetPortStats('RxIPv6Frames')

# 获取过滤后的统计值
FilteredStats = engineobj3.GetPortStats(FilteredStream=1, 'RxFrames')

# 一次性获取多个统计值
stats = engineobj3.GetPortStats('TxFrames', 'RxFrames', 'TxRateFrames', 'RxRateFrames')
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-29

---

### 2. GetStreamStats

**方法功能**: 获取指定流量统计信息

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| streamname | str | ✅ | Stream名称 | - |
| TxSignature | str | ⚪ | 发送标记帧统计值 | - |
| RxSignature | str | ⚪ | 接收标记帧统计值 | - |
| TxSignatureRate | str | ⚪ | 发送标记帧速率 | - |
| RxSignatureRate | str | ⚪ | 接收标记帧速率 | - |
| TxRateFrames | str | ⚪ | 发送帧速率(包数) | - |
| RxRateFrames | str | ⚪ | 接收帧速率(包数) | - |
| TxFrames | str | ⚪ | 发送帧统计值 | - |
| RxFrames | str | ⚪ | 接收帧统计值 | - |
| TxSigFrames | str | ⚪ | 发送标记帧统计值 | - |
| RxSigFrames | str | ⚪ | 接收标记帧统计值 | - |
| TxBytes | str | ⚪ | 发送字节统计值 | - |
| RxBytes | str | ⚪ | 接收字节统计值 | - |
| RxDrop | str | ⚪ | 传输过程丢帧 | - |
| TxL1BitRate | str | ⚪ | 发送L1速率(bps) | - |
| RxL1BitRate | str | ⚪ | 接收L1速率(bps) | - |
| TxBitRate | str | ⚪ | 发送速率(bps) | - |
| RxBitRate | str | ⚪ | 接收速率(bps) | - |
| TxRateBytes | str | ⚪ | 发送帧速率(字节数) | - |
| RxRateBytes | str | ⚪ | 接收帧速率(字节数) | - |

**出口参数**: 返回列表格式的统计值,失败返回False

**Python示例**:
```python
# 获取指定流的发送标记帧统计
TxSignature1 = engobj.GetStreamStats('stream1', 'TxSignature')

# 获取指定流的收发帧统计
tx_frames = engobj.GetStreamStats('stream1', 'TxFrames')
rx_frames = engobj.GetStreamStats('stream1', 'RxFrames')

# 获取指定流的字节统计
tx_bytes = engobj.GetStreamStats('stream1', 'TxBytes')
rx_bytes = engobj.GetStreamStats('stream1', 'RxBytes')

# 获取指定流的速率
tx_rate = engobj.GetStreamStats('stream1', 'TxRateFrames')
rx_rate = engobj.GetStreamStats('stream1', 'RxRateFrames')

# 获取丢帧统计
rx_drop = engobj.GetStreamStats('stream1', 'RxDrop')

# 一次性获取多个统计值
stats = engobj.GetStreamStats(
    'stream1',
    'TxFrames',
    'RxFrames',
    'TxBytes',
    'RxBytes'
)
```


**作者**: zhouyuanhui 24755
**日期**: 2022-08-29

---

### 3. CleanPortStats

**方法功能**: 清除端口统计信息

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 清除端口统计
engobj.CleanPortStats()
```


**作者**: zhouyuanhui 24755
**日期**: 2022-10-10

---

### 4. GetStreamResults

**方法功能**: 获取指定流量的统计信息(与GetStreamStats功能、参数、返回值相同)

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| streamname | str | ✅ | Stream名称 | - |
| TxFrames | str | ⚪ | 发送帧统计值 | - |
| RxFrames | str | ⚪ | 接收帧统计值 | - |
| TxSignatureRate | str | ⚪ | 发送标记帧速率 | - |
| RxSignatureRate | str | ⚪ | 接收标记帧速率 | - |
| TxBytes | str | ⚪ | 发送字节统计值 | - |
| RxBytes | str | ⚪ | 接收字节统计值 | - |
| TxSigFrames | str | ⚪ | 发送标记帧统计值 | - |
| RxSigFrames | str | ⚪ | 接收标记帧统计值 | - |
| TxIPv4Frames | str | ⚪ | 发送IPv4帧统计值 | - |
| RxIPv4Frames | str | ⚪ | 接收IPv4帧统计值 | - |
| CRCErrors | str | ⚪ | CRC错误统计值 | - |
| RxIPv4chesumError | str | ⚪ | IPv4头部校验和错误统计值 | - |
| RxAvgLatency | str | ⚪ | 接收帧平均时延 | - |
| RxAvgJitter | str | ⚪ | 接收帧平均抖动 | - |
| RxInSeq | str | ⚪ | 接收顺序帧 | - |
| RxDupelicated | str | ⚪ | 接收重复帧 | - |
| RxOutSeq | str | ⚪ | 接收乱序帧 | - |
| RxReordered | str | ⚪ | 接收重排序帧数目 | - |
| RxDrop | str | ⚪ | 传输过程丢帧 | - |
| RxPrbsBytes | str | ⚪ | 接收PRBS字节数 | - |
| RxPrbsBitErr | str | ⚪ | 接收PRBS错误比特数 | - |
| RxTcpUdpChecksumErr | str | ⚪ | 接收TCP/UDP校验和错误帧 | - |
| TxRateBytes | str | ⚪ | 发送帧速率(字节数) | - |
| TxRateFrames | str | ⚪ | 发送帧速率(包数) | - |
| RxRateBytes | str | ⚪ | 接收帧速率(字节数) | - |
| RxRateFrames | str | ⚪ | 接收帧速率(包数) | - |
| TxL1BitRate | str | ⚪ | 发送端L1 Bit速率 | - |
| RxL1BitRate | str | ⚪ | 接收端L1 Bit速率 | - |
| FirstArrivalTime | str | ⚪ | 最先到达时间 | - |
| LastArrivalTime | str | ⚪ | 最后到达时间 | - |

**出口参数**: 返回列表格式的统计值

**Python示例**:
```python
# 获取基本统计
TxSigFrames1 = engobj.GetStreamResults('stream1', 'TxSigFrames')
RxFrames1 = engobj.GetStreamResults('stream1', 'RxFrames')

# 获取时延和抖动
latency = engobj.GetStreamResults('stream1', 'RxAvgLatency')
jitter = engobj.GetStreamResults('stream1', 'RxAvgJitter')

# 获取帧序列统计
in_seq = engobj.GetStreamResults('stream1', 'RxInSeq')
out_seq = engobj.GetStreamResults('stream1', 'RxOutSeq')
dup = engobj.GetStreamResults('stream1', 'RxDupelicated')
reordered = engobj.GetStreamResults('stream1', 'RxReordered')

# 获取错误统计
crc_err = engobj.GetStreamResults('stream1', 'CRCErrors')
checksum_err = engobj.GetStreamResults('stream1', 'RxTcpUdpChecksumErr')
ipv4_checksum_err = engobj.GetStreamResults('stream1', 'RxIPv4chesumError')

# 获取到达时间
first_time = engobj.GetStreamResults('stream1', 'FirstArrivalTime')
last_time = engobj.GetStreamResults('stream1', 'LastArrivalTime')
```


**作者**: wanglin 43730
**日期**: 2025-08-26

---

## EngineTestAnalysis 方法详细说明

### 1. clear_class_resource

**方法功能**: 清理类变量

**入口参数**: 无

**出口参数**: 无

**Python示例**:
```python
Analysis.clear_class_resource()
```

---

### 2. StartCapture

**方法功能**: 开始报文捕获

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 开始捕获报文
Analysis.StartCapture()
```


**作者**: wanglin 43730
**日期**: 2023-09-19

---

### 3. StopCapture

**方法功能**: 停止报文捕获

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 停止捕获报文
Analysis.StopCapture()
```


**作者**: wanglin 43730
**日期**: 2023-09-19

---

### 4. ConfigCaptureMode

**方法功能**: 在指定端口设置报文捕获的模式

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| CaptureFile | str | ⚪ | 捕获报文保存目录 | - |
| FilterName | str | ⚪ | 过滤器对象名称 | - |

**参数说明**:
- **CaptureFile**: 指定捕获报文的保存路径(如 `c:/pppoe.pcap`)
- **FilterName**: 可选,指定过滤器名称,不指定则捕获所有报文

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
# 捕获所有报文
Analysis.ConfigCaptureMode(
    CaptureFile='c:/capture/all_packets.pcap'
)

# 使用过滤器捕获特定报文
Analysis.ConfigCaptureMode(
    FilterName='filter_bgp',
    CaptureFile='c:/capture/bgp_packets.pcap'
)

# Linux路径示例
Analysis.ConfigCaptureMode(
    CaptureFile='/tmp/capture/pppoe.pcap'
)
```


**作者**: wanglin 43730
**日期**: 2023-09-19

---

### 5. GetCapturePacket

**方法功能**: 获取捕获报文帧内容

**入口参数**:

| 参数名 | 类型 | 必选 | 描述 | 默认值 |
|-------|------|------|------|--------|
| PacketIndex | int | ✅ | 报文索引 | - |
| PacketContent | str | ✅ | 报文内容变量名 | - |

**参数说明**:
- **PacketIndex**: 指定要获取的报文索引(从0开始)
- **PacketContent**: 指定接收报文内容的变量名

**出口参数**: 成功返回报文内容,失败返回False

**Python示例**:
```python
# 获取第一个报文
content = Analysis.GetCapturePacket(PacketIndex=0, PacketContent='content')
print(f"Packet 0 content: {content}")

# 获取第二个报文
content = Analysis.GetCapturePacket(PacketIndex=1, PacketContent='content')

# 循环获取前10个报文
for i in range(10):
    pkt = Analysis.GetCapturePacket(PacketIndex=i, PacketContent='content')
    print(f"Packet {i}: {pkt}")
```


**作者**: wanglin 43730
**日期**: 2023-09-19

---

### 6. CleanPortStats (EngineTestAnalysis)

**方法功能**: 清除端口统计信息

**入口参数**: 无

**出口参数**: 成功返回True,失败返回False

**Python示例**:
```python
engobj.CleanPortStats()
```


**作者**: liuzhihui 12041
**日期**: 2024-12-06

---

## 使用说明

### Engine模块概述

Engine模块提供两大核心功能:

1. **统计信息获取**(STMEngine):
   - 端口级统计:GetPortStats
   - 流量级统计:GetStreamStats/GetStreamResults
   - 统计清除:CleanPortStats

2. **报文捕获分析**(EngineTestAnalysis):
   - 报文捕获:StartCapture/StopCapture
   - 捕获配置:ConfigCaptureMode
   - 报文获取:GetCapturePacket

### 基本使用流程

#### 统计信息获取流程

```python
# 1. 创建Engine对象
engineobj = port.CreateEngine()

# 2. 发送流量
traffic.Run()

# 3. 获取统计信息
tx_frames = engineobj.GetPortStats('TxFrames')
rx_frames = engineobj.GetPortStats('RxFrames')

# 4. 获取流统计
stream_tx = engineobj.GetStreamStats('stream1', 'TxFrames')
stream_rx = engineobj.GetStreamStats('stream1', 'RxFrames')

# 5. 清除统计(准备下一次测试)
engineobj.CleanPortStats()
```

#### 报文捕获流程

```python
# 1. 创建EngineTestAnalysis对象
analysis = port.CreateEngineTestAnalysis()

# 2. 配置捕获模式
analysis.ConfigCaptureMode(
    CaptureFile='/tmp/capture/test.pcap'
)

# 3. 开始捕获
analysis.StartCapture()

# 4. 发送流量
traffic.Run()

# 5. 停止捕获
analysis.StopCapture()

# 6. 获取捕获的报文
for i in range(10):
    pkt = analysis.GetCapturePacket(PacketIndex=i, PacketContent='content')
    print(f"Packet {i}: {pkt}")
```

### 典型应用场景

#### 场景1: 基本流量统计验证

```python
# 创建并配置流量
Traffic1.CreateProfile(Name="profile1", TrafficLoad=100, TrafficLoadUnit="fps")
Traffic1.CreateStream(StreamName="stream1", ProfileName="profile1", FrameLen=64)

# 清除统计
engineobj.CleanPortStats()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(10)
Traffic1.Stop(ProfileList=["profile1"])

# 获取发送统计
tx_frames = engineobj.GetStreamStats('stream1', 'TxFrames')
tx_bytes = engineobj.GetStreamStats('stream1', 'TxBytes')

# 获取接收统计
rx_frames = engineobj.GetStreamStats('stream1', 'RxFrames')
rx_bytes = engineobj.GetStreamStats('stream1', 'RxBytes')

# 验证统计值
assert tx_frames > 0, "发送帧数应该大于0"
assert tx_frames == rx_frames, f"发送和接收帧数应该相等: TX={tx_frames}, RX={rx_frames}"
```

#### 场景2: 吞吐量测试

```python
# 清除统计
engineobj.CleanPortStats()

# 发送流量(100%线路速率)
Traffic1.ConfigProfile(Name="profile1", TrafficLoad=100, TrafficLoadUnit="percent")
Traffic1.Run(ProfileList=["profile1"])
time.sleep(60)
Traffic1.Stop(ProfileList=["profile1"])

# 获取L1速率
tx_l1_rate = engineobj.GetPortStats('TxL1BitRate')
rx_l1_rate = engineobj.GetPortStats('RxL1BitRate')

# 获取帧速率
tx_fps = engineobj.GetPortStats('TxRateFrames')
rx_fps = engineobj.GetPortStats('RxRateFrames')

# 获取字节速率
tx_bps = engineobj.GetPortStats('TxRateBytes')
rx_bps = engineobj.GetPortStats('RxRateBytes')

print(f"TX L1 Rate: {tx_l1_rate} bps")
print(f"RX L1 Rate: {rx_l1_rate} bps")
print(f"TX FPS: {tx_fps}")
print(f"RX FPS: {rx_fps}")
print(f"Throughput: {rx_bps * 8 / 1000000} mbps")
```

#### 场景3: 丢包测试

```python
# 清除统计
engineobj.CleanPortStats()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(30)
Traffic1.Stop(ProfileList=["profile1"])

# 获取统计
tx_frames = engineobj.GetStreamStats('stream1', 'TxFrames')
rx_frames = engineobj.GetStreamStats('stream1', 'RxFrames')
rx_drop = engineobj.GetStreamStats('stream1', 'RxDrop')

# 计算丢包率
packet_loss = (tx_frames - rx_frames) / tx_frames * 100 if tx_frames > 0 else 0
print(f"TX Frames: {tx_frames}")
print(f"RX Frames: {rx_frames}")
print(f"RX Drop: {rx_drop}")
print(f"Packet Loss: {packet_loss:.2f}%")

assert packet_loss < 0.1, f"丢包率过高: {packet_loss:.2f}%"
```

#### 场景4: 时延和抖动测试

```python
# 清除统计
engineobj.CleanPortStats()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(10)
Traffic1.Stop(ProfileList=["profile1"])

# 获取时延统计
avg_latency = engineobj.GetStreamResults('stream1', 'RxAvgLatency')
avg_jitter = engineobj.GetStreamResults('stream1', 'RxAvgJitter')

print(f"Average Latency: {avg_latency} ns")
print(f"Average Jitter: {avg_jitter} ns")

assert avg_latency < 1000, f"平均时延过高: {avg_latency} ns"
assert avg_jitter < 100, f"平均抖动过高: {avg_jitter} ns"
```

#### 场景5: 帧序列验证

```python
# 清除统计
engineobj.CleanPortStats()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(10)
Traffic1.Stop(ProfileList=["profile1"])

# 获取帧序列统计
in_seq = engineobj.GetStreamResults('stream1', 'RxInSeq')
out_seq = engineobj.GetStreamResults('stream1', 'RxOutSeq')
dup = engineobj.GetStreamResults('stream1', 'RxDupelicated')
reordered = engineobj.GetStreamResults('stream1', 'RxReordered')

total_rx = in_seq + out_seq + dup + reordered

print(f"In-Sequence: {in_seq}")
print(f"Out-of-Sequence: {out_seq}")
print(f"Duplicated: {dup}")
print(f"Reordered: {reordered}")
print(f"Total RX: {total_rx}")

# 验证帧序列
assert out_seq == 0, f"存在乱序帧: {out_seq}"
assert dup == 0, f"存在重复帧: {dup}"
```

#### 场景6: 错误统计

```python
# 清除统计
engineobj.CleanPortStats()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(10)
Traffic1.Stop(ProfileList=["profile1"])

# 获取错误统计
crc_err = engineobj.GetStreamResults('stream1', 'CRCErrors')
ipv4_checksum_err = engineobj.GetStreamResults('stream1', 'RxIPv4chesumError')
tcp_udp_checksum_err = engineobj.GetStreamResults('stream1', 'RxTcpUdpChecksumErr')

print(f"CRC Errors: {crc_err}")
print(f"IPv4 Checksum Errors: {ipv4_checksum_err}")
print(f"TCP/UDP Checksum Errors: {tcp_udp_checksum_err}")

# 验证无错误
assert crc_err == 0, f"存在CRC错误: {crc_err}"
assert ipv4_checksum_err == 0, f"存在IPv4校验和错误: {ipv4_checksum_err}"
assert tcp_udp_checksum_err == 0, f"存在TCP/UDP校验和错误: {tcp_udp_checksum_err}"
```

#### 场景7: 报文捕获和分析

```python
# 配置捕获
Analysis.ConfigCaptureMode(
    CaptureFile='/tmp/capture/test.pcap'
)

# 开始捕获
Analysis.StartCapture()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(10)
Traffic1.Stop(ProfileList=["profile1"])

# 停止捕获
Analysis.StopCapture()

# 获取捕获的报文
print("Captured packets:")
for i in range(100):  # 获取前100个报文
    try:
        pkt = Analysis.GetCapturePacket(PacketIndex=i, PacketContent='content')
        if pkt:
            print(f"Packet {i}: {len(pkt)} bytes")
    except:
        break
```

#### 场景8: 使用过滤器捕获报文

```python
# 创建过滤器
# 注意: 过滤器需要先创建,这里假设已创建名为'filter_bgp'的过滤器

# 配置捕获(带过滤器)
Analysis.ConfigCaptureMode(
    FilterName='filter_bgp',
    CaptureFile='/tmp/capture/bgp_only.pcap'
)

# 开始捕获
Analysis.StartCapture()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(30)
Traffic1.Stop(ProfileList=["profile1"])

# 停止捕获
Analysis.StopCapture()

# 获取捕获的报文
packet_count = 0
for i in range(1000):
    try:
        pkt = Analysis.GetCapturePacket(PacketIndex=i, PacketContent='content')
        if pkt:
            packet_count += 1
    except:
        break

print(f"Captured {packet_count} BGP packets")
```

#### 场景9: IPv4/IPv6统计

```python
# 清除统计
engineobj.CleanPortStats()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(10)
Traffic1.Stop(ProfileList=["profile1"])

# 获取IPv4/IPv6帧统计
ipv4_frames = engineobj.GetPortStats('RxIPv4Frames')
ipv6_frames = engineobj.GetPortStats('RxIPv6Frames')

print(f"IPv4 Frames: {ipv4_frames}")
print(f"IPv6 Frames: {ipv6_frames}")

# 流级别的IPv4统计
stream_ipv4_tx = engineobj.GetStreamResults('stream1', 'TxIPv4Frames')
stream_ipv4_rx = engineobj.GetStreamResults('stream1', 'RxIPv4Frames')
```

#### 场景10: 到达时间分析

```python
# 清除统计
engineobj.CleanPortStats()

# 发送流量
Traffic1.Run(ProfileList=["profile1"])
time.sleep(5)
Traffic1.Stop(ProfileList=["profile1"])

# 获取到达时间
first_time = engineobj.GetStreamResults('stream1', 'FirstArrivalTime')
last_time = engineobj.GetStreamResults('stream1', 'LastArrivalTime')

print(f"First Arrival: {first_time}")
print(f"Last Arrival: {last_time}")

# 计算持续时间
if first_time and last_time:
    duration = last_time - first_time
    print(f"Duration: {duration} ns")
```

### 统计参数说明

#### 帧统计参数

| 参数 | 说明 |
|-----|------|
| TxFrames | 发送帧总数 |
| RxFrames | 接收帧总数 |
| TxSigFrames | 发送标记帧总数(signature帧) |
| RxSigFrames | 接收标记帧总数(signature帧) |
| TxBytes | 发送字节总数 |
| RxBytes | 接收字节总数 |

#### 速率参数

| 参数 | 说明 |
|-----|------|
| TxRateFrames | 发送帧速率(帧/秒) |
| RxRateFrames | 接收帧速率(帧/秒) |
| TxRateBytes | 发送字节速率(字节/秒) |
| RxRateBytes | 接收字节速率(字节/秒) |
| TxL1BitRate | 发送L1比特速率(bit/秒) |
| RxL1BitRate | 接收L1比特速率(bit/秒) |
| TxBitRate | 发送比特速率(bit/秒) |
| RxBitRate | 接收比特速率(bit/秒) |

#### 错误统计参数

| 参数 | 说明 |
|-----|------|
| CRCErrors | CRC错误数 |
| RxIPv4chesumError | IPv4校验和错误数 |
| RxTcpUdpChecksumErr | TCP/UDP校验和错误数 |
| RxDrop | 丢帧数 |

#### 时延和抖动参数

| 参数 | 说明 |
|-----|------|
| RxAvgLatency | 平均时延(纳秒) |
| RxAvgJitter | 平均抖动(纳秒) |

#### 帧序列参数

| 参数 | 说明 |
|-----|------|
| RxInSeq | 顺序帧数 |
| RxOutSeq | 乱序帧数 |
| RxDupelicated | 重复帧数 |
| RxReordered | 重排序帧数 |

#### Signature参数

| 参数 | 说明 |
|-----|------|
| TxSignature | 发送标记帧统计 |
| RxSignature | 接收标记帧统计 |
| TxSignatureRate | 发送标记帧速率 |
| RxSignatureRate | 接收标记帧速率 |

### 报文捕获说明

#### CaptureFile路径格式

**Windows路径**:
```python
CaptureFile='C:/capture/test.pcap'
CaptureFile='D:/results/traffic.pcap'
```

**Linux路径**:
```python
CaptureFile='/tmp/capture/test.pcap'
CaptureFile='/home/test/capture.pcap'
```

#### PacketIndex说明

- PacketIndex从0开始
- 0表示第一个捕获的报文
- 1表示第二个捕获的报文
- 依此类推

#### 过滤器(Filter)说明

过滤器需要提前创建,常用过滤器类型:
- 协议过滤器: 只捕获特定协议(如BGP, OSPF等)
- MAC地址过滤器: 只捕获特定源/目的MAC的报文
- IP地址过滤器: 只捕获特定源/目的IP的报文
- 端口过滤器: 只捕获特定端口的报文

---

## 注意事项

1. **统计清除**: 在每次测试前应该调用CleanPortStats()清除之前的统计
2. **流量停止**: 获取统计前应该先停止流量(Traffic.Stop)
3. **等待时间**: 停止流量后应该等待一小段时间让统计稳定
4. **PacketIndex**: 获取报文时索引不能超过实际捕获的报文数量
5. **CaptureFile路径**: 确保指定的路径存在且有写权限
6. **过滤器使用**: 使用FilterName前需要确保过滤器已经创建
7. **FilteredStream参数**:
   - 0表示获取过滤前的统计
   - 1表示获取过滤后的统计
8. **GetStreamStats vs GetStreamResults**: 两个方法功能相同,可以互换使用
9. **统计范围**:
   - GetPortStats获取整个端口的统计
   - GetStreamStats获取特定Stream的统计
10. **资源释放**: 报文捕获会占用内存,长时间测试应定期StopCapture

---

## 统计验证示例

### RFC2544吞吐量测试验证

```python
def test_rfc2544_throughput():
    # 清除统计
    engineobj.CleanPortStats()

    # 发送流量
    Traffic1.Run(ProfileList=["profile1"])
    time.sleep(60)
    Traffic1.Stop(ProfileList=["profile1"])

    # 获取统计
    tx_frames = engineobj.GetStreamStats('stream1', 'TxFrames')
    rx_frames = engineobj.GetStreamStats('stream1', 'RxFrames')

    # 计算吞吐量
    throughput_rate = (rx_frames / tx_frames) * 100 if tx_frames > 0 else 0

    print(f"TX Frames: {tx_frames}")
    print(f"RX Frames: {rx_frames}")
    print(f"Throughput: {throughput_rate:.2f}%")

    # 验证吞吐量 >= 99%
    assert throughput_rate >= 99.0, f"吞吐量不达标: {throughput_rate:.2f}%"
```

### 丢包率测试验证

```python
def test_packet_loss():
    # 清除统计
    engineobj.CleanPortStats()

    # 发送流量
    Traffic1.Run(ProfileList=["profile1"])
    time.sleep(30)
    Traffic1.Stop(ProfileList=["profile1"])

    # 获取统计
    tx_frames = engineobj.GetStreamStats('stream1', 'TxFrames')
    rx_frames = engineobj.GetStreamStats('stream1', 'RxFrames')

    # 计算丢包率
    packet_loss = ((tx_frames - rx_frames) / tx_frames * 100) if tx_frames > 0 else 0

    print(f"Packet Loss: {packet_loss:.4f}%")

    # 验证丢包率 < 0.01%
    assert packet_loss < 0.01, f"丢包率过高: {packet_loss:.4f}%"
```

### 时延测试验证

```python
def test_latency():
    # 清除统计
    engineobj.CleanPortStats()

    # 发送流量
    Traffic1.Run(ProfileList=["profile1"])
    time.sleep(10)
    Traffic1.Stop(ProfileList=["profile1"])

    # 获取时延统计
    avg_latency = engineobj.GetStreamResults('stream1', 'RxAvgLatency')

    print(f"Average Latency: {avg_latency} ns")

    # 验证时延 < 1000ns
    assert avg_latency < 1000, f"平均时延过高: {avg_latency} ns"
```

---

**文档版本**: 1.0
**最后更新**: 2025-08-26
**维护人员**: zhouyuanhui(24755), wanglin(43730), liuzhihui(12041)
