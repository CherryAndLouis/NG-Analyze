---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.7. IGMPoverDHCP, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 07_IGMPoverDHCP.html
---

# 5.7. IGMPoverDHCP 场景示例

## 概述

本文档提供 5.7. IGMPoverDHCP 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.7. IGMPoverDHCP

### Python示例

```python
#变量配置
routerid='192.0.0.1'
firstAddress='225.0.0.2'
ipaddr='192.85.1.3'
srcmac='00:00:10:10:00:01'
ipgateway='192.85.1.1'

# 创建IGMPoDHCP类Router
dhcphost1=ctx.port1.CreateRouter(RouterName="dhcphost1", RouterType="igmpodhcp", RouterId=routerid)
# 配置 IGMPoDHCP Router 的参数
dhcphost1.SetSession(Encapsulation='EthernetII', Count=1)
# 配置 DHCP Host
dhcphost1.DhcpSetSession(AutoRetryNum=1)
# dhcphost1设置igmp host属性
dhcphost1.IgmpSetSession(SrcMac=srcmac,Ipv4Addr=ipaddr, Ipv4AddrGateway=ipgateway,ProtocolType='IGMPv2')
# dhcphost1上创建 IGMP Group
dhcphost1.IgmpCreateGroupPool(GroupPoolName="Group1",StartIP=firstAddress,GroupIncrement=1,GroupCnt=5,SrcStartIP=ipaddr)
# 关闭igmpoDhcp的仿真功能
dhcphost1.Disable()
# 使能igmpoDhcp仿真功能
dhcphost1.Enable()
# 测试仪ctx端口1启动协议仿真
ctx.port1.StartRouter()
time.sleep(3)
# dhcphost1开始进入仿真初始状态
dhcphost1.DhcpBind()
time.sleep(3)
# 获取dhcphost1的相关统计信息
RxFrameCount, TxFrameCount = dhcphost1.IgmpRetrieveRouterStats(RxFrameCount="RxFrameCount",TxFrameCount="TxFrameCount")
print("RxFrameCount:",RxFrameCount)
print("TxFrameCount:",TxFrameCount)
Count = dhcphost1.DhcpRetrieveRouter(Count="Count")
print("Count:",Count)
# 释放 dhcp host
dhcphost1.DhcpRelease()
# 删除dhcphost1下的组播池
dhcphost1.IgmpDeleteGroupPool()
# 关闭igmpoDhcp的仿真功能
dhcphost1.Disable()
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
- **源文档**: 07_IGMPoverDHCP.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
