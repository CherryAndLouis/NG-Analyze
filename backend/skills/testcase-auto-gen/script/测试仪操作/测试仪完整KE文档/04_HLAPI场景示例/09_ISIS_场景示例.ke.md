---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.9. ISIS, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 09_ISIS.html
---

# 5.9. ISIS 场景示例

## 概述

本文档提供 5.9. ISIS 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.9. ISIS

### Python示例

```python
#设备侧配置
gl.DUT01.send(f'''
        return
        system-view
        isis 1
        is-level level-2
        network-entity 10.0000.0000.0001.00
        interface {gl.DUT01.PORT1.intf}
        p l r
        y
        ip add 11.1.1.254 24
        isis enable 1
        interface {gl.DUT01.PORT2.intf}
        p l r
        y
        ip add 12.1.1.254 24
        isis enable 1
        ''')

#测试仪配置
isisRouter1= gl.TM.PORT1.CreateRouter(RouterName="IsisRouter1", RouterType="IsisRouter")
isisRouter1.IsisSetSession(Ipv4Addr="11.1.1.1", Ipv4PrefixLen=24, GateWay="11.1.1.254", SystemId="1100.0000.0001", AreaId="0001", RoutingLevel="l2")
isisRouter1.IsisCreateRouteBlock(BlockName="isisBlock1", SystemId="1100.0000.0001", FirstAddress="99.11.1.1", PrefixLen=24, NumAddress=10, Modifier=1)

isisRouter2= gl.TM.PORT2.CreateRouter(RouterName="IsisRouter2", RouterType="IsisRouter")
isisRouter2.IsisSetSession(Ipv4Addr="12.1.1.1", Ipv4PrefixLen=24, GateWay="12.1.1.254", SystemId="1200.0000.0001", AreaId="0001", RoutingLevel="l2")
isisRouter2.IsisCreateRouteBlock(BlockName="isisBlock2", SystemId="1200.0000.0001", FirstAddress="99.12.1.1", PrefixLen=24, NumAddress=10, Modifier=1)

#使能一个Router的仿真功能
isisRouter1.IsisEnable()
isisRouter2.IsisEnable()
#Start协议仿真

gl.TM.PORT1.StartRouter()
gl.TM.PORT2.StartRouter()
#测试仪发送流量

traffic1 = gl.TM.PORT1.CreateTraffic(TrafficName='traffic1')
traffic1.CreateProfile(Name='profile1', TrafficLoad=1000, TrafficLoadUnit='fps')
stream1 = traffic1.CreateStream(StreamName='stream1', FrameLen=128, ProfileName='profile1', SrcPoolName=['isisBlock1'], DstPoolName=['isisRouter2'])
gl.TM.PORT1.StartTraffic()

#验证ISIS邻居状态
gl.DUT01.CheckCommand('检查ISIS邻居建立', cmd='display isis peer', expect=['_group(System ID: 1100.0000.0001, State: Up)', '_group(System ID: 1200.0000.0001, State: Up)'], stop_max_attempt=10, wait_fixed=2)
atf_wait("50s", 30)

gl.TM.PORT2.CheckStreamStats('traffic1预期收到isisBlock1->isisBlock2流量，并且速率为1000', stream='stream1', rcv_rate=1000, stop_max_attempt=3, wait_fixed=10)
gl.TM.PORT1.StopTraffic()

#清除设备侧配置
gl.DUT01.send(f'''
        return
        system-view
        undo int lo0
        interface {gl.DUT01.PORT1.intf}
        undo ipv add
        undo isis ipv6 enable
        interface {gl.DUT01.PORT2.intf}
        undo ipv add
        undo isis ipv6 enable
        quit
        undo isis 1
        y
        ''')
#清除测试仪配置
gl.TM.PORT1.StopRouter()
gl.TM.PORT2.StopRouter()
gl.TM.PORT1.DestroyRouter()
gl.TM.PORT2.DestroyRouter()
gl.TM.PORT1.Reset()
gl.TM.PORT2.Reset()
gl.TM.ResetSession()

# 变量配置
proId = 1
firstip = "141.1.1.0"
firstsysid = "1000.0000.0001"
RtrMasklen = 32
Rtnums = 10000
incrlen = 1
grows = 2
gcols = 2
#TestMaster创建ISIS Router
IsisRtr1=SMB_PORT1.CreateRouter(RouterName="IsisRtr1", RouterType="IsisRouter")
#创建ISIS协议仿真参数
IsisRtr1.IsisSetSession(Ipv4Addr="10.1.1.1", Ipv4PrefixLen=24, SystemId="2000.0000.0002", AreaId="0001", RoutingLevel="l2")
#添加ISIS地址池路由
for i in range(grows*gcols):
    var=i+1
    ipfirst=f"141.{var}.{var}.0"
    stemId=f"1000.0000.000{var}"
    NumAddress=grows*gcols
    numaddress=Rtnums/NumAddress
    IsisRtr1.IsisCreateRouteBlock(BlockName="Block1", SystemId=stemId, FirstAddress=ipfirst, PrefixLen=RtrMasklen, NumAddress=NumAddress, Modifier=incrlen)
#使能一个Router的仿真功能
IsisRtr1.IsisEnable()
#Start协议仿真
SMB_PORT1.StartRouter()
#停止协议仿真，删除router
IsisRtr1.IsisDisable()
SMB_PORT1.StopRouter()
SMB_PORT1.DestroyRouter()

# 双协议栈配置
# 变量配置
proId = 1
firstip = "141.1.1.0"
firstsysid = "1000.0000.0001"
RtrMasklen = 32
Rtnums = 10000
incrlen = 1
grows = 2
gcols = 2
#TestMaster创建ISIS Router
IsisRtr1=SMB_PORT1.CreateRouter(RouterName="IsisRtr1", RouterType="IsisRouter")
#创建ISIS协议仿真参数
#AddressFamily用于配置协议栈：
# AddressFamily: str
# IPv4,IPv6,Both（双协议栈） 说明：如果传入参数，默认双栈
IsisRtr1.IsisSetSession(Ipv4Addr="10.1.1.1", Ipv4PrefixLen=24, SystemId="2000.0000.0002", AreaId="0001", RoutingLevel="l2",AddressFamily="both" )
#添加ISIS地址池路由
for i in range(grows*gcols):
    var=i+1
    ipfirst=f"141.{var}.{var}.0"
    stemId=f"1000.0000.000{var}"
    NumAddress=grows*gcols
    numaddress=Rtnums/NumAddress
    IsisRtr1.IsisCreateRouteBlock(BlockName="Block1", SystemId=stemId, FirstAddress=ipfirst, PrefixLen=RtrMasklen, NumAddress=NumAddress, Modifier=incrlen)
#使能一个Router的仿真功能
IsisRtr1.IsisEnable()
#Start协议仿真
SMB_PORT1.StartRouter()
#停止协议仿真，删除router
IsisRtr1.IsisDisable()
SMB_PORT1.StopRouter()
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
- **源文档**: 09_ISIS.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
