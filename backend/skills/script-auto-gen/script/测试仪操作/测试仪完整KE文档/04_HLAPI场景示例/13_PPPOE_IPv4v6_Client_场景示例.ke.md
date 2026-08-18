---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.13. PPPOE_ipv4v6_Client, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 13_PPPOE_IPv4v6_Client.html
---

# 5.13. PPPOE_ipv4v6_Client 场景示例

## 概述

本文档提供 5.13. PPPOE_ipv4v6_Client 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.13. PPPOE_ipv4v6_Client

### Python示例

```python
#配置一个pppoev4v6的协议，routerid为192.0.0.1，使能ping
PPPoE_IPv4v6_Client1 = STC_PORT1.CreateRouter(RouterType="PPPoE_IPv4v6_Client", RouterName="PPPoE_IPv4v6_Client1", RouterId="192.0.0.1", FlagPing=True)
#修改刚创建的pppoev4v6协议，数量为1，mac地址为00:11:94:00:00:01，双层vlan，第一层vlan起始值为66，步长为0，二层vlan起始值为100，步长为0，认证类型为CHAP_MD5，用户名test，密码h3c_123456，上下线速率为10
PPPoE_IPv4v6_Client1.Config(deviceCount=1, macStart="00:11:94:00:00:01", vlanLayerCnt=2, vlan1IdStart=66, vlan1IdStep=0, vlan2IdStart=100, vlan2IdStep=0, pppAuthMode="CHAP_MD5", pppAuthUser="test", pppAuthPass="h3c_123456", pppConnectRate=10, pppDisconnectRate=10)
#去使能pppoe（去勾选active，默认时使能的，按需配置）
PPPoE_IPv4v6_Client1.DisconnectPpp()
#使能pppoe（勾选active，默认时使能的，按需配置）
PPPoE_IPv4v6_Client1.ConnectPpp()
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
- **源文档**: 13_PPPOE_IPv4v6_Client.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
