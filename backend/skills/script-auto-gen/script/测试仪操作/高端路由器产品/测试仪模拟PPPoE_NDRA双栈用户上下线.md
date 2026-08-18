# 测试仪模拟PPPoE_NDRA双栈用户上下线host构造和检查方法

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
    PPPoE_IPv4v6_Client1.Config(deviceCount=100,macStart="00:11:94:00:00:01",vlan1IdStart=66,vlan1IdStep=0,
vlan2IdStart=100,vlan2IdStep=0,pppAuthMode="CHAP_MD5",pppAuthUser="test",pppAuthPass="h3c_123456",pppConnectRate=10,pppDisconnectRate=10)
```
2.1.3 **约束条件**
- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **PPPOEv6_IANA_NDRA_PD_Client接口函数中使用参数需要参考pypilot框架说明文档，关键函数说明如下**
[PPPoE_IANA_NDRA_PD_Client 说明](https://rdtest.h3c.com/client/releases/auto_test/document/%E6%B5%8B%E8%AF%95%E4%BB%AA%E6%8E%A5%E5%8F%A3%E5%B8%AE%E5%8A%A9/02_HLAPI/01_HLAPI%E6%8E%A5%E5%8F%A3/17_PPPOEv6_IANA_NDRA_PD_Client.html)

Config(**args)[源代码]
    功能:
    根据用户传入的参数对之前已经创建的PPPoE_IPv4v6_Client进行配置

    入参:
    deviceCountint
    指明该 Client Block 中包含的 Client 数目

    macStartstr
    指明该 Client Block 的 mac 地址起始值

    vlan1IdStartint
    当 vlanLayerCnt=1 或 2 时，指明第一层 vlanid 的起始值

    vlan1IdStepint
    当 vlanLayerCnt=1 或 2 时，指明第一层 vlanid 的递增步长

    vlan2IdStartint
    当 vlanLayerCnt= 2 时，指明第二层 vlanid 的起始值

    vlan2IdStepint
    当 vlanLayerCnt= 2 时，指明第二层 vlanid 的递增步长

    pppAuthModestr
    指明 PPP 认证模式，取值有: NONE/AUTO/CHAP_MD5/PAP

    pppAuthUserstr
    指明 PPP 认证用户名 可选 spirent

    pppAuthPassstr
    指明 PPP 认证用密码

    pppConnectRateint
    指明 PPP 上线拨号速率, 单位为 上线用户数/秒

    pppDisconnectRateint
    指明 PPP 下线速率, 单位为 下线用户数/秒

    ApplyFlag
    是否下发配置，可选False或True，默认为True 即下发配置

    出参:
    成功返回True，失败返回False

ConnectPpp(ApplyFlag=True)[源代码]
    功能:
    PPP用户拨号上线

    入参:
    ApplyFlag
    是否下发配置，可选False或True，默认为True 即下发配置

    出参:
    成功返回True，失败返回False

    ```python示例
    PPPoE_IPv4v6_Client1.ConnectPpp()
    ```
    

ConnectPppIpv4()[源代码]
    功能:
    TEM-2642 PPPOE 双栈用户IPV4栈和IPV6栈单独上下线 PPP用户拨号上线_ipv4

    入参:
    无

    出参:
    成功返回True，失败返回False

    python示例

    PPPoE_IPv4v6_Client1.ConnectPppIpv4()
    tcl示例

PPPoE_IPv4v6_Client1 ConnectPppIpv4
robot示例

${res}    Call Method    ${PPPoE_IPv4v6_Client1}    ConnectPppIpv4
作者: xuekunwei 日期: 2024-10-16

ConnectPppIpv6()[源代码]
功能:
TEM-2642 PPPOE 双栈用户IPV4栈和IPV6栈单独上下线 PPP用户拨号上线_ipv6

入参:
无

出参:
成功返回True，失败返回False

python示例

PPPoE_IPv4v6_Client1.ConnectPppIpv6()
tcl示例

PPPoE_IPv4v6_Client1 ConnectPppIpv6
robot示例

${res}    Call Method    ${PPPoE_IPv4v6_Client1}    ConnectPppIpv6
作者: xuekunwei 日期: 2024-10-16

DisconnectPppIpv4()[源代码]
功能:
TEM-2642 PPPOE 双栈用户IPV4栈和IPV6栈单独上下线 PPP用户拨号下线_Ipv4

入参:
无

出参:
成功返回True，失败返回False

python示例

PPPoE_IPv4v6_Client1.DisconnectPppIpv4()
tcl示例

PPPoE_IPv4v6_Client1 DisconnectPppIpv4
robot示例

${res}    Call Method    ${PPPoE_IPv4v6_Client1}    DisconnectPppIpv4
作者: xuekunwei 日期: 2024-10-16

DisconnectPppIpv6()[源代码]
功能:
TEM-2642 PPPOE 双栈用户IPV4栈和IPV6栈单独上下线 PPP用户拨号下线_Ipv6

入参:
无

出参:
成功返回True，失败返回False

python示例

PPPoE_IPv4v6_Client1.DisconnectPppIpv6()
tcl示例

PPPoE_IPv4v6_Client1 DisconnectPppIpv6
robot示例

${res}    Call Method    ${PPPoE_IPv4v6_Client1}    DisconnectPppIpv6
作者: xuekunwei 日期: 2024-10-16

DisconnectPpp(ApplyFlag=True)[源代码]
功能:
PPP用户下线

入参:
ApplyFlag
是否下发配置，可选False或True，默认为True 即下发配置

出参:
成功返回True，失败返回False

python示例

PPPoE_IPv4v6_Client1.DisconnectPpp()
tcl示例

PPPoE_IPv4v6_Client1 DisconnectPpp
robot示例

${res}    Call Method    ${PPPoE_IPv4v6_Client1}    DisconnectPpp
作者: jiangxue 19310 日期: 2022-07-19