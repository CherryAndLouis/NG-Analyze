---
tags: [test-automation, testmaster, scenario-example]
keywords: [3.6. 创建ARP流量, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 05_ARP流量创建.html
---

# 3.6. 创建ARP流量 场景示例

## 概述

本文档提供 3.6. 创建ARP流量 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 普通流量创建

### Python示例

```python
# 持续流
SMB_PORT1.CreateARPStream(TxMode='L3_CONTINUOUS_MODE', FrameLen=[128], FrameRate=20, ArpDesMac="1-1-1", ArpSrcMac="2-2-2", ArpDesIP="10.0.0.2", ArpSrcIP="20.0.0.2")
# burst流
SMB_PORT1.CreateARPStream(TxMode='L3_SINGLE_BURST_MODE', BurstCount=100, FrameLen=[128,1500], ArpDesMac="1-1-1", ArpSrcMac="2-2-2", ArpDesIP="10.0.0.2", ArpSrcIP="20.0.0.2")
# 带vlan的burst流
SMB_PORT1.CreateARPStream(TxMode='L3_SINGLE_BURST_MODE', BurstCount=100, FrameLen=[128], VlanID=10, ArpDesMac="1-1-1", ArpSrcMac="2-2-2", ArpDesIP="10.0.0.2", ArpSrcIP="20.0.0.2")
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
- **源文档**: 05_ARP流量创建.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
