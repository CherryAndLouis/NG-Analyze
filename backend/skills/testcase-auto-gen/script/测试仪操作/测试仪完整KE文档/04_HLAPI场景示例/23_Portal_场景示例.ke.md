---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.23. Portal, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 23_Portal.html
---

# 5.23. Portal 场景示例

## 概述

本文档提供 5.23. Portal 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.23. Portal

### Python示例

```python
# 在测试仪ctx端口1创建portal router对象 portal
ctx.port1.CreateAccessHost(HostName='Host1',ipv6sutaddr="2018::1",Ipv6Mask=64,Ipv6LinkLocalAddr='fe80::11')
portal = ctx.port1.CreateRouter(RouterName='portal',RouterType='Portalclient',HostName='Host1')
# portal 设置协议仿真参数
portal.SetSession(Count=5, UserName='TestMaster', Password="TestMaster",
    ServerType="imc", ConnectRate=100, AuthType='direct', userip=True, usermac=True,
    devType=True, nasip=True, nasid=True, naspportid=True, ssid=True,
    Ipv6Addr="2018::2",GateWay="2018::1",VlanId1=10,VlanIdModifier1=1,VlanId2=100,VlanIdModifier2=1)
# portal 使能会话
portal.Enable()
# 测试仪ctx端口1启动协议仿真
ctx.port1.StartRouter()
# 停止portal会话
portal.Disable()
# 停止路由仿真
ctx.port1.StopRouter()
# 销毁已创建的Router对象
ctx.port1.DestroyRouter()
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
- **源文档**: 23_Portal.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
