---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.11. OSPFv3, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 11_OSPFv3.html
---

# 5.11. OSPFv3 场景示例

## 概述

本文档提供 5.11. OSPFv3 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.11. OSPFv3

### Python示例

```python
#============变量配置区，用户根据需要可自行修改===========#
STCRouterID1="10.0.0.1"
OSPFv3firstRoute1="2001:1::1"
routeNum=100                      ;#测试路由收敛路由数目

#CE设备和测试仪器建立邻居,打入路由
ospfv3Router1=STC_PORT1.CreateRouter(RouterName="ospfv3Router1", RouterType="ospfv3Router", RouterId=STCRouterID1, FlagPing=True)
ospfv3Router1.Ospfv3SetSession(ipaddr="2018::1", SutIpAddress="2018::2", abr=True, networktype="native")
ospfv3Router1.Ospfv3CreateTopRouter(RouterId=STCRouterID1, RouterTypeValue="EBIT", RouterLsaName="RouterLsa22", RouterName="ospfv3Rtr1")
ospfv3Router1.Ospfv3CreateTopExternalPrefixRouteBlock(BlockName="block1", StartingAddress=OSPFv3firstRoute1, prefix=64, number=routeNum, AdvertisingRouterId=STCRouterID1, metric=2, metrictype=True)
ospfv3Router1.Ospfv3Enable()
STC_PORT1.StartRouter()
#清除OSPFv3的配置
ospfv3Router1.Ospfv3Disable()
STC_PORT1.StopRouter()
STC_PORT1.DestroyRouter()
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
- **源文档**: 11_OSPFv3.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
