---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.14. PPPOEv6, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 14_PPPOEv6.html
---

# 5.14. PPPOEv6 场景示例

## 概述

本文档提供 5.14. PPPOEv6 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.14. PPPOEv6

### Python示例

```python
#创建一个ipv6的接入协议，协议名称为 host1 ，网关为2019::1，掩码64位
host1 = STC_PORT1.CreateAccessHost(HostName="host1", UpperLayer="IPv6", ipv6sutaddr="2019::1", Ipv6Mask=64)
#创建 pppoev6 的协议，挂载在刚创建的 host1下
pppoev6 = STC_PORT1.CreateRouter(RouterType="PPPoEv6Client", RouterName="pppoev6", HostName="host1")
#修改刚创建的pppoev6协议，数量为1，地址池名称为Client，mac地址为00:11:94:00:00:01，mac地址变化步长为00:00:00:00:00:01，第一层vlan为0x8100，第一层vlan值为66，vlan变化为0，第二层vlan为0x8100，第二层vlan值为100，vlan变化为0
#认证类型为chapresponder，指定用户名和密码，PPPoE 最大传输时间间隔为3s，PPPoE 最大重传次数为10，上下线速率为10
pppoev6.SetSession(Count=1, PoolName="Client", LocalMac="00:11:94:00:00:01", LocalMacModifier="00:00:00:00:00:01", VlanType1="0x8100", VlanId1=66, VlanIdModifier1=0, VlanType2="0x8100", VlanId2=100,
   VlanIdModifier2=0, AuthenticationRole="chapresponder", Username="test", Password="h3c_123456", PPPoERetransmitTimer=3, PPPoEMaxRetransmitCount=10, ConnectRate=10, DisconnectRate=10)
#去使能pppoev6（去勾选active，默认时使能的，按需配置）
pppoev6.Disable()

#使能pppoev6（勾选active，默认时使能的，按需配置）
pppoev6.Enable()

#启动协议
STC_PORT1.StartRouter()

#停止协议
STC_PORT1.StopRouter()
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
- **源文档**: 14_PPPOEv6.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
