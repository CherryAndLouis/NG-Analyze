# 测试仪模拟DHCPv6客户端方法
- 测试仪模拟DHCPv6客户端,指通过testmaster、testcenter等网络测试仪构造DHCPv6客户端,模拟DHCPv6客户端上线、下线、续约等客户端动作.
- 注意: 测试仪接口参数可填写值,**查找pypilot框架对应函数的说明文档**

## 1. DHCPv6基本业务介绍
- COMWARE DHCPv6特性公共功能测试介绍，测试DHCPv6特性基础公共特性包括如下
    - DHCPv6服务器上线检查
    - DHCPv6服务器下线检查

## 2. 测试仪模拟DHCPv6客户端上线
- 注意: 网络拓扑中DUTx/RTx为网络设备,TM/SMB/TC等一般为网络测试仪

### 2.1 测试仪模拟DHCPv6客户端上线、续约renew、rebind、下线
- TM测试仪和服务器直连或过DHCPv6中继或过DHCPv6_Snooping相连;

#### 2.1.1 **脚本片段测试组网（设备+连接）**
- 测试网络拓扑和脚本代码片段如下：

```python
devices：
    DUT1,TM                                     #待测设备
ports：                                         #待测设备的接口
    DUT1[PORT1]
    TM[PORT1]
links:                                          #设备间的接口连线
    link1：DUT1.PORT1 to TM.PORT1
```

#### 2.1.2 **脚本片段示例**

```python
# 业务部署
"""创建TM测试仪DHCPv6客户端"""
# 创建一个IPv6的接入协议，协议主机名为 Host1 网关地址为FE80::3AA9:1CFF:FE9E:F101前缀为64位本端链路本地地址为fe80::11
host1 = gl.TC.PORT1.CreateAccessHost(
    HostName="host1",
    UpperLayer="IPv6",
    ipv6sutaddr="FE80::3AA9:1CFF:FE9E:F101",
    Ipv6Mask=64,
    Ipv6LinkLocalAddr="fe80::11"
)
# 创建dhcpv6协议，协议作用于刚才创建的 Host1上
dhcphost1 = gl.TC.PORT1.CreateRouter(
    RouterType="dhcpv6client",
    RouterName="dhcphost1",
    HostName="host1"
)
# 配置DHCPv6 Client
dhcphost1.SetSession(
    EmulationMode="Ipv6",
    Count=1,
    LocalMac="00:10:94:00:00:02"
)

# 客户端1上线
dhcphost1.Bind()
# or
gl.TC.PORT1.StartRouter()

# 等待客户端1上线完成
atf_wait('等待客户端1上线完成', 10)

# 业务检查
gl.DUT1.CheckCommand(
    '检查DHCPv6服务器上线成功',
    cmd=f'display dhcpv6 server pd-in-use',
    expect=['IA_PD'],
    expect_count=1,
    stop_max_attempt=6,
    wait_fixed=3
)

# 客户端1 renew
dhcphost1.Renew()
# 等待客户端1续约完成
atf_wait('等待客户端1续约完成', 5)

# 客户端1 rebind
dhcphost1.ReBind()
# 等待客户端1 rebind完成
atf_wait('等待客户端1 rebind完成', 5)

# 客户端1下线（释放地址）
dhcphost1.Release()

# 等待客户端1下线完成
atf_wait('等待客户端1下线完成', 5)

# 业务检查
gl.DUT1.CheckCommand(
    '检查DHCPv6服务器上线成功',
    cmd=f'display dhcpv6 server pd-in-use',
    expect=['IA_PD'],
    expect_count=0,
    stop_max_attempt=6,
    wait_fixed=3
)

# 业务检查完成后,测试仪清除router
gl.TC.PORT1.StopRouter()
gl.TC.PORT1.DestroyRouter()
```

#### 2.1.3 **约束条件**

- 上述仅为脚本片段，实际生成时**需转为实际组网中的接口和设备**
- **DHCPv6接口函数中使用参数需要参考pypilot框架说明文档，关键函数说明如下**

**dhcphost1.SetSession函数入参说明**

功能:
    根据用户传入的参数对之前已经创建的DHCPv6 Client进行配置

