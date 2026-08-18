---
tags: [test-automation, testmaster, scenario-example]
keywords: [3.3. 创建TCP流量, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 02_TCP流量创建.html
---

# 3.3. 创建TCP流量 场景示例

## 概述

本文档提供 3.3. 创建TCP流量 的常用场景示例，包含完整的Python脚本示例。

## 场景 1: IPv4普通流量创建

### Python示例

```python
# 持续流
SMB_PORT1.CreateTCPStream(TxMode='L3_CONTINUOUS_MODE', FrameLen=[128], FrameRate=20, DesMac="1-1-1", SrcMac="2-2-2", DesIP="10.0.0.2", SrcIP="20.0.0.2", SrcPort=60022, DesPort=22)
# burst流
SMB_PORT1.CreateTCPStream(TxMode='L3_SINGLE_BURST_MODE', BurstCount=100, FrameLen=[128,1500], DesMac="1-1-1", SrcMac="2-2-2", DesIP="10.0.0.2", SrcIP="20.0.0.2", SrcPort=60022, DesPort=22)
# 带vlan的burst流
SMB_PORT1.CreateTCPStream(TxMode='L3_SINGLE_BURST_MODE', BurstCount=100, FrameLen=[128], VlanID=10, DesMac="1-1-1", SrcMac="2-2-2", DesIP="10.0.0.2", SrcIP="20.0.0.2", SrcPort=60022, DesPort=22)
```

---

## 场景 2: IPv4源Port递增流量创建

**说明**: 提示: 以步长1的方式递增，递变数量为10的持续流

### Python示例

```python
SMB_PORT1.CreateTCPStream(TxMode='L3_CONTINUOUS_MODE', FrameLen=[128], FrameRate=20, DesMac="1-1-1", SrcMac="2-2-2", DesIP="10.0.0.2", SrcIP="20.0.0.2", SrcPort=60022, DesPort=22, PortMode="PORT_INC_SRC_PORT", PortCount1=10, PortStepCount1=1)
```

---

## 场景 3: IPv4源PORT和目的port同时递减流量创建

**说明**: 提示: 分别以步长2、3的方式递减，递变数量为10、11, vlan为2的burst流

### Python示例

```python
SMB_PORT1.CreateTCPStream(TxMode='L3_SINGLE_BURST_MODE', BurstCount=30, FrameLen=[100], FrameRate=121, VlanID=2,DesMac="1-1-1", SrcMac="2-2-2", DesIP="10.0.0.2", SrcIP="20.0.0.2", SrcPort=60022, DesPort=22, PortMode="PORT_DEC_SRC_PORT_AND_DST_PORT", PortCount1=10, PortStepCount1=2, PortCount2=11, PortStepCount2=3)
```

---

## 场景 4: IPv6普通流量创建

### Python示例

```python
# 持续流
SMB_PORT1.CreateIPv6TCPStream(TxMode='L3_CONTINUOUS_MODE', DesMac='0-1-1', SrcMac='1-1-1', DesIP='2000::2', SrcIP='2000::1', SrcPort=60022, DesPort=22)
# burst流
SMB_PORT1.CreateIPv6TCPStream(TxMode='L3_SINGLE_BURST_MODE', FrameLen=128, Utilization=1, BurstCount=10, DesMac='0-1-1', SrcMac='1-1-1', DesIP='2000::2', SrcIP='2000::1', SrcPort=60022, DesPort=22)
# 带vlan的burst流
SMB_PORT1.CreateIPv6TCPStream(TxMode='L3_SINGLE_BURST_MODE', FrameLen=128, Utilization=1, BurstCount=10, VlanID=2, DesMac='0-1-1', SrcMac='1-1-1', DesIP='2000::2', SrcIP='2000::1', SrcPort=60022, DesPort=22)
```

---

## 场景 5: IPv6目的PORT递减流量创建

**说明**: 提示: 以步长3的方式，递变数量为10的持续流

### Python示例

```python
SMB_PORT1.CreateIPv6TCPStream(TxMode='L3_CONTINUOUS_MODE', FrameLen=[128], FrameRate=20, DesMac="1-1-1", SrcMac="2-2-2", DesIP="2000::2", SrcIP="2001::2", SrcPort=60022, DesPort=22, PortMode="PORT_DEC_DST_PORT", PortCount1=10, PortStepCount1=3)
```

---

## 场景 6: IPv6源PORT和目的PORT同时递增流量创建

**说明**: 提示: 均以步长3的方式，递变数量为10，vlan为2的持续流

### Python示例

```python
SMB_PORT1.CreateIPv6TCPStream(TxMode='L3_CONTINUOUS_MODE', FrameLen=[128], FrameRate=20, DesMac="1-1-1", SrcMac="2-2-2", DesIP="2000::2", SrcIP="2001::2", SrcPort=60022, DesPort=22, PortMode="PORT_DEC_SRC_PORT_AND_DST_PORT", PortCount1=10, PortStepCount1=3)
```

---

## 使用说明

### 适用场景
- 自动化测试脚本开发
- 测试场景验证
- 测试仪功能学习

### 注意事项
1. 示例代码中的参数值（如IP地址、MAC地址）需要根据实际环境修改
2. 端口名称（如SMB_PORT1）需要根据实际拓扑配置修改
3. 建议先理解示例代码的逻辑，再应用到实际测试中

## 文档信息
- **源文档**: 02_TCP流量创建.html
- **生成时间**: 2026-04-25
- **场景数量**: 6
