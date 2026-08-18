---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.10. OSPF, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 10_OSPF.html
---

# 5.10. OSPF 场景示例

## 概述

本文档提供 5.10. OSPF 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.10. OSPF

### Python示例

```python
#变量配置
DUT1RouterID="10.10.10.10"
DUT2RouterID="22.22.22.22"
OSPFProcessID=1
OSPFAreaID="0.0.0.0"
firstRoute1="211.1.1.0"
routerid1="99.1.1.1"
routerid2="99.1.2.1"
routerid3="99.1.3.1"
test_count=10
routeNum=1000
fps=422297
pktlen=128
#TestMaster 创建OSPF ROUTER，并使能协议仿真
ospfv2Router1=SMB_PORT1.CreateRouter(RouterType="ospfv2", RouterName="ospfv2Router1", RouterId=routerid1, FlagPing=True)
ospfv2Router2=SMB_PORT2.CreateRouter(RouterType="ospfv2", RouterName="ospfv2Router2", RouterId=routerid2, FlagPing=True)
ospfv2Router3=SMB_PORT3.CreateRouter(RouterType="ospfv2", RouterName="ospfv2Router3", RouterId=routerid3, FlagPing=True)
ospfv2Router1.Ospfv2SetSession(ipaddr="10.1.1.1", sutipaddress="10.1.1.2", abr=True, networktype="native")
ospfv2Router2.Ospfv2SetSession(ipaddr="20.1.1.1", sutipaddress="20.1.1.2", abr=True, networktype="native")
ospfv2Router3.Ospfv2SetSession(ipaddr="30.1.1.1", sutipaddress="30.1.1.2", abr=True, networktype="native")
ospfv2Router1.Ospfv2CreateSummaryLsa(Lsaname="test", advertisingrouter="10.1.1.1", FirstAddress=firstRoute1, Prefixlength=24, NumAddress=routeNum)
ospfv2Router2.Ospfv2CreateSummaryLsa(Lsaname="test1", advertisingrouter="20.1.1.1", FirstAddress=firstRoute1, Prefixlength=24, NumAddress=routeNum)
ospfv2Router1.Ospfv2Enable()
ospfv2Router2.Ospfv2Enable()
ospfv2Router3.Ospfv2Enable()
#启动协议仿真
SMB_PORT1.StartRouter()
SMB_PORT2.StartRouter()
SMB_PORT3.StartRouter()
#去使能ospf
ospfv2Router1.Ospfv2Disable()
ospfv2Router2.Ospfv2Disable()
ospfv2Router3.Ospfv2Disable()
#停止协议仿真
SMB_PORT1.StopRouter()
SMB_PORT2.StopRouter()
SMB_PORT3.StopRouter()
#删除ospfrouter
SMB_PORT1.DestroyRouter()
SMB_PORT2.DestroyRouter()
SMB_PORT3.DestroyRouter()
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
- **源文档**: 10_OSPF.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
