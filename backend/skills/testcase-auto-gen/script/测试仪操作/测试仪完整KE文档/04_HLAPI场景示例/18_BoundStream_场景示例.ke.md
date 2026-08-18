---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.18. 绑定流示例, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 18_BoundStream.html
---

# 5.18. 绑定流示例 场景示例

## 概述

本文档提供 5.18. 绑定流示例 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.18. 绑定流示例

### Python示例

```python
# BGPV4、BGPV6绑定流
BGP1_v4 = gl.smb.port1.CreateRouter(RouterName='BGP1_v4',RouterType='BgpV4Router')
BGP1_v4.BgpV4SetSession(ApplyFlag=False,TesterAs=110, SutAs=100,TesterIp='100.0.0.2', SutIp='100.0.0.1')

BGP1_v6 =  gl.smb.port1.CreateRouter(RouterName='BGP1_v6',RouterType='BgpV6Router')
BGP1_v6.BgpV6SetSession(ApplyFlag=False,TesterAs=110, SutAs=100,TesterIp='100::2', SutIp='100::1')

BGP1_v4.BgpV4CreateRouteBlock(BlockName='blockBGP1_v4',AddressFamily="ipv4",FirstRoute='10.0.0.0', PrefixLen=24, RouteNum=100,NEXTHOP="100.0.0.2", AS_PATH=[1, [110]])
BGP1_v6.BgpV6CreateRouteBlock(BlockName='blockBGP1_v6',AddressFamily="ipv6",FirstRoute='10::', PrefixLen=64, RouteNum=100,NEXTHOP="100::2", AS_PATH=[1, [110]])

BGP2_v4 = gl.smb.port2.CreateRouter(RouterName='BGP2_v4',RouterType='BgpV4Router')
BGP2_v4.BgpV4SetSession(ApplyFlag=False,TesterAs=111, SutAs=100,TesterIp='110.0.0.2', SutIp='110.0.0.1')

BGP2_v6 =  gl.smb.port2.CreateRouter(RouterName='BGP2_v6',RouterType='BgpV6Router')
BGP2_v6.BgpV6SetSession(ApplyFlag=False,TesterAs=111, SutAs=100,TesterIp='110::2', SutIp='110::1')

BGP2_v4.BgpV4CreateRouteBlock(BlockName='blockBGP2_v4',AddressFamily="ipv4",FirstRoute='10.0.0.0', PrefixLen=24, RouteNum=100,NEXTHOP="110.0.0.2", AS_PATH=[1, [111]])
BGP2_v6.BgpV6CreateRouteBlock(BlockName='blockBGP2_v6',AddressFamily="ipv6",FirstRoute='10::', PrefixLen=64, RouteNum=100,NEXTHOP="110::2", AS_PATH=[1, [111]])

gl.smb.StartRouter()

traffic2 =  gl.smb.port2.CreateTraffic(TrafficName='stream1')
traffic2.CreateProfile(Name='profile1',TrafficLoad=1000,TrafficLoadUnit='fps')

traffic2.CreateProfile(Name='stream1',TrafficLoad=10000,TrafficLoadUnit='fps',Type='Constant')
stream1 = traffic2.CreateStream(StreamName='stream1',FrameLen=128,ProfileName='stream1',SrcPoolName=['BGP2_v4'],DstPoolName=['blockBGP1_v4'])
traffic2.CreateProfile(Name='stream2',TrafficLoad=10000,TrafficLoadUnit='fps',Type='Constant')
stream2 = traffic2.CreateStream(StreamName='stream2',FrameLen=128,ProfileName='stream2',SrcPoolName=['BGP2_v6'],DstPoolName=['blockBGP1_v6'])

gl.smb.port2.StartTraffic()
gl.smb.port2.StopTraffic()

# PPPoE_IPv4v6_Client1双向绑定流
# 网络侧创建host
host1=gl.smb.port1.CreateHost(HostName='host1', IpVersion='ipv4', Ipv4Addr='24.1.1.2', Ipv4AddrGateway='24.1.1.1', Ipv4Mask=24)
host2=gl.smb.port1.CreateHost(HostName='host2', IpVersion='ipv6', Ipv6Addr='24::2', Ipv6AddrGateway='24::1', Ipv6Mask=64)

# 创建双栈用户1
PPPoE_IPv4v6_Client1 = gl.smb.port2.CreateRouter(RouterType="PPPoE_IANA_NDRA_PD_Client", RouterName="PPPoE_IPv4v6_Client1", RouterId="192.0.0.1", FlagPing=True)
PPPoE_IPv4v6_Client1.Config(deviceCount=10, macStart="00:11:94:00:00:01", pppAuthMode="CHAP_MD5", pppAuthUser="test", pppAuthPass="123456", vlanLayerCnt=2,
vlan1IdStart=10, vlan1IdStep=0, vlan2IdStart=20, vlan2IdStep=0, dhcpv6EmulationMode="DHCPPD",enableDualStack="TRUE")

# 用户1上线
PPPoE_IPv4v6_Client1.ConnectPpp()
PPPoE_IPv4v6_Client1.ConnectDhcpv6()

# 测试仪创建流量引擎及profile
traffic1 = gl.smb.port2.CreateTraffic(TrafficName = "traffic1")
traffic1.CreateProfile(Name="profile1v4", TrafficLoad=2, TrafficLoadUnit="percent")
traffic1.CreateProfile(Name="profile1v6", TrafficLoad=2, TrafficLoadUnit="percent")
traffic1.CreateStream(StreamName="stream1v4", FrameLen=256, StreamType="PPPoX-IPv4", SrcPoolName="PPPoE_IPv4v6_Client1", DstPoolName="host1", ProfileName="profile1v4")
traffic1.CreateStream(StreamName="stream1v6", FrameLen=256, StreamType="PPPoX", SrcPoolName="PPPoE_IPv4v6_Client1", DstPoolName="host2", ProfileName="profile1v6")

traffic2 = gl.smb.port1.CreateTraffic(TrafficName = "traffic2")
traffic2.CreateProfile(Name="profile2v4", TrafficLoad=2, TrafficLoadUnit="percent")
traffic2.CreateProfile(Name="profile2v6", TrafficLoad=2, TrafficLoadUnit="percent")
traffic2.CreateStream(StreamName="stream2v4", FrameLen=256, StreamType="PPPoX-IPv4", SrcPoolName="host1", DstPoolName="PPPoE_IPv4v6_Client1", ProfileName="profile2v4")
traffic2.CreateStream(StreamName="stream2v6", FrameLen=256, StreamType="PPPoX", SrcPoolName="host2", DstPoolName="PPPoE_IPv4v6_Client1", ProfileName="profile2v6")
traffic2.CreateStream(StreamName='PORT1To2',FrameLen=256,ProfileName='profile2v4',
    EthSrcMode="increment",EthSrcCount=1000,EthSrcStep=1,
    EthSrc="00:00:00:00:00:01",EthDst="00:00:00:00:00:02",VlanId=100,L3="vlan")
gl.smb.port1.StartTraffic()
gl.smb.port1.StopTraffic()

# 测试仪port1创建ospfv2Router
ospfv2Router1 = gl.smb.port1.CreateRouter(RouterName='ospfv2Router1', RouterType='ospfv2', RouterId="1.1.1.1", FlagPing=True)
# ospfv2Router配置ospfv2协议仿真参数
ospfv2Router1.Ospfv2SetSession(ipaddr="2.2.2.1", SutIpAddress="2.2.2.2", abr=True, networktype='native')
# 配置ospfv2Router的ospfv2 Summary LSA路由：
ospfv2Router1.Ospfv2CreateSummaryLsa(LsaName='test1', advertisingrouter="2.2.2.1", FirstAddress="1.1.1.1", prefixlength=24, NumAddress=10)
# 使能ospfv2协议
ospfv2Router1.Ospfv2Enable()
# 测试仪PORT1端口启动ospfv2协议仿真
gl.smb.port1.StartRouter()
# 测试仪port2创建ospfv2Router
ospfv2Router2 = gl.smb.port2.CreateRouter(RouterName='ospfv2Router2', RouterType='ospfv2', RouterId="1.1.1.2", FlagPing=True)
# ospfv2Router配置ospfv2协议仿真参数
ospfv2Router2.Ospfv2SetSession(ipaddr="3.3.3.1", SutIpAddress="3.3.3.3", abr=True, networktype='native')
ospfv2Router2.Ospfv2CreateRouterLsa(LsaName='type1-lsa1')
ospfv2Router2.Ospfv2CreateRouterLsaLink(LsaName='type1-lsa1',CountPerDevice=1,
    LinkId="1.1.1.1",LinkData="255.255.255.255",LinkType='stub')
# 使能ospfv2协议
ospfv2Router2.Ospfv2Enable()
# 测试仪PORT2端口启动ospfv2协议仿真
gl.smb.port2.StartRouter()
# 测试仪SMB.PORT2构建绑定流量,绑定流构建过程如下：
# SMB.PORT2创建traffic
traffic1=gl.smb.port1.CreateTraffic(TrafficName='traffic1')
    #traffic1上创建profile
traffic1.CreateProfile(Name="profileName1",
    TrafficLoad=100, TrafficLoadUnit="fps")
    #traffic1构建绑定流量，流量覆盖BGP路由srcPoolName='ospfv2Router1',dstPoolName='test'
traffic1.CreateStream(StreamName='strram2', FrameLen=128, srcPoolName='ospfv2Router2',
    dstPoolName='type1-lsa1', streamType='ospfv2', ProfileName="profileName1")
gl.smb.port1.StartTraffic(StreamNameList=['strram2'], FlagArp=True)
# SMB.PORT2创建traffic
traffic1 = gl.smb.port2.CreateTraffic(TrafficName="traffic1")
# traffic1上创建profile
traffic1.CreateProfile(Name="profile1", TrafficLoad=10, TrafficLoadUnit="fps")
# traffic1构建绑定流量，流量覆盖BGP路由srcPoolName='ospfv2Router1', dstPoolName='test'
traffic1.CreateStream(StreamName="strram1", FrameLen=128, srcPoolName='ospfv2Router2', dstPoolName='test', ProfileName="profile1")
Statistics2 = gl.smb.port2.CreateStaEngine(StaEngineName='Statistics2', StaType='Statistics')
Statistics2.CleanPortStats()
gl.smb.port2.StartTraffic(StreamNameList=["strram1"], FlagArp=True)
gl.smb.port1.StopTraffic()
gl.smb.port2.StopTraffic()

OSPFv3Router = gl.smb.port1.CreateRouter(RouterType="ospfv3router",
 RouterName=f'ospfv3_global_full_mesh_Router_{1}',RouterId="1.1.1.1",FlagPing=True)
OSPFv3Router = gl.smb.port1.CreateRouter(RouterType="ospfv3router",
    RouterName=f'ospfv3_global_full_mesh_Router_{1}')
# 在测试仪full mesh接口上创建ospf会话
OSPFv3Router.Ospfv3SetSession(ipaddr="2015::1",sutipaddress="2016::1",abr=True,networktype="native",Area="0")
OSPFv3Router.Ospfv3CreateTopRouter(RouterTypeValue="EBIT", RouterLsaName="RouterLsa11", RouterName="ospfv3Rtr2",RouterId="2.2.2.2")
OSPFv3Router.Ospfv3CreateTopGrid(StartingRouterID='98.1.1.1',GridName=f'ospfv3_global_full_mesh_Router_{1}',GridRows=10,GridColumns=10,
    FlagAutoConnect='TRUE',routeType='external',routeNum=100,route_ipv6_start="2017::1",prefix_length_start=64)
OSPFv3Router.Ospfv3CreateTopExternalPrefixRouteBlock(BlockName="block2", StartingAddress="2001:2::1", prefix=64,
    number=100, AdvertisingRouterId="2.2.2.2", metric=2, metrictype=True)
host2=gl.smb.port2.CreateHost(HostName='host2',IpVersion='both',Ipv4Address='126.0.1.2',Ipv4AddrPrefix=24,
    Ipv4AddrGateway='126.0.1.1',Vlan1=1,Ipv6Address='126::1:2',Ipv6AddrPrefix=64,Ipv6AddrGateway='126::1:1')
gl.smb.port1.StartRouter()
traffic1 = gl.smb.port1.CreateTraffic(TrafficName='stream1')
traffic1.CreateProfile(Name='profile1',TrafficLoad=1000,TrafficLoadUnit='fps')
traffic1.CreateStream(StreamName='stream1',FrameLen=128,SrcPoolName='block2',DstPoolName="host2",ProfileName='profile1',L3BoundType="ipv6")
gl.smb.port1.StartTraffic()
gl.smb.port1.StopTraffic()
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
- **源文档**: 18_BoundStream.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
