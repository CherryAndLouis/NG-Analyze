---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.12. PPPOE, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 12_PPPOE.html
---

# 5.12. PPPOE 场景示例

## 概述

本文档提供 5.12. PPPOE 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.12. PPPOE

### Python示例

```python
#创建pppoev4的device，routerid为192.0.0.1
pppoev4 = STC_PORT1.CreateRouter(RouterType="PPPoEClient", RouterName="pppoev4", RouterId="192.0.0.1")
#修改刚创建的device，数量为100，协议绑定自动重试次数为3，地址池为Client，MAC地址为00:11:94:00:00:01，mac地址递增步长为00:00:00:00:00:01，第一层vlan封装类型为0x8100，一层vlan值为66，一层vlan变化步长为0
#配置二层vlan，二层vlan封装为0x8100，二层vlanid为100，二层vlan变化步长为0，认证类型为chapresponder，指定用户名和密码，PPPoE 最大传输时间间隔为3s，PPPoE 最大重传次数为10，上下线速率为10
pppoev4.SetSession(Count=100, AutoRetryNum=3, PoolName="Client", LocalMac="00:11:94:00:00:01", LocalMacModifer="00:00:00:00:00:01", VlanType1="0x8100", VlanId1=66, VlanIdModifier1=0, vlanLayerCnt=2, VlanType2="0x8100",
VlanId2=100, VlanIdModifier2=0, AuthenticationRole="chapresponder", Username="test", Password="h3c_123456", PPPoERetransmitTimer=3, PPPoEMaxRetransmitCount=10, ConnectRate=10, DisconnectRate=10)

#去使能pppoe（去勾选active，默认时使能的，按需配置）
pppoev4.Disable()

#使能pppoe（勾选active，默认时使能的，按需配置）
pppoev4.Enable()

#启动协议
STC_PORT1.StartRouter()

#停止协议
pppoev4.Close()
# or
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
- **源文档**: 12_PPPOE.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
