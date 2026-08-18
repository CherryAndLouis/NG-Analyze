---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.1. BGP, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 01_BGP.html
---

# 5.1. BGP 场景示例

## 概述

本文档提供 5.1. BGP 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.1. BGP

### Python示例

```python
gl.DUT01.send(f'''
        return
        system-view
        bgp 200
        router-id 2.2.2.2
        peer 11.1.1.1 as-number 100
        peer 12.1.1.1 as-number 300
        #
        address-family ipv4 unicast
        peer 11.1.1.1 enable
        peer 12.1.1.1 enable
        interface {gl.DUT01.PORT1.intf}
        p l r
        y
        ip add 11.1.1.254 24
        interface {gl.DUT01.PORT2.intf}
        p l r
        y
        ip add 12.1.1.254 24
        ''')

#测试仪配置
BGPRouter1 = gl.TM.PORT1.CreateRouter(RouterName='BGPRouter1', RouterType='BgpV4Router', RouterId="11.1.1.1", FlagPing=True)
BGPRouter2 = gl.TM.PORT2.CreateRouter(RouterName='BGPRouter2', RouterType='BgpV4Router', RouterId="12.1.1.1", FlagPing=True)
BGPRouter1.BgpV4SetSession(SutAs=200, TesterAs=100, SutIp="11.1.1.254", TesterIp="11.1.1.1",GateWay="11.1.1.254")
BGPRouter2.BgpV4SetSession(SutAs=200, TesterAs=300, SutIp="12.1.1.254", TesterIp="12.1.1.1",GateWay="12.1.1.254")
BGPRouter1.BgpV4CreateRouteBlock(BlockName='BGP_block1', AddressFamily='ipv4', FirstRoute="99.1.1.1", PrefixLen=32, RouteNum=10, NextHop="11.1.1.1")
BGPRouter2.BgpV4CreateRouteBlock(BlockName='BGP_block2', AddressFamily='ipv4', FirstRoute="99.2.1.1", PrefixLen=32, RouteNum=10, NextHop="12.1.1.1")
BGPRouter1.BgpV4Enable()
BGPRouter2.BgpV4Enable()
gl.TM.PORT1.StartRouter()
gl.TM.PORT2.StartRouter()
#测试仪发送流量
traffic1 = gl.TM.PORT1.CreateTraffic(TrafficName='traffic1')
traffic1.CreateProfile(Name='profile1', TrafficLoad=1000, TrafficLoadUnit='fps')
stream1 = traffic1.CreateStream(StreamName='stream1', FrameLen=128, ProfileName='profile1', SrcPoolName=['BGP_block1'], DstPoolName=['BGP_block2'])
gl.TM.PORT1.StartTraffic()

#验证BGP邻居状态
gl.DUT01.CheckCommand('检查BGP邻居建立', cmd='display bgp peer ipv4', expect=[("11.1.1.1", "Established"), ("12.1.1.1", "Established")], stop_max_attempt=30, wait_fixed=2)
#检查测试仪流量
gl.TM.PORT2.CheckStreamStats('traffic1预期收到BGP_block1->BGP_block2流量，并且速率为1000', stream='stream1', rcv_rate=1000, stop_max_attempt=3, wait_fixed=5)

#清除设备侧配置
gl.DUT01.send(f'''
    return
    system-view
    undo bgp
    y
    interface {gl.DUT01.PORT1.intf}
    undo ip add
    interface {gl.DUT01.PORT2.intf}
    undo ip add
    quit
    ''')
#清除测试仪配置
gl.TM.PORT1.StopRouter()
gl.TM.PORT2.StopRouter()
gl.TM.PORT1.DestroyRouter()
gl.TM.PORT2.DestroyRouter()
gl.TM.PORT1.Reset()
gl.TM.PORT2.Reset()
gl.TM.ResetSession()

#变量配置
routerid1='10.1.1.1'
ProcID_10=10
ProcID_20=20
firstRoute1='10.0.0.1'
routeNum=100
aspath=[1,[2]]
sutip='192.168.1.1'
testerip='192.168.1.2'
nexthop='192.168.1.3'
# 测试仪STC.PORT1创建BGP ROUTER
BGPRouter1 = STC_PORT1.CreateRouter(RouterName='BGPRouter1', RouterType='BgpV4Router', RouterId=routerid1, FlagPing=True)
#BGP协议仿真参数设置
BGPRouter1.BgpV4SetSession(SutAs=ProcID_10, TesterAs=ProcID_20, SutIp=sutip, TesterIp=testerip)
#添加BGP路由
BGPRouter1.BgpV4CreateRouteBlock(BlockName='block1', AddressFamily='ipv4', FirstRoute=firstRoute1, PrefixLen=32, RouteNum=routeNum, NextHop=nexthop, ASPATH=aspath)
#使能BGP进程Active
BGPRouter1.BgpV4Enable()
#启动BGP协议仿真
STC_PORT1.StartRouter()
#宣告bgp路由
BGPRouter1.BgpV4AdvertiseRouteBlock(BlockName='block1')
#撤销BGP路由block1
BGPRouter1.BgpV4WithdrawRouteBlock(BlockName='block1')
#删除bgp路由
BGPRouter1.BgpV4DeleteRouteBlock(BlockName='block1')
#去使能bgp
BGPRouter1.BgpV4Disable()
#停止协议仿真
STC_PORT1.StopRouter()
#删除bgprouter
STC_PORT1.DestroyRouter()

#批量接口配置举例：
#变量配置
routerid1='10.1.1.1'
ProcID_10=10
ProcID_20=20
firstRoute1='10.0.0.1'
routeNum=100
aspath=[1,[2]]
sutip='192.168.1.1'
testerip='192.168.1.2'
nexthop='192.168.1.3'
# 测试仪STC.PORT1创建BGP ROUTER
BGPRouter1 = STC_PORT1.CreateRouter(RouterName='BGPRouter1', RouterType='BgpV4Router', RouterId=routerid1, FlagPing=True)
#BGP协议仿真参数设置(批量接口配置)
#参数说明：
#Count：deviceblock上挂载的bgp router数量
#VlanType1：BGP 发出的报文 vlanId，目前支持二层 vlan 封装：该处值为枚举类型：0x8100, 0x9100,0x88A8,0x9200
#VlanId1 :一层 VlanId
#VlanIdModifier1 : 一层 vlanId 变化步长，数量同Count
#VlanPriority1:一层 vlan 的优先级
#VlanType2，VlanId2，VlanIdModifier2 Count，VlanPriority  为二层参数
BGPRouter1.BgpV4SetSession(SutAs=ProcID_10, TesterAs=ProcID_20, SutIp=sutip, TesterIp=testerip, Count=10,VlanType1='0x8100',VlanId1=100,VlanIdModifier1=1,VlanPriority1=1)
#添加BGP路由
BGPRouter1.BgpV4CreateRouteBlock(BlockName='block1', AddressFamily='ipv4', FirstRoute=firstRoute1, PrefixLen=32, RouteNum=routeNum, NextHop=nexthop, ASPATH=aspath)
#使能BGP进程Active
BGPRouter1.BgpV4Enable()
#启动BGP协议仿真
STC_PORT1.StartRouter()
#宣告bgp路由
BGPRouter1.BgpV4AdvertiseRouteBlock(BlockName='block1')
atf_wait('等待60s', 60)
#撤销BGP路由block1
BGPRouter1.BgpV4WithdrawRouteBlock(BlockName='block1')
#删除bgp路由
BGPRouter1.BgpV4DeleteRouteBlock(BlockName='block1')
#去使能bgp
BGPRouter1.BgpV4Disable()
#停止协议仿真
STC_PORT1.StopRouter()
#删除bgprouter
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
- **源文档**: 01_BGP.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
