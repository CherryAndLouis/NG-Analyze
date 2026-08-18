---
tags: [test-automation, testmaster, scenario-example]
keywords: [3.7. 创建custom自定义流量, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 06_custom自定义流量创建.html
---

# 3.7. 创建custom自定义流量 场景示例

## 概述

本文档提供 3.7. 创建custom自定义流量 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 普通流量创建

### Python示例

```python
Pkt = '74 ea c8 ba 27 be 00 00 00 00 00 01 08 00 45 00 00 28 00 00 00 00 10 06 0e aa 8e 11 c0 02 8e 11 c0 01 eb 13 00 b3 00 00 00 00 00 00 00 00 50 00 40 00 e7 f6 00 00'
# 持续流
SMB_PORT1.CreateCustomStream(FrameLen=128,FrameRate=100,TxMode='L3_CONTINUOUS_MODE',ProHeader=Pkt)
# burst流
SMB_PORT1.CreateCustomStream(FrameLen=128,FrameRate=100,TxMode='L3_SINGLE_BURST_MODE',BurstCount=20,ProHeader=Pkt)
```

---


## 场景 2: 递变流量创建

### Python示例

```python
Pkt = '74 ea c8 ba 27 be 00 00 00 00 00 01 08 00 45 00 00 28 00 00 00 00 10 06 0e aa 8e 11 c0 02 8e 11 c0 01 eb 13 00 b3 00 00 00 00 00 00 00 00 50 00 40 00 e7 f6 00 00'
# 持续流
SMB_PORT1.CreateCustomStream(FrameLen=128,FrameRate=100,TxMode='L3_CONTINUOUS_MODE',ProHeader=Pkt, ModifierList=[[1,"HVFD_INCR",6,0,"74 ea c8 ba 27 be",10],[2,"HVFD_DECR",4,26,"8e 11 c0 02",10]])
# burst流
SMB_PORT1.CreateCustomStream(FrameLen=128,FrameRate=100,TxMode='L3_SINGLE_BURST_MODE',BurstCount=20,ProHeader=Pkt, ModifierList=[[1,"HVFD_INCR",6,0,"74 ea c8 ba 27 be",10],[2,"HVFD_DECR",4,26,"8e 11 c0 02",10]])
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
- **源文档**: 06_custom自定义流量创建.html
- **生成时间**: 2026-04-25
- **场景数量**: 2