入参:
    Count : int
        模拟的DHCPv6客户端数量
    PoolName : str
        地址池名称
    LocalMac : str
        客户端的 MAC 地址
    LocalMacModifier : str
        当客户端模拟数量> 1 时 Mac 变化的方式
    VlanType1 : str
        该处指明 DHCP 发出的报文 vlanId，目前支持二层 vlan 封装 。该处值为枚举类型：0x8100,0x9100,0x88A8,0x9200
    VlanId1 : int
        一层 VlanId
    VlanPriority1 : int
        一层vlan 优先级
    VlanIdModifier1 : int
        一层 vlanId 变化步长
    VlanType2 : str
        该处指明 DHCP 发出的报文 vlanId，目前支持二层 vlan 封装 。该处值为枚举类型：0x8100,0x9100,0x88A8,0x9200
    VlanId2 : int
        二层 VlanId
    VlanPriority2 : int
        二层 vlan 优先级
    VlanIdModifier2 : int
        二层 vlanId 变化步长
    FlagGateway : bool
        是否配置网关地址,True/False
    Ipv6Gateway : str
        Ipv6 网关地址
    EmulationMode : str
        协议封装类型，取值 IPv6|PD|IPv6PD
    PreLifitime : int
        首选生命周期
    ValidLifetime : int
        有效生命周期
    DUIDType : str
        DUID类型，取值LLT|EN|LL|Custom
    DUIDEnterpriseNum : int
        DUID企业唯一标识符
    DUIDStartValue : str
        DUID起始值
    DUIDstepValue : str
        DUID步长
    DUIDCustomValue : int
        DUID自定义值
    ConnectRate : int
        连接速率
    DisConnectRate : int
        断开连接速率
    MaxOutstandingSessions : int
        最大未完成会话数
    RenewRate : int
        renew速率
    SequenceType : str
        序列类型
    ApplyFlag : bool
        是否下发配置，可选False或True，默认为True 即下发配置
    CustomOptionsNum : int
        自定义option个数
    OptionValue : list
        自定义option值,注意，多次调用SetSession接口时option配置只会覆盖
    OptionPayload : list
        自定义option payload列表，元素为字符串
    StringHex : bool
        option是否为16进制，默认False
    RapidCommitOperationMode: str
        Rapid Commit模式，取值为'enable'或'server'，默认 'disable'

出参:
    成功返回True，失败返回False

**dhcphost1.Bind函数入参说明**

功能:
        启动DHCPv6 Bind，dhcp客户端重新开始分配过程，从初始状态，从而完成分配全过程

入参:
    ApplyFlag : bool
        是否下发配置，可选False或True，默认为True 即下发配置

出参:
    成功返回True，失败返回False

**dhcphost1.Renew函数入参说明**

功能:
        发送DHCPv6 Renew续约报文

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.ReBind函数入参说明**

功能:
        发送DHCPv6 ReBind重新绑定报文

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.Release函数入参说明**

功能:
        释放DHCPv6客户端地址

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.Abort函数入参说明**

功能:
        停止所有active Session的dhcpv6 host,使其状态变为idle

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.InfoRequest函数入参说明**

功能:
        发送DHCPv6 Info-Request报文

入参:
    无

出参:
    成功返回True，失败返回False

**dhcphost1.GetHostResults函数入参说明**

功能:
        获取DHCPv6统计信息

入参:
    State : str
        运行状态
    ElapsedTime : str
        运行时间
    CurrentlyAttempting : str
        当前尝试的数量
    CurrentlyIdle : str
        当前idle状态的数量
    CurrentlyBound : str
        当前绑定数量
    TotalAttempted : str
        总共尝试的次数
    TotalBound : str
        总共绑定的次数
    TotalFailed : str
        总共失败的次数
    TotalRetried : str
        总共 Retry 的次数
    TotalRenewed : str
        总共 Renew 的次数
    BindRate : str
        绑定速率
    AttemptRate : str
        Attempt 速率
    DiscovertTxCount : str
        Discover 发送报文数量
    OfferRxCount : str
        Offer 接收报文数量
    RequestTxCount : str
        Request 发送报文数量
    RebindTxCount : str
        重新绑定发送报文数量
    RenewTxCount : str
        Renew 发送报文数量
    ACKRxCount : str
        ACK 接收报文数量
    ReleaseTxCount : str
        Release 发送报文数量
    NAKRxCount : str
        NAK 接收报文数量
    ForceRenewRxCount : str
        ForceRenew 接收报文数量

出参:
    成功返回获取值，失败返回False

**dhcphost1.RetrieveRouterStats函数入参说明**

功能:
        根据传入MAC地址获取一个host的状态信息

入参:
    MACAddr : str
        Mac 地址，冒号分隔表示格式支持
    FileName : str
        获取 Session 状态文件名称，TM不支持
    DHCPv6State : str
        Host 状态
    Session : int
        Session Index
    DHCPv6ErrorStatus : str
        dhcpv6错误状态
    DHCP_PDState : str
        PD状态
    DHCP_PDErrorStatus : str
        PD错误状态
    VLAN : int
        vlan
    IPv6Addr : str
        某 host 获取的 ipv6 地址
    PDIpv6Addr : str
        PD获取的 ipv6 地址
    PDFrefixLength : int
        PD前缀长度
    LeaseReceived : str
        收到的lease租约时间
    LeaseLeft : str
        某 host的 LeaseLeft
    SilicitResponseTime : str
        某 host 的 SilicitResponseTime
    RequestResponseTime : str
        某 host 的 RequestResponseTime

出参:
    成功返回获取值，失败返回False

**dhcphost1.RetrieveHostState函数入参说明**

功能:
        查询所有DHCP绑定信息

入参:
    MACAddr : str
        Mac 地址，冒号分隔表示格式支持（可选）
    FileName : str
        获取 Session 状态文件名称（可选，暂不支持）
    State : str
        Host 状态（可选）
    IPAddr : str
        某 host 获取的 ipv6 地址（可选）
    LeaseTimer : int
        Session Index（可选）
    LeaseLeft : str
        （可选，暂不支持）
    SolicitResponseTime : str
        某 host 的 SoilicitResponseTime（可选）
    RequestResponseTime : str
        （可选）

出参:
    成功返回True，失败返回False
