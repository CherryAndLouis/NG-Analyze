---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.3. DHCP, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 03_DHCP.html
---

# 5.3. DHCP 场景示例

## 概述

本文档提供 5.3. DHCP 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.3. DHCP

### Python示例

```python
#========================================变量定义===============================================#
dut2_snooping_vlan=3000
dut1_Server_address="12.0.0.1"
routerid1="192.0.0.1"
mac1="00:00:00:19:85:10"
mac2="00:00:00:00:00:00"

#创建DHCP Client
dhcphost1=SMB_PORT1.CreateRouter(RouterName="dhcphost1", RouterType="dhcpclient", RouterId=routerid1)
#配置Dhcp Client
dhcphost1.SetSession(Count=1, AutoRetryNum=1, PoolName="GServer", LocalMacModifer=mac2, LocalMac=mac1, VlanType1="0x8100", VlanId1=dut2_snooping_vlan, VlanIdModifier1=1)
dhcphost1.SetSession(FlagGateway=True, Ipv4Gateway=dut1_Server_address, FlagBroadcast=True, FlagRelayAgentOption=False)
#用户上线
dhcphost1.Enable()
# or
SMB_PORT1.StartRouter()
#释放地址
dhcphost1.Release()
#停止协议仿真
SMB_PORT1.StopRouter()
#删除bgprouter
SMB_PORT1.DestroyRouter()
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
- **源文档**: 03_DHCP.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
