---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.4. DHCPv6, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 04_DHCPv6.html
---

# 5.4. DHCPv6 场景示例

## 概述

本文档提供 5.4. DHCPv6 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.4. DHCPv6

### Python示例

```python
#创建一个ipv6的接入协议，协议名称为 Host1 ，网关为FE80::3AA9:1CFF:FE9E:F101，掩码64位，本地链路地址为fe80::11
host1 = SMB_PORT1.CreateAccessHost(HostName="host1", UpperLayer="IPv6", ipv6sutaddr="FE80::3AA9:1CFF:FE9E:F101", Ipv6Mask=64, Ipv6LinkLocalAddr="fe80::11")
#创建dhcpv6的协议，挂载在刚创建的 Host1下
router1 = SMB_PORT1.CreateRouter(RouterType="dhcpv6client", RouterName="router1", HostName="host1")
#修改dhcpv6协议的协议封装类型为ipv6，数量为1，mac地址为00:10:94:00:00:02
router1.SetSession(EmulationMode="Ipv6", Count=1, LocalMac="00:10:94:00:00:02")
#启动协议仿真
router1.Bind()
# or
SMB_PORT1.StartRouter()
#停止协议仿真
router1.Release()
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
- **源文档**: 04_DHCPv6.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
