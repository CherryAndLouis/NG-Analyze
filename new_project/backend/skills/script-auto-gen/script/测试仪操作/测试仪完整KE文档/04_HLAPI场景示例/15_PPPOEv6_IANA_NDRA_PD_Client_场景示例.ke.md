---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.15. PPPOEv6_IANA_NDRA_PD_Client, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 15_PPPOEv6_IANA_NDRA_PD_Client.html
---

# 5.15. PPPOEv6_IANA_NDRA_PD_Client 场景示例

## 概述

本文档提供 5.15. PPPOEv6_IANA_NDRA_PD_Client 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.15. PPPOEv6_IANA_NDRA_PD_Client

### Python示例

```python
# 创建PPPoE_IANA_NDRA_PD_Client Client
Router1=SMB_PORT1.CreateRouter(RouterName="Router1", RouterType="PPPoE_IANA_NDRA_PD_Client")
# 配置PPPoE_IANA_NDRA_PD_Client Client
Router1.Config(macStart="00:11:94:00:00:01", pppAuthMode="CHAP_MD5", pppAuthUser="u1", pppAuthPass="123", dhcpv6EmulationMode="DHCPV6", pppConnectRate=400, pppDisconnectRate=400, dhcpv6ConnectRate=400, dhcpv6DisconnectRate=400)
# PPP用户拨号上线
Router1.ConnectPpp()
# Dhcpv6用户拨号上线
Router1.ConnectDhcpv6()
# 获取PPP拨号统计信息
PppStats = Router1.GetPppStats()
# 获取Dhcpv6拨号统计信息
Dhcpv6Stats = Router1.GetDhcpv6Stats()
# Dhcpv6用户下线
Router1.DisconnectDhcpv6()
# PPP用户下线
Router1.DisconnectPpp()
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
- **源文档**: 15_PPPOEv6_IANA_NDRA_PD_Client.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
