---
tags: [test-automation, testmaster, scenario-example]
keywords: [5.19. HLAPI流量创建示例, TestMaster, 场景示例]
priority: medium
category: 场景示例文档
source: 19_AddPdu.html
---

# 5.19. HLAPI流量创建示例 场景示例

## 概述

本文档提供 5.19. HLAPI流量创建示例 的常用场景示例，包含完整的Python脚本示例。


## 场景 1: 5.19. HLAPI流量创建示例

### Python示例

```python
#创建流对象
traffic1=gl.STC.PORT1.CreateTraffic(TrafficName='traffic1')
traffic1.CreateProfile(Name='profile1', Type='Constant', TrafficLoad=5, TrafficLoadUnit='percent')
stream1=traffic1.CreateStream(StreamName='stream1', FrameLen=128, ipv6SrcAddress="2001::1",
        ipv6DstAddress="2002::1", EthSrc="00:01:00:01:00:01", EthDst="00:02:00:02:00:02", ProFileName='profile1',
        Ipv6TrafficClass=132, Ipv6FlowLabel=559240)
#创建IPV6FGHeader
Header1=HeaderCreator()
Header1.CreateIPV6FragmentHeader(PduName='pdu_IPV6_fg', offset=2)
#stream添加fragment头
stream1.AddPdu(PduName=["pdu_IPV6_fg"])
#开始打流
gl.STC.PORT1.StartTraffic()

#创建host和起PPPOE
gl.STC.PORT2.CreateHost(HostName='aftr',IpVersion='ipv6',Ipv6Addr="2002::1")
gl.STC.PORT1.CreateAccessHost(HostName='pppoe6dslite',UpperLayer='Ipv6',ipv6sutaddr="2001::1",Ipv6Mask=64)
pppoeClient=gl.STC.PORT1.CreateRouter(RouterName='pppoeClient', RouterType='PPPoEv6Client', HostName='pppoe6dslite')
#创建用户和绑定
pppoeClient.SetSession(Count=1, LocalMac="00:10:94:00:00:01", VlanType1='0x8100',VlanId1=1100, VlanIdModifier1=0, VlanType2='0x8100', VlanId2=1101)
pppoeClient.SetSession(AuthenticationRole="chapresponder",Username="test", Password="123")
#用户上线
pppoeClient.Enable()
#创建流对象
traffic1=gl.STC.PORT1.CreateTraffic(TrafficName='traffic1')
traffic1.CreateProfile(Name='profile1', TrafficLoad=1, TrafficLoadUnit='percent', FrameNum=500, BurstSize=10)
stream1=traffic1.CreateStream(StreamName='stream1', FrameLen=256, ProFileName='profile1', StreamType="PPPOX", SrcPoolName="pppoe6dslite", DstPoolName="aftr")
#创建ipv6流量后增加v4&tcp/udp/icmp头
Header1=HeaderCreator()
Header1.CreateIPV4Header(PduName="pdu_v4",sourceIpAddr="192.85.1.0",destIpAddr="2.2.2.2")
Header1.CreateTCPHeader(PduName="pdu_tcp",sourcePort="2000",srcPortMode='increment',srcPortCount=200,destPort="3000", synchronize=True, acknowledgeValid=False)
stream1.AddPdu(PduName=['pdu_v4','pdu_tcp'])
#开始打流
gl.STC.PORT1.StartTraffic()

#创建padi攻击报文  PPPoEType 指明 PPPoE 报文类型，可选值有: PPPoE_Session 或 PPPoE_Discovery 可选 PPPoE_Sessio
Header1=HeaderCreator()
Header1.CreateEthHeader(PduName='eth1', SA="00:10:94:00:00:01", DA="00:02:00:02:00:02")
Header1.CreateVlanHeader(PduName='Vlan1', vlanId=68, step=0)
packet1=PacketBuilder()
packet1.CreatePPPoEPkt(PduName='pdu1', PPPoEType="PPPoE_Discovery", Code=9)
traffic1=gl.STC.PORT1.CreateTraffic(TrafficName='traffic1')
traffic1.CreateProfile(Name='profile1', Type="Burst", BurstSize=1, FrameNum=1)
stream1=traffic1.CreateStream(StreamName='stream1', FrameLen='128', ProfileName='profile1', FrameLenMode ='fixed')
stream1.AddPdu(PduName=['eth1', 'Vlan1', 'pdu1'])
#开始打流
gl.STC.PORT1.StartTraffic()

#创建流对象
traffic1=gl.STC.PORT1.CreateTraffic(TrafficName='traffic1')
traffic1.CreateProfile(Name='profile1', Type='Constant', TrafficLoad=5000, TrafficLoadUnit='fps')
stream1=traffic1.CreateStream(StreamName='stream1', FrameLen=128, ProfileName='profile1')
#创建自定义流数据，并添加到流对象中
content="ffffffffffff60109400007388631109000000130101000753706972656e740103000400010001000000000000000000000000000000000000000000069e373a00000000"
packet1=PacketBuilder()
packet1.CreateCustomPkt(PduName='Pdu_customPkt1', HexString=content)
stream1.AddPdu(PduName=["Pdu_customPkt1"])
#开始打流
gl.STC.PORT1.StartTraffic()

# hlapi raw流创建示例1
traffic1=gl.smb.port1.CreateTraffic(TrafficName="traffic1")
traffic1.CreateProfile(Name="p_stream_1", TrafficLoad=10, TrafficLoadUnit="percent", Type="Constant")
stream_1=traffic1.CreateStream(StreamName="stream_1", ProfileName="p_stream_1", EthSrc="94:29:2F:00:00:04", EthDst="DC:2D:CB:C6:10:36",
      FrameLenMode="fixed", FrameLen=174, IpSrcAddr="60.1.1.9", IpDstAddr="60.1.1.1")

stream_2=traffic1.CreateStream(StreamName="stream_2", ProfileName="p_stream_1", EthSrc="94:29:2F:00:00:04", EthDst="DC:2D:CB:C6:10:36",
      FrameLenMode="fixed", FrameLen=174, IpSrcAddr="60.1.1.9", IpDstAddr="60.1.1.1")

stream_3=traffic1.CreateStream(StreamName="stream_3", ProfileName="p_stream_1", EthSrc="94:29:2F:00:00:04", EthDst="DC:2D:CB:C6:10:36",
      FrameLenMode="fixed", FrameLen=174, IpSrcAddr="60.1.1.9", IpDstAddr="60.1.1.1")
gl.smb.port1.StartTraffic()
gl.smb.port1.StopTraffic()
gl.smb.RestSession()

# hlapi raw流创建示例2
traffic1 = gl.smb.port1.CreateTraffic(TrafficName='stream1')
traffic1.CreateProfile(Name='profile1',TrafficLoad=1000,TrafficLoadUnit='fps')
traffic1.CreateStream(StreamName='PORT1To2v4tcp',FrameLen=78,FrameLenMode="increment",FrameLenStep=1,FrameLenCount=1000,
    ProfileName="profile1",L4="TCP",TcpSrcPort=0,TcpSrcPortMode="increment",TcpSrcPortCount=65535,TcpSrcPortStep=1,
    TcpDstPort=0,TcpDstPortMode="increment",TcpDstPortCount=65535,TcpDstPortStep=1,
    IpSrcAddr='10.0.0.2',IpDstAddr='11.0.0.2',EthSrc="00:00:00:00:00:01",EthDst="00:00:00:00:00:02")
gl.smb.StartTraffic()
gl.smb.port1.StopTraffic()
traffic1.DestroyStream()
gl.smb.port1.DestroyTraffic(TrafficName = "traffic1")

# hlapi raw流创建示例3
# 测试仪PORT1构造sip变化规格次数的RS请求报文
traffic1 = gl.smb.port1.CreateTraffic(TrafficName='stream1')
traffic1.CreateProfile( Name='profile1', TrafficLoad=3000,
    TrafficLoadUnit='fps', type='Constant')
NS_RS_1 = traffic1.CreateStream(StreamName='NS_RS_1', ProfileName='profile1', FrameLenMode="fixed", FrameLen=166)
Header1 = gl.smb.port1.HeaderCreator()
Header1.CreateEthHeader(
    PduName='pdu_eth_header',
    DA='33:33:FF:00:00:01', SA='00:10:94:00:00:02',
    EthType="86DD")
Header1.CreateIPV6Header(
    PduName='pdu_ipv6_header',
    NextHeader=58, SourceAddress='10:1::2',
    DestinationAddress='FF02::1:FF00:1',
    SourceAddressMode='increment',
    SourceAddressCount=5)
Header1.CreateNeighborSolicitationHeader(
    PduName='pdu_NS_RS_1', Type='RouterSolicitation',
    TargetAddr='10:1::1', srclinklayeraddr='00:10:94:00:00:02')
NS_RS_1.AddPdu(PduName=['pdu_eth_header', 'pdu_ipv6_header', 'pdu_NS_RS_1'])
gl.smb.StartTraffic()
gl.smb.port1.StopTraffic()
traffic1.DestroyStream()
gl.smb.port1.DestroyTraffic(TrafficName = "traffic1")

# hlapi raw流创建示例4
traffic1 = gl.smb.port1.CreateTraffic(TrafficName='stream1')
traffic1.CreateProfile( Name='profile1', TrafficLoad=3000,
    TrafficLoadUnit='fps', type='Constant')
NS_RS_1 = traffic1.CreateStream(StreamName='NS_RS_1', ProfileName='profile1', EthSrc="94:29:2F:00:00:04", EthDst="DC:2D:CB:C6:10:36",
    FrameLenMode="fixed", FrameLen=174)
Header1 = gl.smb.port1.PacketBuilder()
Header1.CreatePPPPkt(PduName="pdu1", protocol="ipv6")
Header1.CreateIGMPPkt(PduName="pdu2", ProtocolVer="IGMPv2", Type="MembershipReport", GroupAddr="239.0.0.1")
Header1.CreateArpPkt(PduName="pdu_arp", operation="request", sourceProtocolAddr="1.1.1.1", destProtocolAddr="2.2.2.2", sourceHardwareAddr="00:00:00:00:02:01")
NS_RS_1.AddPdu(PduName=['pdu_arp'])
gl.smb.port1.StartTraffic()
gl.smb.port1.StopTraffic()
traffic1.DestroyStream()
gl.smb.port1.DestroyTraffic(TrafficName = "traffic1")

# hlapi raw流创建示例5
traffic1=ctx.port1.CreateTraffic(TrafficName="traffic1")
traffic1.CreateProfile(Name="profile_2_PPPoE_Dual_netIPV4_stream_1", TrafficLoad=10, TrafficLoadUnit="percent", Type="Constant")
stream_1=traffic1.CreateStream(StreamName="2_PPPoE_Dual_netIPV4_stream_1", ProfileName="profile_2_PPPoE_Dual_netIPV4_stream_1", EthSrc="94:29:2F:00:00:04", EthDst="DC:2D:CB:C6:10:36",
    FrameLenMode="fixed", FrameLen=174, IpSrcAddr="60.1.1.9", IpDstAddr="60.1.1.1")
pingheader=ctx.port1.HeaderCreator()
pingheader.CreateUDPHeader(PduName="ping1", destPort=2000, sourceport=1000)
pingheader.CreateL2tpHeader(PduName="ping2", hdr="res00,res01,res02,res03,priority,offset,res06,sequence,res08,res09,length,control")
stream_1.AddPdu(PduName=["ping1", "ping2"])
ctx.port1.StartTraffic()
gl.smb.port1.StopTraffic()
traffic1.DestroyStream()
gl.smb.port1.DestroyTraffic(TrafficName = "traffic1")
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
- **源文档**: 19_AddPdu.html
- **生成时间**: 2026-04-25
- **场景数量**: 1
