---
tags: [test-automation, testmaster, scenario-example]
keywords: [3.8. Set接口创建自定义流量, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 07_set接口流量创建.html
---

# 3.8. Set接口创建自定义流量 场景示例

## 概述

本文档提供 3.8. Set接口创建自定义流量 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: SetCustomPkt创建流量

### Python示例

```python
Pkt = '74 ea c8 ba 27 be 00 00 00 00 00 01 08 00 45 00 00 28 00 00 00 00 10 06 0e aa 8e 11 c0 02 8e 11 c0 01 eb 13 00 b3 00 00 00 00 00 00 00 00 50 00 40 00 e7 f6 00 00'
SMB_PORT1.SetCustomPkt(pktValue=Pkt)
# 设置包长
SMB.PORT1.SetTxPacketSize(72)
#端口发送报文速率为100 pps
SMB.PORT1.SetTxSpeed(Utilization='100', Mode='PktPerSec')
# 持续流
SMB.PORT1.SetTxMode("L3_CONTINUOUS_MODE")
# 设置报文过滤条件
SMB.PORT1.SetTrig(offset1=0, pattern1="0x01 0x00 0x0c 0xcc 0xcc 0xcd", TrigMode="&&", offset2=14, pattern2="0xab 0xb9")
# 清除端口统计
SMB.PORT1.Clear()
# 启动流量
SMB.PORT1.Run()
after 10000
# 停止流量
SMB.PORT1.Stop()
# 获取端口RcvTrig值
rcvTrigCount = SMB.PORT1.GetPortInfo('RcvTrig')
```

---


## 场景 2: SetArpPkt创建流量

### Python示例

```python
args_dict = {'PacketLen':60, 'DesMac':"1-1-1", 'ArpDesIP':"10.0.0.10", 'ArpSrcIP':"20.0.0.20"}
SMB_PORT1.SetArpPkt(**args_dict)
```

---


## 场景 3: 递变流量创建

**说明**: 提示: 根据脚本需要进行设置，在SetCustomPkt接口创建完流量后进行设置

### Python示例

```python
SMB_mac2 = "1-1-1"
SMB_mac2 = IPAddress.format_mac_address(SMB_mac2,splitchar=' ')
SMB_PORT1.SetCustomVFD(Id=1, Mode='HVFD_INCR', Range=6, Offset=48, Data=SMB_mac2, DataCount=255)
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
- **源文档**: 07_set接口流量创建.html
- **生成时间**: 2026-04-25
- **场景数量**: 3
