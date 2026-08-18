---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.22. MLD, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 22_MLD.html
---

# 5.22. MLD 场景示例

## 概述

本文档提供 5.22. MLD 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.22. MLD

### Python示例

```python
#变量配置
routerid='1.1.1.1'
firstAddress='ff1e::1111'
ipv6addr='1::1'

# 在测试仪ctx端口1创建mld router对象mldrouter
mldrouter = ctx.port1.CreateRouter(RouterName='mldrouter', RouterType="MldHost",RouterId=routerid)
# mldrouter设置mld协议仿真参数
mldrouter.SetSession(ProtocolType='MLDv1', Ipv6Addr=ipv6addr)
# mldrouter创建 MLD Group
mldrouter.CreateGroupPool(GroupPoolName='group1', StartIP=firstAddress)
# 配置mldrouter的MLD Group属性
mldrouter.SetGroupPool(GroupPoolName='group1', StartIP=firstAddress,PrefixLen=128, GroupCnt=10, GroupIncrement=1)
# mldrouter使能mld会话
mldrouter.Enable()
# 测试仪ctx端口1启动协议仿真
ctx.port1.StartRouter()
# 发送MLD Join(组播加入)报文
mldrouter.SendReport()
# 获取当前mld Host的相关统计信息
RxFrameCount, TxFrameCount = mldrouter.RetrieveRouterStats(RxFrameCount="RxFrameCount",TxFrameCount="TxFrameCount")
print("RxFrameCount:",RxFrameCount)
print("TxFrameCount:",TxFrameCount)
# mldrouter删除组播组group1
mldrouter.DeleteGroupPool(GroupPoolName='group1')
# 停止Mld Host会话
mldrouter.Disable()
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
- **源文档**: 22_MLD.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
