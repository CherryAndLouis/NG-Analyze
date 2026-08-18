---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.6. IGMP, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 06_IGMP.html
---

# 5.6. IGMP 场景示例

## 概述

本文档提供 5.6. IGMP 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.6. IGMP

### Python示例

```python
#变量配置
routerid='192.0.0.1'
firstAddress='192.1.1.1'
ipaddr='192.85.1.3'
srcmac='00:00:10:10:00:01'
ipgateway='192.85.1.1'

# 在测试仪ctx端口1创建IGMP主机igmphost1
igmphost1=ctx.port1.CreateRouter(RouterName="igmphost1",RouterType="igmphost",RouterId=routerid,FlagPing=True)
# igmphost1设置igmp主机属性
igmphost1.SetSession(SrcMac=srcmac,Ipv4Addr=ipaddr, Ipv4AddrGateway=ipgateway,ProtocolType='IGMPv2')
# igmphost1上创建1个组播池Group1
igmphost1.CreateGroupPool(GroupPoolName="Group1",StartIP=firstAddress,GroupIncrement=1,GroupCnt=5)
# 配置igmphost1的IGMP Group属性
igmphost1.SetGroupPool(GroupPoolName="Group1",SrcStartIP=ipaddr,SrcCnt=1,SrcIncrement=5,DeviceGroupMapping='many-to-many')
# igmphost1使能imgp协议仿真功能
igmphost1.Enable()
# 测试仪ctx端口1启动协议仿真
ctx.port1.StartRouter()
# igmphost1发送IGMP report
igmphost1.SendReport()
time.sleep(3)
# 获取igmphost1的相关统计信息
RxFrameCount, TxFrameCount = igmphost1.RetrieveRouterStats(RxFrameCount="RxFrameCount",TxFrameCount="TxFrameCount")
print("RxFrameCount:",RxFrameCount)
print("TxFrameCount:",TxFrameCount)
# igmphost1发送IGMP Leave
igmphost1.SendLeave()
# 删除igmphost1下的组播池
igmphost1.DeleteGroupPool()
# igmphost1去使能IGMP协议仿真功能
igmphost1.Disable()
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
- **源文档**: 06_IGMP.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
