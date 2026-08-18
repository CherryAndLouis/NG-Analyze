# 测试仪模拟PPPoE_PD用户上下线host构造和检查方法

## 1. 测试仪模拟PPPoE_PD用户上下线
1. **测试仪模拟PPPoE_PD用户上下线介绍**
    - 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC/STM等一般为网络测试仪

## KE作者
作者：zhouziwei 27989

## 2. 测试仪模拟PPPoE_PD用户上下线测试分析

### 2.1 测试仪模拟PPPoE_PD用户上下线
- 测试网络拓扑和脚本代码片段如下：

2.1.1 **脚本片段测试组网（设备+连接）**
```
devices：
    DUT1                                   #待测设备
    STM                                   #测试仪
ports：
    DUT1[PORT1]                                         #待测设备的接口
    STM[PORT1]                                         #测试仪的接口
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to STM.PORT1
```

2.1.2 **脚本片段示例**
```python

        # 创建PPPoE_IANA_NDRA_PD_Client Client
        Router1=SMB_PORT1.CreateRouter(RouterName="Router1", RouterType="PPPoE_IANA_NDRA_PD_Client")
        # 配置PPPoE_IANA_NDRA_PD_Client Client
        Router1.Config(macStart="00:11:94:00:00:01", pppAuthMode="CHAP_MD5", pppAuthUser="u1", pppAuthPass="123", dhcpv6EmulationMode="DHCPV6", pppConnectRate=400, pppDisconnectRate=400, dhcpv6ConnectRate=400, dhcpv6DisconnectRate=400)
        # PPP用户拨号上线
        Router1.ConnectPpp()
        # Dhcpv6用户拨号上线
        Router1.ConnectDhcpv6()
        # 获取PPP拨号统计信息
        PppStats = Router1.GetPppStats()
        # 获取Dhcpv6拨号统计信息
        Dhcpv6Stats = Router1.GetDhcpv6Stats()
        # Dhcpv6用户下线
        Router1.DisconnectDhcpv6()
        # PPP用户下线
        Router1.DisconnectPpp()

```
2.1.3 **约束条件**
- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **PPPOEv6_IANA_NDRA_PD_Client接口函数中使用参数需要参考pypilot框架说明文档，关键函数说明如下**
[PPPoE_IANA_NDRA_PD_Client 说明](https://rdtest.h3c.com/client/releases/auto_test/document/%E6%B5%8B%E8%AF%95%E4%BB%AA%E6%8E%A5%E5%8F%A3%E5%B8%AE%E5%8A%A9/02_HLAPI/01_HLAPI%E6%8E%A5%E5%8F%A3/17_PPPOEv6_IANA_NDRA_PD_Client.html)

Config(**args)[源代码]
    方法功能:
    根据用户传入的参数对之前已经创建的PPPoE_IPv4v6_Client进行配置

    入口参数:
    deviceCount: int
    指明该Client Block中包含的Client数目

    pppAuthMode: str
    指明PPP 认证模式，取值有: NONE/AUTO/CHAP_MD5/PAP

    pppAuthUser: str
    指明PPP 认证用户名注意：若取值为user@x 格式，则表示递增变化： user1,user2,user3,…userx x 等于deviceCount

    pppAuthPass: str
    指明PPP 认证用密码注意：若取值为pass@x 格式，则表示递增变化：pass1,pass2,pass3,…passx x 等于deviceCount

    pppConnectRate: int
    指明PPP 上线拨号速率, 单位为上线用户数/每秒

    pppDisconnectRate: int
    指明PPP 下线速率, 单位为下线用户数/每秒

    PPPoERetransmitTimer
    PPPoE 最大传输时间间隔（PADI,PADR），单位s

    PPPoEMaxRetransmitCount
    PPPoE 最大重传次数

    dhcpv6EmulationMode: str
    指明DHCPv6 的仿真模式， 可选值有：DHCPV6、DHCPPD、DHCPV6ANDPD

    dhcpv6ConnectRate: int
    指明DHCPv6 上线拨号速率, 单位为上线用户数/每秒

    dhcpv6DisconnectRate: int
    指明DHCPv6 下线速率, 单位为下线用户数/每秒

    vlanLayerCnt: int
    指明vlan 层数，取值有：0/1/2

    vlan1IdStart: int
    当vlanLayerCnt=1 或2 时，指明第一层vlanid 的起始值

    vlan1IdStep
    当vlanLayerCnt=1 或2 时，指明第一层vlanid 的递增步长

    vlan2IdStart: int
    当vlanLayerCnt= 2 时，指明第二层vlan id的起始值

    vlan2IdStep: int
    当vlanLayerCnt= 2 时，指明第二层vlan id的递增步长

    ApplyFlag
    是否下发配置，可选False或True，默认为True 即下发配置

    PDclientsPerHomeGateway: int
    默认值1

    PDclientsMacAddress: str
    默认值”00:10:01:00:00:01”

    PDclientsMacStep: str
    默认值”00:00:00:00:00:01”

    PDclientsMacMask: str
    默认值”00:00:00:FF:FF:FF”

    PDclientsRequestLength: int
    默认值0

    PDclientsRequestStart: str
    默认值”::”

    PDclientsRequestStep: str
    默认值”::”

    PDDuidType: str
    默认值”LLT”，可取 LLT, LL, Custom, EN

    PDDuidStartingMac: str
    默认值”00:10:00:00:00:01”

    PDDuidStartingMacStep: str
    默认值”00:00:00:00:00:01”

    PDDuidEnterprise: int
    默认值3456

    PDDuidCustom: int
    默认值1

    PDDuidStart: str
    默认值”1”

    PDDuidStep: str
    默认值”1”

    EnableRelayAgent: bool
    默认值 False

    Includepadi: bool
    默认值 False

    Includepadr: bool
    默认值 False

    RelayAgentType: enum[RFC 2516, DSL Forum]
    目前只支持DSL Forum

    CircuitId: str
    默认值’circuit @s’

    RemoteSessionId: str
    默认值 ‘remote @m-@p-@b’

    RelayAgentMac: str
    目前不支持

    RelayAgentMacStep: str
    目前不支持

    MaxPayloadTag: int
    默认值 1500

    出口参数:
    成功返回True，失败返回False