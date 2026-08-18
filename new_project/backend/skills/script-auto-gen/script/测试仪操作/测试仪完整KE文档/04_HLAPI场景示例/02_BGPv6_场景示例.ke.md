---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.2. BGPv6, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 02_BGPv6.html
---

# 5.2. BGPv6 场景示例

## 概述

本文档提供 5.2. BGPv6 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.2. BGPv6

### Python示例

```python
#设备侧配置
gl.DUT01.send(f'''
        return
        system-view
        bgp 200
        router-id 2.2.2.2
        peer 11:1::1 as-number 100
        peer 12:1::1 as-number 300
        #
        address-family ipv6 unicast
        peer 11:1::1 enable
        peer 12:1::1 enable
        interface {gl.DUT01.PORT1.intf}
        p l r
        y
        ipv6 add 11:1::254 24
        interface {gl.DUT01.PORT2.intf}
        p l r
        y
        ipv6 add 12:1::254 24
        ''')

#测试仪配置
BGPv6router1 = gl.TM.PORT1.CreateRouter(RouterName='bgpv6router1', RouterType='BgpV6Router',RouterId="11.1.1.1", FlagPing=True)
BGPv6router2 = gl.TM.PORT2.CreateRouter(RouterName='bgpv6router2', RouterType='BgpV6Router',RouterId="12.1.1.1", FlagPing=True)
BGPv6router1.BgpV6SetSession(SutAs=200, TesterAs=100, SutIp="11:1::254", TesterIp="11:1::1",GateWay="11:1::254")
BGPv6router2.BgpV6SetSession(SutAs=200, TesterAs=300, SutIp="12:1::254", TesterIp="12:1::1",GateWay="12:1::254")
BGPv6router1.BgpV6CreateRouteBlock(BlockName='bgp_block1', AddressFamily='ipv6', FirstRoute="99:1::1", PrefixLen=64, RouteNum=10, NEXTHOP="11:1::1")
BGPv6router2.BgpV6CreateRouteBlock(BlockName='bgp_block2', AddressFamily='ipv6', FirstRoute="99:2::1", PrefixLen=64, RouteNum=10, NEXTHOP="12:1::1")
BGPv6router1.BgpV6Enable()
BGPv6router2.BgpV6Enable()
gl.TM.PORT1.StartRouter()
gl.TM.PORT2.StartRouter()

#验证BGP邻居状态
gl.DUT01.CheckCommand('检查BGP邻居建立', cmd='display bgp peer ipv6', expect=[("11:1::1", "Established"), ("12:1::1", "Established")], stop_max_attempt=30, wait_fixed=2)

#测试仪发送流量
traffic1 = gl.TM.PORT1.CreateTraffic(TrafficName='traffic1')
traffic1.CreateProfile(Name='profile1', TrafficLoad=1000, TrafficLoadUnit='fps')
stream1 = traffic1.CreateStream(StreamName='stream1', FrameLen=128, ProfileName='profile1', SrcPoolName=['bgp_block1'], DstPoolName=['bgp_block2'])
gl.TM.PORT1.StartTraffic()
#测试仪检查流量
gl.TM.PORT2.CheckStreamStats('traffic1预期收到BGP_block1->bgp_block2流量，并且速率为1000', stream='stream1', rcv_rate=1000, stop_max_attempt=3, wait_fixed=5)
gl.TM.PORT1.StopTraffic()

#删除设备测配置
gl.DUT01.send(f'''
        return
        system-view
        undo bgp
        y
        interface {gl.DUT01.PORT1.intf}
        undo ipv6 add
        interface {gl.DUT01.PORT2.intf}
        undo ipv6 add
        quit
        ''')
#删除测试仪配置
gl.TM.PORT1.StopRouter()
gl.TM.PORT2.StopRouter()
gl.TM.PORT1.DestroyRouter()
gl.TM.PORT2.DestroyRouter()
gl.TM.PORT1.Reset()
gl.TM.PORT2.Reset()
gl.TM.ResetSession()

#========================================变量定义===============================================#
routerid1="99.1.1.1"                                                ;#TestCenter模拟设备RouterID
ipv6firstRoute1="2001::0"                           ;#起始ipv6地址
routeNum=1000                                                   ;#打入路由数目
ProcID_10=100                             ;#bgp procID
ProcID_20=10                     ;#进程号
aspath=[1,[2]]
sutip='2018::1'
testerip='2018::2'
nexthop='2018::3'
# 使能BGPv6 ROUTER
bgpv6router1 = SMB_PORT1.CreateRouter(RouterName='bgpv6router1', RouterType='BgpV6Router',
    RouterId=routerid1, FlagPing=True)
# BGPv6协议仿真参数设置
bgpv6router1.BgpV6SetSession(SutAs=ProcID_10, TesterAs=ProcID_20, SutIp=sutip, TesterIp=testerip)
# 添加BGPv6路由
bgpv6router1.BgpV6CreateRouteBlock(BlockName='block1', AddressFamily='ipv6', FirstRoute=ipv6firstRoute1, PrefixLen=64,
    RouteNum=routeNum, NEXTHOP=nexthop, ASPATH=aspath)
# 使能BGPv6进程Active
bgpv6router1.BgpV6Enable()
# 启动BGPv6协议仿真
SMB_PORT1.StartRouter()
#开始通告BGP4+路由
bgpv6router1.BgpV6AdvertiseRouteBlock(BlockName='block1')
#测试仪撤销BGP4+路由
bgpv6router1.BgpV6WithdrawRouteBlock(BlockName='block1')
# 停止BGPv6协议仿真
SMB_PORT1.StopRouter()
#删除bgpv6路由
bgpv6router1.BgpV6DeleteRouteBlock(BlockName='block1')
#删除bgpV6router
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
- **源文档**: 02_BGPv6.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
